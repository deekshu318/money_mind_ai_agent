from backend.tools.goal_simulator import run_monte_carlo_simulation

def test_run_monte_carlo_simulation():
    initial_value = 10000.0
    monthly_contribution = 1000.0
    target_amount = 25000.0
    target_years = 1
    expected_return_mean = 0.12
    expected_return_std = 0.15
    
    result = run_monte_carlo_simulation(
        initial_value,
        monthly_contribution,
        target_amount,
        target_years,
        expected_return_mean,
        expected_return_std,
        runs=500,
        seed=42
    )
    
    assert "success_probability" in result
    assert "p50_final" in result
    assert len(result["timeline"]) == 13 # 12 months + initial
    assert result["p10_final"] <= result["p50_final"] <= result["p90_final"]
