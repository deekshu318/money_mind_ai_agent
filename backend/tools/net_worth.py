from typing import Dict, List, Any

def consolidate_net_worth(assets: Dict[str, float], liabilities: Dict[str, float]) -> Dict[str, Any]:
    """
    Consolidates assets and liabilities into total values and calculates net worth.
    """
    total_assets = sum(assets.values())
    total_liabilities = sum(liabilities.values())
    net_worth = total_assets - total_liabilities
    
    return {
        "total_assets": round(total_assets, 2),
        "total_liabilities": round(total_liabilities, 2),
        "net_worth": round(net_worth, 2),
        "asset_breakdown": {k: round(v, 2) for k, v in assets.items()},
        "liability_breakdown": {k: round(v, 2) for k, v in liabilities.items()}
    }

def calculate_growth_rate(history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculates month-over-month growth rates from historical net worth data.
    """
    if len(history) < 2:
        return {
            "history_with_growth": history,
            "latest_growth_rate": 0.0,
            "average_growth_rate": 0.0
        }
    
    history_sorted = sorted(history, key=lambda x: x["month"])
    history_with_growth = []
    growth_rates = []
    
    # First month has no growth rate
    history_with_growth.append({
        "month": history_sorted[0]["month"],
        "net_worth": history_sorted[0]["net_worth"],
        "growth_rate": 0.0
    })
    
    for i in range(1, len(history_sorted)):
        prev = history_sorted[i - 1]["net_worth"]
        curr = history_sorted[i]["net_worth"]
        if prev == 0:
            growth = 0.0
        else:
            growth = (curr - prev) / prev
        growth_rates.append(growth)
        history_with_growth.append({
            "month": history_sorted[i]["month"],
            "net_worth": curr,
            "growth_rate": round(growth, 4)
        })
        
    latest_growth = growth_rates[-1] if growth_rates else 0.0
    avg_growth = sum(growth_rates) / len(growth_rates) if growth_rates else 0.0
    
    return {
        "history_with_growth": history_with_growth,
        "latest_growth_rate": round(latest_growth * 100, 2), # percentage
        "average_growth_rate": round(avg_growth * 100, 2)    # percentage
    }
