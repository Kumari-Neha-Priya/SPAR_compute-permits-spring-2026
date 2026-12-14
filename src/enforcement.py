"""One-period permit market with imperfect monitoring

Lab i maximizes R_i(c_i) - price * h_i - mu * F * (c_i - h_i), with
R_i(c) = alpha_i * c - beta_i * c**2 / 2 and 0 <= h_i <= c_i.
The market price is min(full-compliance price, mu * F).
"""

import pandas as pd


def lab_compute_given_cost(alpha, beta, marginal_cost):
    """Optimal nonnegative compute at the given marginal cost"""
    if beta <= 0:
        raise ValueError("beta must be positive")
    return max((alpha - marginal_cost) / beta, 0.0)


def total_compute_given_price(price, alphas, betas):
    return sum(lab_compute_given_cost(a, b, price)
               for a, b in zip(alphas, betas))


def _market_clearing_price(cap, alphas, betas, tolerance=1e-10):
    """Price at which compute demand equals the cap (bisection)"""
    if total_compute_given_price(0.0, alphas, betas) <= cap:
        return 0.0
    lo, hi = 0.0, max(alphas)
    for _ in range(200):
        mid = (lo + hi) / 2
        if abs(total_compute_given_price(mid, alphas, betas) - cap) < tolerance:
            break
        if total_compute_given_price(mid, alphas, betas) > cap:
            lo = mid
        else:
            hi = mid
    return mid


def simulate_cap_scenario(cap, mu, F, alphas, betas, safety_gamma=0.002):
    """Equilibrium for one cap, audit rate and fine"""
    if cap < 0 or not 0 <= mu <= 1 or F < 0:
        raise ValueError("cap and fine must be nonnegative; monitoring in [0,1]")
    if len(alphas) != len(betas) or not len(alphas):
        raise ValueError("alphas and betas must have matching nonempty lengths")

    expected_penalty = mu * F
    minimum_legal_cap = total_compute_given_price(expected_penalty, alphas, betas)
    compliant = minimum_legal_cap <= cap + 1e-7
    price = min(_market_clearing_price(cap, alphas, betas), expected_penalty)
    compute = [lab_compute_given_cost(a, b, price) for a, b in zip(alphas, betas)]
    total_compute = sum(compute)
    total_holdings = min(cap, total_compute)
    total_evasion = max(total_compute - total_holdings, 0.0)

    # At price = mu * F the split of permits between labs is not unique
    individual_unique = compliant and (price < expected_penalty - 1e-7 or total_evasion < 1e-7)
    lab_df = pd.DataFrame({
        "lab": [f"Lab {i + 1}" for i in range(len(alphas))],
        "alpha": alphas,
        "beta": betas,
        "actual_compute": compute,
        "permit_holdings": compute if individual_unique else [float('nan')] * len(compute),
        "evasion": [0.0] * len(compute) if individual_unique else [float('nan')] * len(compute),
    })
    training_value = sum(a * c - 0.5 * b * c**2
                         for a, b, c in zip(alphas, betas, compute))
    safety_cost = 0.5 * safety_gamma * total_compute**2
    aggregate = {
        "A_bar": cap, "mu": mu, "F": F, "muF": expected_penalty,
        "tau": price, "compliance_threshold_cap": minimum_legal_cap,
        "compliance_condition_met": compliant,
        "total_permit_holdings": total_holdings,
        "total_actual_compute": total_compute,
        "total_evasion": total_evasion,
        "expected_fines": expected_penalty * total_evasion,
        "training_value": training_value,
        "safety_cost": safety_cost,
        "social_welfare": training_value - safety_cost,
    }
    return lab_df, aggregate


def full_compliance_price(cap, alphas, betas):
    """Price if every unit of compute is covered; (260 - cap) / 2 at the baseline"""
    return _market_clearing_price(cap, alphas, betas)


def minimum_fine(cap, mu, alphas, betas):
    """Minimum fine for full compliance: full-compliance price / mu"""
    return float("inf") if mu <= 0 else full_compliance_price(cap, alphas, betas) / mu


def minimum_audit_rate(cap, F, alphas, betas):
    """Minimum audit rate for full compliance: full-compliance price / F (above 1: unattainable)"""
    return float("inf") if F <= 0 else full_compliance_price(cap, alphas, betas) / F


def compliance_thresholds(cap_values, mu, F, alphas, betas):
    """Minimum fine at audit rate mu and minimum audit rate at fine F, per cap"""
    return pd.DataFrame([{
        "A_bar": cap,
        "full_compliance_price": full_compliance_price(cap, alphas, betas),
        "audit_rate_held_fixed": mu,
        "minimum_fine": minimum_fine(cap, mu, alphas, betas),
        "fine_held_fixed": F,
        "minimum_audit_rate": minimum_audit_rate(cap, F, alphas, betas),
    } for cap in cap_values])


def run_cap_grid(cap_grid, mu, F, alphas, betas, safety_gamma=0.002):
    return pd.DataFrame([
        simulate_cap_scenario(cap, mu, F, alphas, betas, safety_gamma)[1]
        for cap in cap_grid
    ])


def run_policy_grid(cap_values, mu_values, F_values, alphas, betas,
                    safety_gamma=0.002):
    return pd.DataFrame([
        simulate_cap_scenario(cap, mu, F, alphas, betas, safety_gamma)[1]
        for cap in cap_values for mu in mu_values for F in F_values
    ])
