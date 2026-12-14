"""Parameters for the banking and one-period enforcement models"""

DEFAULT_PARAMS = {
    "n_periods": 4,
    "base_permits": [100, 100, 100, 100],
    "efficiency_growth": [1.0, 1.2, 1.5, 1.9],
    "bank_decay": 0.85,          # share of banked permits that remain valid each period
    "banking_cap_share": 0.30,   # max bank withdrawal per period, as a share of new permits
    "theta": 0.5,                # curvature of u(y) = y**theta / theta
    "discount": 1.0,             # per-period discount factor
    "salvage_value": 0.0,        # value of a permit left after the last period
}

ENFORCEMENT_PARAMS = {
    "alphas": [140, 120],        # marginal value intercepts
    "betas": [1.0, 1.0],         # slope of marginal value
    "cap_grid": [220, 200, 196, 180, 160, 140, 120, 100],
    "mu": 0.4,                   # audit probability
    "F": 80,                     # fine per unit of uncovered compute
    "safety_gamma": 0.002,       # safety-cost curvature
}
