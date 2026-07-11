from backend.tools.debt_optimizer import optimize_debts, simulate_payoff

def test_optimize_debts():
    debts = [
        {"name": "Card A", "principal": 10000.0, "rate": 0.36, "min_payment": 500.0},
        {"name": "Card B", "principal": 20000.0, "rate": 0.12, "min_payment": 600.0}
    ]
    extra = 1000.0
    
    result = optimize_debts(debts, extra)
    
    assert "avalanche" in result
    assert "snowball" in result
    assert "comparison" in result
    assert "recommendation" in result
    
    # Card A has higher interest (36%). Avalanche should pay it off faster.
    assert result["avalanche"]["total_interest"] <= result["snowball"]["total_interest"]
