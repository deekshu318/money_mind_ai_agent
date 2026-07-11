import httpx
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server on port 8001 to prevent conflicts
mcp = FastMCP("FinTwin Insights Server", port=8001)

BACKEND_URL = "http://127.0.0.1:8000"

def fetch_insights_from_backend() -> dict:
    try:
        response = httpx.get(f"{BACKEND_URL}/api/insights/computed", timeout=5.0)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        return {"error": f"Could not connect to FinTwin active session backend: {str(e)}"}
    return {"error": "No active FinTwin session or backend is offline."}

@mcp.tool()
def get_fintwin_net_worth_trend() -> str:
    """
    Exposes FinTwin's computed net worth trend, total assets/liabilities,
    and MoM growth rate from the active session.
    """
    data = fetch_insights_from_backend()
    if "error" in data:
        return data["error"]
        
    nw_data = data.get("net_worth_trend", {})
    if not nw_data:
        return "No computed net worth data available. Ensure you are connected to FinTwin."
        
    return (
        f"### FinTwin Net Worth Insights\n"
        f"- **Net Worth**: ₹{nw_data.get('net_worth', 0):,}\n"
        f"- **Total Assets**: ₹{nw_data.get('total_assets', 0):,}\n"
        f"- **Total Liabilities**: ₹{nw_data.get('total_liabilities', 0):,}\n"
        f"- **Last MoM Growth**: {nw_data.get('latest_growth_rate', 0)}%\n"
        f"- **Asset Breakdown**: {nw_data.get('asset_breakdown', {})}\n"
        f"- **Liability Breakdown**: {nw_data.get('liability_breakdown', {})}\n"
    )

@mcp.tool()
def get_fintwin_debt_plan() -> str:
    """
    Exposes FinTwin's computed Avalanche vs Snowball payoff timeline
    and savings comparisons.
    """
    data = fetch_insights_from_backend()
    if "error" in data:
        return data["error"]
        
    debt_data = data.get("debt_payoff_plan", {})
    if not debt_data:
        return "No active debt plan computed. Ensure you have outstanding debt and simulator is active."
        
    av = debt_data.get("avalanche", {})
    sb = debt_data.get("snowball", {})
    comp = debt_data.get("comparison", {})
    
    return (
        f"### FinTwin Debt Payoff Roadmap\n"
        f"- **Avalanche Timeline**: {av.get('months', 0)} months (Total Interest: ₹{av.get('total_interest', 0):,})\n"
        f"- **Snowball Timeline**: {sb.get('months', 0)} months (Total Interest: ₹{sb.get('total_interest', 0):,})\n"
        f"- **Interest Savings**: ₹{comp.get('interest_savings', 0):,} saved using recommended plan\n"
        f"- **Payoff Steps**: {debt_data.get('recommendation', '')}\n"
    )

@mcp.tool()
def get_fintwin_portfolio_scorecard() -> str:
    """
    Exposes holdings CAGR/XIRR performance, including underperforming mutual funds.
    """
    data = fetch_insights_from_backend()
    if "error" in data:
        return data["error"]
        
    port_data = data.get("portfolio", {})
    if not port_data:
        return "No portfolio scorecard computed. Ensure holdings data is loaded."
        
    summary = port_data.get("summary", {})
    mfs = port_data.get("mutual_funds", [])
    stocks = port_data.get("stocks", [])
    
    mf_lines = "\n".join([f"  - {f['name']}: XIRR {f['xirr']}% | CAGR {f['cagr']}% | Underperformed Nifty 50: {f['underperformed']}" for f in mfs])
    stock_lines = "\n".join([f"  - {s['symbol']}: XIRR {s['xirr']}% | CAGR {s['cagr']}% | Underperformed Nifty 50: {s['underperformed']}" for s in stocks])
    
    return (
        f"### FinTwin Portfolio Performance Scorecard\n"
        f"- **Total Invested**: ₹{summary.get('total_invested', 0):,}\n"
        f"- **Current Value**: ₹{summary.get('total_current', 0):,}\n"
        f"- **Total Gain/Loss**: ₹{summary.get('total_gain', 0):,}\n"
        f"- **Overall Portfolio XIRR**: {summary.get('portfolio_xirr', 0)}%\n"
        f"- **Mutual Fund Holdings**:\n{mf_lines}\n"
        f"- **Stock Holdings**:\n{stock_lines}\n"
    )

@mcp.tool()
def get_fintwin_anomaly_alerts() -> str:
    """
    Exposes spending spikes (rolling z-score) and active subscriptions.
    """
    data = fetch_insights_from_backend()
    if "error" in data:
        return data["error"]
        
    anom_data = data.get("anomalies", {})
    if not anom_data:
        return "No spending audits computed. Ensure transactions are loaded."
        
    spikes = anom_data.get("spending_spikes", [])
    subs = anom_data.get("subscriptions", [])
    
    spike_lines = "\n".join([f"  - {s['date']} | {s['merchant']} | ₹{s['amount']:,} (Z-Score: {s['z_score']}) | {s['reason']}" for s in spikes])
    sub_lines = "\n".join([f"  - {sub['merchant']} | {sub['frequency']} | Avg Cost: ₹{sub['average_amount']:,}/month | Confidence: {sub['confidence_score']}%" for sub in subs])
    
    return (
        f"### FinTwin Security & Audit Alerts\n"
        f"- **Spending Spikes (Rolling Z-Score)**:\n{spike_lines if spikes else '  - None'}\n"
        f"- **Detected Active Subscriptions**:\n{sub_lines if subs else '  - None'}\n"
    )

if __name__ == "__main__":
    # Start the server (SSE transport)
    # We set the port using the environment variable FASTMCP_PORT
    import os
    os.environ["FASTMCP_PORT"] = "8001"
    mcp.run(transport="sse")
