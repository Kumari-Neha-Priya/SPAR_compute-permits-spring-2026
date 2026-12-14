"""Intertemporal permit banking for one lab

The lab maximizes sum_t delta**(t-1) * u(e_t * x_t) + salvage * B_(T+1), with
u(y) = y**theta / theta. Scenarios differ only in their banking constraints:
no banking (d = 0), unlimited (d = 1), decay (d = bank_decay), and a withdrawal
cap x_t - p_t <= cap_share * p_t.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize

SCENARIOS = ["no_banking", "unlimited_banking", "banking_with_decay", "banking_cap"]


def scenario_rules(scenario, params):
    if scenario == "no_banking":
        return {"carry": 0.0, "cap_share": None}
    if scenario == "unlimited_banking":
        return {"carry": 1.0, "cap_share": None}
    if scenario == "banking_with_decay":
        return {"carry": params["bank_decay"], "cap_share": None}
    if scenario == "banking_cap":
        return {"carry": 1.0, "cap_share": params["banking_cap_share"]}
    raise ValueError(f"Unknown scenario: {scenario}")


def _path(x, permits, carry):
    """Bank at the start of each period and at the end of the horizon"""
    T = len(permits)
    bank = np.zeros(T + 1)
    for t in range(T):
        bank[t + 1] = carry * (bank[t] + permits[t] - x[t])
    return bank


def _results_frame(x, permits, eff, carry, scenario):
    bank = _path(x, permits, carry)
    rows = []
    for t in range(len(permits)):
        rows.append({
            "period": t + 1,
            "scenario": scenario,
            "current_permits": permits[t],
            "banked_start": bank[t],
            "permits_used": x[t],
            "expired": (1 - carry) * (bank[t] + permits[t] - x[t]),
            "banked_end": bank[t + 1],
            "efficiency": eff[t],
            "effective_compute": x[t] * eff[t],
        })
    return pd.DataFrame(rows)


def simulate_optimal(params, scenario):
    permits = np.asarray(params["base_permits"], dtype=float)
    eff = np.asarray(params["efficiency_growth"], dtype=float)
    T = len(permits)
    theta = params.get("theta", 0.5)
    delta = params.get("discount", 1.0)
    salvage = params.get("salvage_value", 0.0)
    r = scenario_rules(scenario, params)
    carry, cap = r["carry"], r["cap_share"]

    disc = delta ** np.arange(T)
    scale = permits.mean()
    pz = permits / scale

    # G z <= h: use cannot exceed available permits; withdrawal cap if set
    G, h = [], []
    for t in range(T):
        row = np.array([carry ** (t - k) if k < t else (1.0 if k == t else 0.0) for k in range(T)])
        G.append(row)
        h.append(row @ pz)
        if cap is not None:
            e = np.zeros(T); e[t] = 1.0
            G.append(e); h.append((1 + cap) * pz[t])
    G, h = np.array(G), np.array(h)

    z0 = pz * 0.999                             # feasible start: no banking
    def value(z):
        v = np.sum(disc * (eff * scale * np.maximum(z, 1e-12)) ** theta) / theta
        if salvage:
            v += salvage * _path(z * scale, permits, carry)[-1]
        return v
    norm = value(z0)

    def neg_obj(z):
        return -value(z) / norm

    def neg_grad(z):
        g = disc * eff ** theta * (scale * np.maximum(z, 1e-12)) ** (theta - 1) * scale
        if salvage and carry > 0:
            g = g - salvage * scale * np.array([carry ** (T - t) for t in range(T)])
        return -g / norm

    cons = [{"type": "ineq", "fun": lambda z: h - G @ z, "jac": lambda z: -G}]
    res = minimize(neg_obj, z0, jac=neg_grad, bounds=[(1e-9, None)] * T,
                   constraints=cons, method="SLSQP",
                   options={"ftol": 1e-14, "maxiter": 2000})
    if not res.success or np.any(G @ res.x - h > 1e-7):
        raise RuntimeError(f"{scenario}: optimiser failed: {res.message}")
    x = res.x * scale
    return _results_frame(x, permits, eff, carry, scenario)


def concentration_ratio(values):
    total = float(np.sum(values))
    return 0.0 if total == 0 else float(np.max(values)) / total


def summarise(df, periods=None):
    d = df if periods is None else df[df["period"].isin(periods)]
    y = d["effective_compute"].to_numpy()
    return {
        "scenario": df["scenario"].iloc[0],
        "peak_period_compute": float(y.max()),
        "concentration_ratio": concentration_ratio(y),
        "peak_excl_final": float(y[:-1].max()),
        "final_period_share": float(y[-1] / y.sum()),
        "total_effective_compute": float(y.sum()),
        "permits_expired": float(d["expired"].sum()),
        "unused_at_end": float(df["expired"].sum() + df["banked_end"].iloc[-1]),
    }


def run_all(params, periods=None):
    out = []
    for s in SCENARIOS:
        df = simulate_optimal(params, s)
        out.append(summarise(df, periods))
    return pd.DataFrame(out)


def extend_params(params, T, growth=1.25):
    """Extend to T periods, growing efficiency by `growth` per period"""
    p = dict(params)
    eff = list(params["efficiency_growth"])
    while len(eff) < T:
        eff.append(eff[-1] * growth)
    p["efficiency_growth"] = eff[:T]
    p["base_permits"] = [params["base_permits"][0]] * T
    p["n_periods"] = T
    return p
