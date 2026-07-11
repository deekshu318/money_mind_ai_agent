from datetime import datetime, date
from typing import List, Dict, Any, Tuple

def parse_date(date_val: Any) -> date:
    if isinstance(date_val, date):
        return date_val
    if isinstance(date_val, datetime):
        return date_val.date()
    # Assume it's a string
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_val, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Could not parse date: {date_val}")

def calculate_cagr(invested_value: float, current_value: float, years: float) -> float:
    """
    Calculates compound annual growth rate.
    """
    if invested_value <= 0 or current_value <= 0 or years <= 0:
        return 0.0
    return (current_value / invested_value) ** (1.0 / years) - 1.0

def calculate_xirr(cash_flows: List[Tuple[date, float]], guess: float = 0.1) -> float:
    """
    Calculates the Extended Internal Rate of Return (XIRR) using the Secant Method.
    cash_flows is a list of tuples (date, amount).
    Outflows (investments) are negative. Inflows (redemptions or current value) are positive.
    """
    if len(cash_flows) < 2:
        return 0.0
        
    # Sort cash flows by date
    flows = sorted(cash_flows, key=lambda x: x[0])
    t0 = flows[0][0]
    
    # Check if there is at least one positive and one negative cash flow
    has_negative = any(cf[1] < 0 for cf in flows)
    has_positive = any(cf[1] > 0 for cf in flows)
    if not (has_negative and has_positive):
        return 0.0

    def f(r: float) -> float:
        # Sum of CF_i / (1 + r)^((d_i - t0)/365.0)
        total = 0.0
        for d, amt in flows:
            days = (d - t0).days
            # Avoid complex numbers if (1 + r) is negative
            val = 1.0 + r
            if val <= 0:
                # Penalize negative rates below -100%
                total += amt * 1e6
            else:
                total += amt / (val ** (days / 365.0))
        return total

    # Secant Method
    r0 = guess
    r1 = guess + 0.01
    
    max_iter = 100
    tolerance = 1e-6
    
    for _ in range(max_iter):
        fr0 = f(r0)
        fr1 = f(r1)
        
        if abs(fr1 - fr0) < 1e-12:
            break
            
        r_next = r1 - fr1 * (r1 - r0) / (fr1 - fr0)
        
        # Check convergence
        if abs(r_next - r1) < tolerance:
            return r_next
            
        r0 = r1
        r1 = r_next
        
    return r1

def analyze_portfolio_holdings(
    mutual_funds: List[Dict[str, Any]],
    stocks: List[Dict[str, Any]],
    benchmark_rate: float = 0.12, # 12% standard benchmark
    current_date_str: str = "2026-07-11"
) -> Dict[str, Any]:
    """
    Analyzes mutual funds and stock holdings. Calculates performance (CAGR/XIRR) and 
    compares each holding against a benchmark rate.
    """
    analysis_date = parse_date(current_date_str)
    mf_analysis = []
    stock_analysis = []
    
    # Process Mutual Funds
    for fund in mutual_funds:
        name = fund["fund_name"]
        curr_val = fund["current_value"]
        inv_val = fund["invested_value"]
        txs = fund.get("transactions", [])
        
        # Build cash flows for XIRR
        cash_flows = []
        earliest_date = None
        for tx in txs:
            tx_date = parse_date(tx["date"])
            if earliest_date is None or tx_date < earliest_date:
                earliest_date = tx_date
            cash_flows.append((tx_date, tx["amount"]))
            
        # Add current valuation as a positive inflow on analysis date
        cash_flows.append((analysis_date, curr_val))
        
        xirr_val = calculate_xirr(cash_flows)
        
        # Calculate years held since earliest transaction for CAGR
        years = 0.0
        cagr_val = 0.0
        if earliest_date:
            days = (analysis_date - earliest_date).days
            years = days / 365.25
            cagr_val = calculate_cagr(inv_val, curr_val, years)
            
        underperformed = xirr_val < benchmark_rate
        
        mf_analysis.append({
            "name": name,
            "invested_value": round(inv_val, 2),
            "current_value": round(curr_val, 2),
            "gain": round(curr_val - inv_val, 2),
            "xirr": round(xirr_val * 100, 2), # percentage
            "cagr": round(cagr_val * 100, 2), # percentage
            "underperformed": underperformed,
            "years_held": round(years, 2)
        })
        
    # Process Stocks
    for stock in stocks:
        symbol = stock["symbol"]
        curr_val = stock["current_value"]
        inv_val = stock["invested_value"]
        txs = stock.get("transactions", [])
        
        cash_flows = []
        earliest_date = None
        for tx in txs:
            tx_date = parse_date(tx["date"])
            if earliest_date is None or tx_date < earliest_date:
                earliest_date = tx_date
            cash_flows.append((tx_date, tx["amount"]))
            
        cash_flows.append((analysis_date, curr_val))
        
        xirr_val = calculate_xirr(cash_flows)
        
        years = 0.0
        cagr_val = 0.0
        if earliest_date:
            days = (analysis_date - earliest_date).days
            years = days / 365.25
            cagr_val = calculate_cagr(inv_val, curr_val, years)
            
        underperformed = xirr_val < benchmark_rate
        
        stock_analysis.append({
            "symbol": symbol,
            "invested_value": round(inv_val, 2),
            "current_value": round(curr_val, 2),
            "gain": round(curr_val - inv_val, 2),
            "xirr": round(xirr_val * 100, 2),
            "cagr": round(cagr_val * 100, 2),
            "underperformed": underperformed,
            "years_held": round(years, 2)
        })
        
    # Summary calculations
    total_inv = sum(item["invested_value"] for item in mf_analysis + stock_analysis)
    total_curr = sum(item["current_value"] for item in mf_analysis + stock_analysis)
    total_gain = total_curr - total_inv
    
    # Portfolio XIRR (all transactions combined)
    portfolio_flows = []
    for fund in mutual_funds:
        for tx in fund.get("transactions", []):
            portfolio_flows.append((parse_date(tx["date"]), tx["amount"]))
    for stock in stocks:
        for tx in stock.get("transactions", []):
            portfolio_flows.append((parse_date(tx["date"]), tx["amount"]))
            
    portfolio_flows.append((analysis_date, total_curr))
    portfolio_xirr = calculate_xirr(portfolio_flows)
    
    return {
        "mutual_funds": mf_analysis,
        "stocks": stock_analysis,
        "summary": {
            "total_invested": round(total_inv, 2),
            "total_current": round(total_curr, 2),
            "total_gain": round(total_gain, 2),
            "portfolio_xirr": round(portfolio_xirr * 100, 2)
        },
        "benchmark_rate": round(benchmark_rate * 100, 2)
    }
