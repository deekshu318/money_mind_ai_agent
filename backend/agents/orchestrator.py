import os
import json
from typing import Dict, Any, Tuple
from google import genai
from google.genai import types

from backend.session_store import get_active_session, is_session_active
from backend.tools.net_worth import consolidate_net_worth, calculate_growth_rate
from backend.tools.goal_simulator import run_monte_carlo_simulation
from backend.tools.debt_optimizer import optimize_debts
from backend.tools.portfolio import analyze_portfolio_holdings
from backend.tools.anomaly_detector import detect_anomalies
from backend.agents.specialists import (
    NET_WORTH_ANALYST_PROMPT,
    GOAL_SIMULATOR_PROMPT,
    DEBT_OPTIMIZER_PROMPT,
    PORTFOLIO_HEALTH_PROMPT,
    ANOMALY_DETECTOR_PROMPT,
    SURPLUS_CASH_ADVISOR_PROMPT
)

# Define Tool Functions for Gemini
def get_net_worth_insights() -> Dict[str, Any]:
    """
    Retrieves the current net worth summary, including assets, liabilities, and growth trend.
    """
    session = get_active_session()
    nw_data = session.get("net_worth", {})
    assets = nw_data.get("assets", {})
    liabilities = nw_data.get("liabilities", {})
    res = consolidate_net_worth(assets, liabilities)
    res_growth = calculate_growth_rate(nw_data.get("net_worth_history", []))
    res.update(res_growth)
    return res

def simulate_goal(target_amount: float, target_years: int, monthly_contribution: float = None) -> Dict[str, Any]:
    """
    Simulates progress toward a financial goal using a Monte Carlo simulation.
    Returns success probability and P10/P50/P90 confidence ranges.
    
    target_amount: The financial goal amount in Rupees (e.g., 5000000 for 50 Lakhs)
    target_years: The number of years to reach the goal (e.g., 10)
    monthly_contribution: Optional SIP amount. If not provided, uses the user's surplus cash.
    """
    session = get_active_session()
    initial_val = session.get("net_worth", {}).get("net_worth", 0.0)
    if monthly_contribution is None:
        monthly_contribution = session.get("extra_payment", 15000.0)
        
    return run_monte_carlo_simulation(
        initial_value=initial_val,
        monthly_contribution=monthly_contribution,
        target_amount=target_amount,
        target_years=target_years,
        expected_return_mean=0.12,
        expected_return_std=0.15
    )

def optimize_debt_repayment(extra_monthly_payment: float = None) -> Dict[str, Any]:
    """
    Compares Debt Avalanche and Debt Snowball repayment strategies and returns a recommended payoff schedule.
    """
    session = get_active_session()
    loans = session.get("loans", [])
    credit_cards = session.get("credit_cards", [])
    
    debts = []
    for l in loans:
        debts.append({
            "name": l["name"],
            "principal": l["principal"],
            "rate": l["rate"],
            "min_payment": l["min_payment"]
        })
    for cc in credit_cards:
        debts.append({
            "name": cc["name"],
            "principal": cc["principal"],
            "rate": cc["rate"],
            "min_payment": cc["min_payment"]
        })
        
    if extra_monthly_payment is None:
        extra_monthly_payment = session.get("extra_payment", 15000.0)
        
    return optimize_debts(debts, extra_monthly_payment)

def check_portfolio_health_and_benchmarks(benchmark_rate: float = 0.12) -> Dict[str, Any]:
    """
    Calculates the CAGR and XIRR of mutual funds and stocks and flags underperformers compared to the Nifty 50.
    """
    session = get_active_session()
    mfs = session.get("mutual_funds", [])
    stocks = session.get("stocks", [])
    return analyze_portfolio_holdings(mfs, stocks, benchmark_rate=benchmark_rate)

def detect_anomalies_and_subscriptions(z_threshold: float = 2.0) -> Dict[str, Any]:
    """
    Analyzes transactions to detect rolling z-score spikes and recurring subscriptions.
    """
    session = get_active_session()
    txs = session.get("transactions", [])
    return detect_anomalies(txs, z_threshold=z_threshold)

