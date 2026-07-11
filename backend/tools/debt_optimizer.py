from typing import List, Dict, Any
import copy

def optimize_debts(debts_list: List[Dict[str, Any]], extra_monthly_payment: float) -> Dict[str, Any]:
    """
    Simulates and compares Debt Avalanche (highest interest rate first) and
    Debt Snowball (lowest balance first) payoff strategies.
    
    Each debt in debts_list:
    {
        "name": str,
        "principal": float, # current outstanding balance
        "rate": float,      # annual interest rate (e.g., 0.12 for 12%)
        "min_payment": float
    }
    """
    if not debts_list:
        return {
            "avalanche": {"months": 0, "total_interest": 0.0, "schedule": []},
            "snowball": {"months": 0, "total_interest": 0.0, "schedule": []},
            "recommendation": "No debts to optimize."
        }

    # Run Avalanche simulation
    avalanche_result = simulate_payoff(debts_list, extra_monthly_payment, strategy="avalanche")
    
    # Run Snowball simulation
    snowball_result = simulate_payoff(debts_list, extra_monthly_payment, strategy="snowball")
    
    # Generate recommendation
    avalanche_interest = avalanche_result["total_interest"]
    snowball_interest = snowball_result["total_interest"]
    avalanche_months = avalanche_result["months"]
    snowball_months = snowball_result["months"]
    
    interest_savings = snowball_interest - avalanche_interest
    time_savings = snowball_months - avalanche_months
    
    if interest_savings > 0.01:
        rec = (
            f"Recommend **Debt Avalanche** strategy. It saves you ₹{round(interest_savings, 2):,} in interest "
            f"and makes you debt-free in {avalanche_months} months (compared to {snowball_months} months in Snowball)."
        )
    elif interest_savings < -0.01:
        rec = (
            f"Recommend **Debt Snowball** strategy. It saves you ₹{round(-interest_savings, 2):,} in interest "
            f"and makes you debt-free in {snowball_months} months (compared to {avalanche_months} months in Avalanche)."
        )
    else:
        # If interest is identical, pick the one that takes fewer months
        if time_savings > 0:
            rec = f"Recommend **Debt Avalanche** as it makes you debt-free {time_savings} months faster."
        elif time_savings < 0:
            rec = f"Recommend **Debt Snowball** as it makes you debt-free {-time_savings} months faster."
        else:
            rec = "Both strategies yield identical results. Debt Avalanche is recommended for mathematical efficiency, while Debt Snowball is recommended for psychological momentum."
            
    return {
        "avalanche": avalanche_result,
        "snowball": snowball_result,
        "comparison": {
            "interest_savings": round(interest_savings, 2),
            "time_savings": time_savings
        },
        "recommendation": rec
    }

def simulate_payoff(debts_list: List[Dict[str, Any]], extra_monthly_payment: float, strategy: str) -> Dict[str, Any]:
    """
    Simulates month-by-month debt payoff under a given strategy.
    strategy: 'avalanche' or 'snowball'
    """
    # Clone debts list to avoid modifying input
    debts = [copy.deepcopy(d) for d in debts_list]
    
    # Initialize state
    months = 0
    total_interest = 0.0
    schedule = []
    
    # Total monthly payment budget = sum of minimums + extra payment
    total_min_payments = sum(d["min_payment"] for d in debts)
    monthly_budget = total_min_payments + extra_monthly_payment
    
    # Capture initial state
    initial_balances = {d["name"]: d["principal"] for d in debts}
    schedule.append({
        "month": 0,
        "balances": initial_balances,
        "total_remaining": sum(d["principal"] for d in debts),
        "interest_paid_this_month": 0.0,
        "total_interest_paid": 0.0
    })
    
    # Maximum safe limit for simulation (e.g., 30 years = 360 months)
    max_months = 360
    
    while any(d["principal"] > 0 for d in debts) and months < max_months:
        months += 1
        interest_this_month = 0.0
        
        # 1. Accrue monthly interest
        for d in debts:
            if d["principal"] > 0:
                monthly_rate = d["rate"] / 12.0
                interest = d["principal"] * monthly_rate
                d["principal"] += interest
                interest_this_month += interest
                total_interest += interest
        
        # 2. Determine target debt for extra payments based on strategy
        # Sort active debts
        active_debts = [d for d in debts if d["principal"] > 0]
        if not active_debts:
            break
            
        if strategy == "avalanche":
            # Highest interest rate first
            active_debts.sort(key=lambda x: x["rate"], reverse=True)
        else:
            # Smallest balance first
            active_debts.sort(key=lambda x: x["principal"])
            
        # Target debt is the first one in sorted active list
        target_debt_name = active_debts[0]["name"]
        
        # 3. Apply payments
        # First, allocate minimum payments to all active debts
        payments_made = {}
        leftover_pool = extra_monthly_payment
        
        # If we have a debt whose balance is less than its min payment, pay balance and roll over the rest.
        for d in debts:
            if d["principal"] <= 0:
                continue
                
            min_payment = d["min_payment"]
            # Balance might be less than minimum payment
            to_pay = min(d["principal"], min_payment)
            d["principal"] -= to_pay
            payments_made[d["name"]] = to_pay
            
            # If the balance was less than min_payment, roll the difference into the leftover pool
            leftover_pool += (min_payment - to_pay)
            
        # Apply the leftover pool to the target debt
        for d in debts:
            if d["name"] == target_debt_name and d["principal"] > 0:
                extra_pay = min(d["principal"], leftover_pool)
                d["principal"] -= extra_pay
                payments_made[d["name"]] = payments_made.get(d["name"], 0.0) + extra_pay
                leftover_pool -= extra_pay
                
                # If target debt is fully paid and there's still leftover, apply to next target
                if leftover_pool > 0:
                    # Re-find active debts and sort
                    remaining_active = [rad for rad in debts if rad["principal"] > 0]
                    if strategy == "avalanche":
                        remaining_active.sort(key=lambda x: x["rate"], reverse=True)
                    else:
                        remaining_active.sort(key=lambda x: x["principal"])
                        
                    for next_d in remaining_active:
                        extra_pay_next = min(next_d["principal"], leftover_pool)
                        next_d["principal"] -= extra_pay_next
                        payments_made[next_d["name"]] = payments_made.get(next_d["name"], 0.0) + extra_pay_next
                        leftover_pool -= extra_pay_next
                        if leftover_pool <= 0:
                            break
                            
        # Capture end-of-month state
        end_balances = {d["name"]: round(max(0.0, d["principal"]), 2) for d in debts}
        schedule.append({
            "month": months,
            "balances": end_balances,
            "total_remaining": round(sum(end_balances.values()), 2),
            "interest_paid_this_month": round(interest_this_month, 2),
            "total_interest_paid": round(total_interest, 2)
        })
        
    return {
        "months": months,
        "total_interest": round(total_interest, 2),
        "schedule": schedule
    }
