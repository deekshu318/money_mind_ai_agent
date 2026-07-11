import numpy as np
from typing import Dict, List, Any

def run_monte_carlo_simulation(
    initial_value: float,
    monthly_contribution: float,
    target_amount: float,
    target_years: int,
    expected_return_mean: float,
    expected_return_std: float,
    runs: int = 1000,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Runs a Monte Carlo simulation to project the future value of investments.
    Returns timelines for P10, P50, P90 percentiles and the success probability of reaching the goal.
    
    expected_return_mean: Annual expected return (e.g., 0.12 for 12%)
    expected_return_std: Annual expected volatility (e.g., 0.15 for 15%)
    """
    np.random.seed(seed)
    
    months = target_years * 12
    if months <= 0:
        return {
            "success_probability": 0.0,
            "p10_final": initial_value,
            "p50_final": initial_value,
            "p90_final": initial_value,
            "timeline": []
        }
        
    # Convert annual figures to monthly
    # Monthly return mean and std
    monthly_mean = expected_return_mean / 12.0
    monthly_std = expected_return_std / np.sqrt(12.0)
    
    # Store results for each run at each month
    # Shape: (runs, months + 1)
    results = np.zeros((runs, months + 1))
    results[:, 0] = initial_value
    
    for m in range(1, months + 1):
        # Generate random returns for all runs
        random_returns = np.random.normal(monthly_mean, monthly_std, runs)
        # Calculate new balances
        results[:, m] = (results[:, m - 1] * (1.0 + random_returns)) + monthly_contribution
        
    # Extract percentiles for each month
    # P10: 10th percentile (conservative/low outcome)
    # P50: 50th percentile (median)
    # P90: 90th percentile (aggressive/high outcome)
    p10_timeline = np.percentile(results, 10, axis=0)
    p50_timeline = np.percentile(results, 50, axis=0)
    p90_timeline = np.percentile(results, 90, axis=0)
    
    # Calculate success probability at the final month
    final_values = results[:, -1]
    successes = np.sum(final_values >= target_amount)
    success_probability = float(successes) / runs
    
    # Format timeline for plotting
    timeline_data = []
    for m in range(months + 1):
        year = m / 12.0
        timeline_data.append({
            "month": m,
            "year": round(year, 2),
            "p10": round(p10_timeline[m], 2),
            "p50": round(p50_timeline[m], 2),
            "p90": round(p90_timeline[m], 2)
        })
        
    return {
        "success_probability": round(success_probability * 100, 2), # percentage
        "p10_final": round(p10_timeline[-1], 2),
        "p50_final": round(p50_timeline[-1], 2),
        "p90_final": round(p90_timeline[-1], 2),
        "timeline": timeline_data,
        "parameters": {
            "initial_value": initial_value,
            "monthly_contribution": monthly_contribution,
            "target_amount": target_amount,
            "target_years": target_years,
            "expected_return_mean": expected_return_mean,
            "expected_return_std": expected_return_std
        }
    }