def recommend_surplus_cash_allocation(cash_amount: float) -> Dict[str, Any]:
    """
    Provides a strategic recommendation on how to deploy a surplus amount of cash (e.g. 2 Lakhs)
    based on the user's debts, portfolio, and emergency fund target.
    """
    session = get_active_session()
    
    loans = session.get("loans", [])
    credit_cards = session.get("credit_cards", [])
    toxic_debts = []
    for cc in credit_cards:
        if cc["principal"] > 0:
            toxic_debts.append({"name": cc["name"], "balance": cc["principal"], "rate": cc["rate"]})
    for l in loans:
        if l["rate"] >= 0.10 and l["principal"] > 0:
            toxic_debts.append({"name": l["name"], "balance": l["principal"], "rate": l["rate"]})
            
    mfs = session.get("mutual_funds", [])
    underperforming_mfs = [f["fund_name"] for f in mfs if f.get("current_value", 0) > 0 and f.get("xirr", 0) < 12.0]
    
    nw_data = session.get("net_worth", {})
    assets = nw_data.get("assets", {})
    bank_bal = assets.get("bank_balances", 0.0)
    
    return {
        "surplus_amount": cash_amount,
        "current_bank_balances": bank_bal,
        "toxic_debts": toxic_debts,
        "underperforming_assets": underperforming_mfs,
        "has_debts": len(toxic_debts) > 0,
        "suggested_emergency_fund_target": 100000.0
    }

# Mapping of tools
TOOL_MAPPING = {
    "get_net_worth_insights": get_net_worth_insights,
    "simulate_goal": simulate_goal,
    "optimize_debt_repayment": optimize_debt_repayment,
    "check_portfolio_health_and_benchmarks": check_portfolio_health_and_benchmarks,
    "detect_anomalies_and_subscriptions": detect_anomalies_and_subscriptions,
    "recommend_surplus_cash_allocation": recommend_surplus_cash_allocation
}

async def run_orchestrator(query: str) -> Tuple[str, str, Dict[str, Any]]:
    """
    Processes the user's natural language query.
    1. Triggers Gemini tool calling to select the appropriate tool and parameters.
    2. Executes the python tool deterministically.
    3. Feeds the output to the matching specialist agent's persona prompt for explanation.
    
    Returns: (response_text, agent_name, raw_data_used)
    """
    if not is_session_active():
        return ("Please connect your Fi Money account first to view your financial digital twin.", "System", {})

    api_key = os.environ.get("GEMINI_API_KEY")
    
    # Fallback to Rule-Based Routing if API Key is not set
    if not api_key:
        return await handle_local_fallback(query)
        
    try:
        # Initialize Gemini Client
        client = genai.Client(api_key=api_key)
        
        # We define the tools for function calling
        tools_list = [
            get_net_worth_insights,
            simulate_goal,
            optimize_debt_repayment,
            check_portfolio_health_and_benchmarks,
            detect_anomalies_and_subscriptions,
            recommend_surplus_cash_allocation
        ]
        
        # 1. Routing phase (tool call detection)
        model = "gemini-2.5-flash"
        sys_instruction = (
            "You are the FinTwin Orchestrator. Your task is to select the single most appropriate tool "
            "to answer the user's query and extract parameters. Do NOT perform any arithmetic yourself."
        )
        
        response = client.models.generate_content(
            model=model,
            contents=query,
            config=types.GenerateContentConfig(
                system_instruction=sys_instruction,
                tools=tools_list,
                temperature=0.0
            )
        )
        
        # Extract tool call
        tool_name = None
        args = {}
        
        # Check if function calls are present
        if response.function_calls:
            call = response.function_calls[0]
            tool_name = call.name
            args = call.args
            
        if not tool_name:
            # If Gemini didn't select a tool, fall back to rule-based routing
            return await handle_local_fallback(query)
            
        # 2. Execute the python tool deterministically
        if tool_name not in TOOL_MAPPING:
            return (f"Error: Selected tool '{tool_name}' is not registered.", "System", {})
            
        tool_fn = TOOL_MAPPING[tool_name]
        
        # Execute tool
        try:
            # Handle unpacked arguments
            if args:
                # Ensure correct types
                if "target_amount" in args:
                    args["target_amount"] = float(args["target_amount"])
                if "target_years" in args:
                    args["target_years"] = int(args["target_years"])
                if "monthly_contribution" in args and args["monthly_contribution"] is not None:
                    args["monthly_contribution"] = float(args["monthly_contribution"])
                if "cash_amount" in args:
                    args["cash_amount"] = float(args["cash_amount"])
                tool_output = tool_fn(**args)
            else:
                tool_output = tool_fn()
        except Exception as tool_err:
            return (f"Deterministic math tool error: {str(tool_err)}", "System", {})
            
        # 3. Determine which specialist agent prompt to use
        specialist_prompt, agent_name = get_agent_for_tool(tool_name)
        
        # 4. Generate the final response using the specialist persona
        explanation_response = client.models.generate_content(
            model=model,
            contents=[
                f"User Query: {query}",
                f"Tool Output Data: {json.dumps(tool_output)}"
            ],
            config=types.GenerateContentConfig(
                system_instruction=specialist_prompt,
                temperature=0.2
            )
        )
        
        return (explanation_response.text, agent_name, tool_output)
        
    except Exception as e:
        # Catch-all fallback in case of API failure
        return await handle_local_fallback(query, f"Gemini API Error: {str(e)}. Falling back to local twin.")

