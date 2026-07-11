from datetime import date
from backend.tools.portfolio import calculate_cagr, calculate_xirr, analyze_portfolio_holdings

def test_calculate_cagr():
    cagr = calculate_cagr(100.0, 144.0, 2.0)
    assert round(cagr, 2) == 0.20 # 20% annual growth

def test_calculate_xirr():
    # Invest 100 on Jan 1, 2025. Get 110 on Jan 1, 2026. XIRR is 10%.
    flows = [
        (date(2025, 1, 1), -100.0),
        (date(2026, 1, 1), 110.0)
    ]
    rate = calculate_xirr(flows)
    assert round(rate, 2) == 0.10

def test_analyze_portfolio_holdings():
    mutual_funds = [
        {
            "fund_name": "Fund A",
            "current_value": 120000.0,
            "invested_value": 100000.0,
            "transactions": [
                {"date": "2025-07-11", "amount": -100000.0, "type": "BUY"}
            ]
        }
    ]
    stocks = []
    
    result = analyze_portfolio_holdings(mutual_funds, stocks, benchmark_rate=0.10, current_date_str="2026-07-11")
    assert len(result["mutual_funds"]) == 1
    assert result["mutual_funds"][0]["gain"] == 20000.0
    assert result["mutual_funds"][0]["xirr"] == 20.0 # Exactly 1 year, 20% gain
    assert result["mutual_funds"][0]["underperformed"] is False
