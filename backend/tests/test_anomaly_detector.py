from backend.tools.anomaly_detector import detect_anomalies

def test_detect_anomalies():
    transactions = [
        {"date": "2026-01-01", "amount": 2000.0, "merchant": "Gym", "category": "Fitness"},
        {"date": "2026-02-01", "amount": 2000.0, "merchant": "Gym", "category": "Fitness"},
        {"date": "2026-03-01", "amount": 2000.0, "merchant": "Gym", "category": "Fitness"},
        {"date": "2026-03-05", "amount": 500.0, "merchant": "Cafe", "category": "Food"},
        {"date": "2026-03-06", "amount": 600.0, "merchant": "Cafe", "category": "Food"},
        # Spike in Food category
        {"date": "2026-03-10", "amount": 15000.0, "merchant": "Expensive Dining", "category": "Food"}
    ]
    
    result = detect_anomalies(transactions, z_threshold=1.5)
    
    # Gym should be recognized as monthly subscription
    assert len(result["subscriptions"]) == 1
    assert result["subscriptions"][0]["merchant"] == "Gym"
    assert result["subscriptions"][0]["frequency"] == "Monthly"
    
    # Spike at Expensive Dining should be flagged
    assert len(result["spending_spikes"]) >= 1
    assert any(s["merchant"] == "Expensive Dining" for s in result["spending_spikes"])