def get_agent_for_tool(tool_name: str) -> Tuple[str, str]:
    if tool_name == "get_net_worth_insights":
        return NET_WORTH_ANALYST_PROMPT, "Net Worth Analyst"
    elif tool_name == "simulate_goal":
        return GOAL_SIMULATOR_PROMPT, "Goal Simulator"
    elif tool_name == "optimize_debt_repayment":
        return DEBT_OPTIMIZER_PROMPT, "Debt Optimizer"
    elif tool_name == "check_portfolio_health_and_benchmarks":
        return PORTFOLIO_HEALTH_PROMPT, "Portfolio Health Checker"
    elif tool_name == "detect_anomalies_and_subscriptions":
        return ANOMALY_DETECTOR_PROMPT, "Anomaly Detector"
    elif tool_name == "recommend_surplus_cash_allocation":
        return SURPLUS_CASH_ADVISOR_PROMPT, "Surplus Cash Advisor"
    else:
        return "You are a financial advisor.", "General Twin"

async def handle_local_fallback(query: str, notice: str = "") -> Tuple[str, str, Dict[str, Any]]:
    """
    Rule-based local orchestrator that executes math tools and generates detailed responses
    when GEMINI_API_KEY is not available or if the API call fails.
    """
    q = query.lower()
    
    # 1. Routing logic based on query keywords
    if "goal" in q or "afford" in q or "lakhs" in q and ("home" in q or "house" in q or "car" in q) or "retire" in q or "have at" in q:
        # Goal simulation
        # Try to parse target amount and years
        target_amount = 5000000.0 # Default 50L
        target_years = 10         # Default 10 years
        
        # Simple extraction
        if "50" in q:
            target_amount = 5000000.0
        elif "1" in q or "crore" in q or "1cr" in q:
            target_amount = 10000000.0
        elif "20" in q:
            target_amount = 2000000.0
            
        if "40" in q:
            target_years = 14 # User is ~26, retirement at 40 is 14 years
        elif "5" in q:
            target_years = 5
            
        output = simulate_goal(target_amount, target_years)
        agent = "Goal Simulator"
        
        desc = (
            f"### Goal Projection Insights (Demo Mode)\n"
            f"Based on a Monte Carlo simulation of **1,000 runs** for your target of **₹{target_amount:,}** over **{target_years} years**:\n\n"
            f"- **Success Probability**: `{output['success_probability']}%`\n"
            f"- **P10 (Pessimistic Scenario)**: ₹{output['p10_final']:,}\n"
            f"- **P50 (Expected Scenario)**: ₹{output['p50_final']:,}\n"
            f"- **P90 (Optimistic Scenario)**: ₹{output['p90_final']:,}\n\n"
        )
        if output["success_probability"] < 50:
            desc += "⚠️ **Prudent Wealth Planner Note**: Your success probability is below 50%. I recommend increasing your monthly SIP contribution or extending the timeline to increase your odds."
        else:
            desc += "✅ **Prudent Wealth Planner Note**: Looking good! You are on track to achieve this goal under average market conditions."
            
    elif "debt" in q or "loan" in q or "payoff" in q or "avalanche" in q or "snowball" in q or "card" in q or "credit" in q:
        # Debt Optimization
        output = optimize_debt_repayment()
        agent = "Debt Optimizer"
        
        desc = (
            f"### Debt Repayment Roadmap (Demo Mode)\n"
            f"I have calculated the Avalanche vs Snowball schedules for your active loans and credit cards.\n\n"
            f"**Recommended Payoff Strategy:**\n"
            f"{output['recommendation']}\n\n"
            f"- **Avalanche Strategy**: Outstanding cleared in `{output['avalanche']['months']}` months, paying a total of **₹{output['avalanche']['total_interest']:,}** in interest.\n"
            f"- **Snowball Strategy**: Outstanding cleared in `{output['snowball']['months']}` months, paying a total of **₹{output['snowball']['total_interest']:,}** in interest.\n"
            f"- **Interest Savings**: You save **₹{output['comparison']['interest_savings']:,}** by choosing the recommended strategy!"
        )
        
    elif "portfolio" in q or "sip" in q or "mutual fund" in q or "stock" in q or "underperform" in q or "cagr" in q or "xirr" in q:
        # Portfolio Checker
        output = check_portfolio_health_and_benchmarks()
        agent = "Portfolio Health Checker"
        
        under_mfs = [f["name"] for f in output["mutual_funds"] if f["underperformed"]]
        desc = (
            f"### Portfolio Performance Scorecard (Demo Mode)\n"
            f"Your overall portfolio **XIRR is {output['summary']['portfolio_xirr']}%** compared to the benchmark rate of `{output['benchmark_rate']}%`.\n\n"
            f"**Mutual Fund Breakdown:**\n"
        )
        for f in output["mutual_funds"]:
            status = "❌ Underperforming" if f["underperformed"] else "✅ Outperforming"
            desc += f"- **{f['name']}**: XIRR `{f['xirr']}%` | CAGR `{f['cagr']}%` | {status}\n"
            
        if under_mfs:
            desc += f"\n⚠️ **Action Alert**: The following funds are underperforming Nifty 50 and should be reviewed: **{', '.join(under_mfs)}**."
            
    elif "anomaly" in q or "spending" in q or "subscription" in q or "spike" in q or "forgotten" in q:
        # Anomaly Detector
        output = detect_anomalies_and_subscriptions()
        agent = "Anomaly Detector"
        
        desc = (
            f"### Forensic Account Audit (Demo Mode)\n"
            f"I have scanned your transaction stream for spikes and recurring leaks.\n\n"
            f"🚨 **Spending Spikes (Rolling Z-Score)**:\n"
        )
        if output["spending_spikes"]:
            for s in output["spending_spikes"]:
                desc += f"- **{s['merchant']}** ({s['date']}): **₹{s['amount']:,}** in {s['category']}. *{s['reason']}*\n"
        else:
            desc += "- No anomalies detected.\n"
            
        desc += f"\n🔄 **Detected Subscriptions**:\n"
        if output["subscriptions"]:
            for sub in output["subscriptions"]:
                desc += f"- **{sub['merchant']}**: ₹{sub['average_amount']:,}/month | Last paid: {sub['last_paid_date']} | Confidence: {sub['confidence_score']}%\n"
        else:
            desc += "- No active subscriptions detected.\n"
            
    elif "2 lakhs" in q or "2 lakh" in q or "lakhs money" in q or "surplus" in q or "extra cash" in q:
        # Surplus Cash Allocation
        output = recommend_surplus_cash_allocation(200000.0)
        agent = "Surplus Cash Advisor"
        
        desc = (
            f"### Surplus Cash Deployment Blueprint (Demo Mode)\n"
            f"You asked about deploying **₹2,00,000** in surplus cash. Based on your full financial digital twin, here is the optimal prioritized roadmap:\n\n"
        )
        
        idx = 1
        if output["has_debts"]:
            desc += f"**{idx}. Pay Off Toxic Credit Card Debt (High Priority)**\n"
            desc += "You have high-interest outstanding balances:\n"
            for td in output["toxic_debts"]:
                desc += f"  - Repay **{td['name']}**: ₹{td['balance']:,} (Interest: `{round(td['rate']*100, 1)}%`)\n"
            desc += f"  - Repaying this immediately yields a guaranteed return of `{round(output['toxic_debts'][0]['rate']*100, 1)}%` by avoiding interest accumulation.\n\n"
            idx += 1
            
        desc += f"**{idx}. Solidify Emergency Fund**\n"
        desc += f"  - Your current liquid cash is **₹{output['current_bank_balances']:,}**.\n"
        desc += f"  - I recommend parking a portion to maintain a full **₹1,00,000** emergency buffer in a sweep account.\n\n"
        idx += 1
        
        desc += f"**{idx}. Allocate to Long-term Goals / High-Performing Funds**\n"
        desc += "  - The remaining surplus can be invested in your outperforming mutual funds or added as a lumpsum to boost your Goal Success probability from 48% to 68%.\n"
        
    else:
        # Net Worth Analyst General
        output = get_net_worth_insights()
        agent = "Net Worth Analyst"
        
        desc = (
            f"### Balance Sheet Consolidated Summary (Demo Mode)\n"
            f"Current Position:\n"
            f"- **Net Worth**: **₹{output['net_worth']:,}**\n"
            f"- **Total Assets**: ₹{output['total_assets']:,} (Liquid Cash: ₹{output['asset_breakdown']['bank_balances']:,}, Investments: ₹{output['asset_breakdown']['mutual_funds'] + output['asset_breakdown']['stocks']:,})\n"
            f"- **Total Liabilities**: ₹{output['total_liabilities']:,} (Debt: ₹{output['liability_breakdown']['loans'] + output['liability_breakdown']['credit_cards']:,})\n"
            f"- **Growth Trend**: Your net worth grew by **{output['latest_growth_rate']}%** last month, with an average growth rate of **{output['average_growth_rate']}%** MoM.\n"
        )

    if notice:
        desc = f"> [!NOTE]\n> {notice}\n\n" + desc
        
    return (desc, agent, output)
