import pandas as pd
import numpy as np
from typing import List, Dict, Any

def detect_anomalies(transactions: List[Dict[str, Any]], z_threshold: float = 2.0) -> Dict[str, Any]:
    """
    Flags unusual transactions using a z-score method and detects likely subscriptions
    using merchant recurring-clustering logic.
    """
    if not transactions:
        return {
            "spending_spikes": [],
            "subscriptions": []
        }
        
    df = pd.DataFrame(transactions)
    df["date"] = pd.to_datetime(df["date"])
    df["amount"] = df["amount"].astype(float)
    
    # 1. Detect Spikes (Z-Score on amounts grouped by category)
    spikes = []
    
    # We do a leave-one-out z-score to prevent outlier masking
    for idx, row in df.iterrows():
        category = row["category"]
        other_txs = df[(df["category"] == category) & (df.index != idx)]
        
        # If there are fewer than 2 other transactions in the category, compare against other transactions globally
        if len(other_txs) < 2:
            other_txs = df[df.index != idx]
            
        if len(other_txs) >= 2:
            mean_val = other_txs["amount"].mean()
            std_val = other_txs["amount"].std()
        else:
            mean_val = row["amount"]
            std_val = 0.0
            
        if std_val is None or pd.isna(std_val) or std_val == 0:
            z_score = 0.0
        else:
            z_score = (row["amount"] - mean_val) / std_val
            
        if z_score > z_threshold:
            spikes.append({
                "date": row["date"].strftime("%Y-%m-%d"),
                "merchant": row["merchant"],
                "amount": float(row["amount"]),
                "category": row["category"],
                "z_score": round(float(z_score), 2),
                "category_mean": round(float(mean_val), 2),
                "reason": f"Amount ₹{row['amount']} is {round(z_score, 1)} standard deviations above the baseline average (₹{round(mean_val, 2)}) for {row['category']}."
            })
                
    # Sort spikes by z-score descending
    spikes.sort(key=lambda x: x["z_score"], reverse=True)
    
    # 2. Detect Recurring Subscriptions
    subscriptions = []
    # Group by merchant (normalized)
    for merchant, group in df.groupby("merchant"):
        # We need at least 3 transactions to identify a pattern
        if len(group) < 3:
            continue
            
        group_sorted = group.sort_values("date")
        # Calculate day intervals between consecutive transactions
        intervals = group_sorted["date"].diff().dt.days.dropna().tolist()
        amounts = group_sorted["amount"].tolist()
        
        mean_interval = np.mean(intervals) if intervals else 0.0
        std_interval = np.std(intervals) if intervals else 0.0
        
        mean_amount = np.mean(amounts)
        std_amount = np.std(amounts)
        coeff_variation_amount = std_amount / mean_amount if mean_amount > 0 else 1.0
        
        # Criteria for subscription:
        # - Intervals are stable (e.g., standard deviation of interval is small, say <= 5 days)
        # - Mean interval matches standard billing cycles:
        #   - Monthly: ~28-32 days
        #   - Weekly: ~6-8 days
        #   - Quarterly: ~88-92 days
        #   - Annual: ~360-370 days
        # - Amount is relatively stable (Coeff of variation < 0.1)
        
        is_recurring = False
        frequency = "Unknown"
        
        if std_interval <= 5.0: # stable intervals
            if 25.0 <= mean_interval <= 35.0:
                is_recurring = True
                frequency = "Monthly"
            elif 6.0 <= mean_interval <= 8.0:
                is_recurring = True
                frequency = "Weekly"
            elif 80.0 <= mean_interval <= 100.0:
                is_recurring = True
                frequency = "Quarterly"
            elif 350.0 <= mean_interval <= 380.0:
                is_recurring = True
                frequency = "Annual"
            elif len(intervals) >= 2:
                # Custom recurrence
                is_recurring = True
                frequency = f"Custom (Every {round(mean_interval, 1)} days)"
                
        # Validate that amount is consistent
        if is_recurring and coeff_variation_amount <= 0.15:
            last_tx = group_sorted.iloc[-1]
            subscriptions.append({
                "merchant": merchant,
                "frequency": frequency,
                "average_amount": round(float(mean_amount), 2),
                "last_paid_date": last_tx["date"].strftime("%Y-%m-%d"),
                "category": last_tx["category"],
                "confidence_score": round((1.0 - (std_interval / mean_interval)) * 100, 1) if mean_interval > 0 else 0.0
            })
            
    return {
        "spending_spikes": spikes,
        "subscriptions": subscriptions
    }
