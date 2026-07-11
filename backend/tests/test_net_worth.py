from backend.tools.net_worth import consolidate_net_worth, calculate_growth_rate

def test_consolidate_net_worth():
    assets = {
        "bank_balances": 100000.0,
        "mutual_funds": 200000.0
    }
    liabilities = {
        "loans": 50000.0
    }
    result = consolidate_net_worth(assets, liabilities)
    assert result["total_assets"] == 300000.0
    assert result["total_liabilities"] == 50000.0
    assert result["net_worth"] == 250000.0
    assert result["asset_breakdown"]["bank_balances"] == 100000.0

def test_calculate_growth_rate():
    history = [
        {"month": "2025-08", "net_worth": 100000.0},
        {"month": "2025-09", "net_worth": 110000.0},
        {"month": "2025-10", "net_worth": 121000.0}
    ]
    result = calculate_growth_rate(history)
    assert result["latest_growth_rate"] == 10.0 # (121k - 110k) / 110k = 10%
    assert result["average_growth_rate"] == 10.0
    assert len(result["history_with_growth"]) == 3
    assert result["history_with_growth"][2]["growth_rate"] == 0.1
