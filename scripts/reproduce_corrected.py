"""Reproduce the enforcement and banking tables (E, B) and figures

    python scripts/reproduce_corrected.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import matplotlib
matplotlib.use("Agg")
import pandas as pd
import banking as bk
import enforcement as en
import figures as charts
from parameters import DEFAULT_PARAMS, ENFORCEMENT_PARAMS

TAB, FIG = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures"
TAB.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

charts.set_figure_style()


def save(df, name):
    df.to_csv(TAB / f"{name}.csv", index=False)
    print(f"{name}: {len(df)} rows")


# Enforcement
E = ENFORCEMENT_PARAMS
al, be, g = E["alphas"], E["betas"], E["safety_gamma"]
cap = en.run_cap_grid(E["cap_grid"], E["mu"], E["F"], al, be, g)
save(cap[["A_bar", "tau", "muF", "compliance_condition_met",
          "total_permit_holdings", "total_actual_compute", "total_evasion",
          "social_welfare"]], "E1_cap_grid_corrected")

fine = en.run_policy_grid([200,180,140], [0.4], [40,60,80,100,120,160], al, be, g)
mon = en.run_policy_grid([200,180,140], [0.1,0.2,0.4,0.6,0.8,1.0], [80], al, be, g)
columns = ["A_bar", "mu", "F", "tau", "muF", "compliance_condition_met",
           "total_actual_compute", "total_evasion"]
save(fine[columns], "E2_fine_grid_corrected")
save(mon[columns], "E3_monitoring_grid_corrected")

# E2-E3 are tested grids; E5 gives the exact minimums
save(en.compliance_thresholds([200, 180, 140], E["mu"], E["F"], al, be), "E5_exact_compliance_thresholds")

charts.save_figures(charts.enforcement_figures(cap, E), close=True)

# Banking
P = dict(DEFAULT_PARAMS)
b1 = bk.run_all(P)
save(b1[["scenario", "peak_period_compute", "concentration_ratio"]], "B1_baseline_optimal")
opt = {s: bk.simulate_optimal(P,s) for s in bk.SCENARIOS}
save(pd.concat(opt.values(), ignore_index=True)[
    ["scenario","period","permits_used","banked_end","efficiency","effective_compute"]],
    "B1b_optimal_paths")

dec = []
for d in [0.95,0.90,0.85,0.70]:
    z = bk.summarise(bk.simulate_optimal(dict(P,bank_decay=d),"banking_with_decay"))
    dec.append({"decay_rate":d,"peak_period_compute":z["peak_period_compute"],
                "concentration_ratio":z["concentration_ratio"]})
save(pd.DataFrame(dec),"B2_decay_grid_optimal")

caps = []
for share in [0.50,0.40,0.30,0.20,0.15,0.10]:
    z = bk.summarise(bk.simulate_optimal(dict(P,banking_cap_share=share),"banking_cap"))
    caps.append({"banking_cap_share":share,"peak_period_compute":z["peak_period_compute"],
                 "concentration_ratio":z["concentration_ratio"]})
save(pd.DataFrame(caps),"B3_cap_grid_optimal")

# Salvage value of permits left after the last period
terminal=[]
for salvage in [0.0,0.10,0.12,0.15]:
    q=dict(P,salvage_value=salvage)
    for scenario in bk.SCENARIOS:
        path=bk.simulate_optimal(q,scenario)
        sm=bk.summarise(path)
        bank = float(path.banked_end.iloc[-1])
        terminal.append({"salvage_value":salvage,"scenario":scenario,
            "final_period_compute":float(path.effective_compute.iloc[-1]),
            "final_bank":0.0 if abs(bank) < 1e-8 else bank,
            "peak_period_compute":sm["peak_period_compute"],
            "concentration_ratio":sm["concentration_ratio"]})
save(pd.DataFrame(terminal), "B4_terminal_salvage_sensitivity")

horizons=[]
for T in [4,6,8]:
    q=bk.extend_params(P,T)
    within=bk.run_all(q,periods=[1,2,3,4]); full=bk.run_all(q)
    for scenario in bk.SCENARIOS:
        w=within.loc[within.scenario==scenario].iloc[0]
        f=full.loc[full.scenario==scenario].iloc[0]
        horizons.append({"T":T,"scenario":scenario,
          "peak_periods_1to4":w.peak_period_compute,"conc_periods_1to4":w.concentration_ratio,
          "peak_full":f.peak_period_compute,"conc_full":f.concentration_ratio})
save(pd.DataFrame(horizons), "B4b_horizon_test_optimal")

robust=[]
for theta in [0.3,0.5,0.7]:
    for delta in [1.0,0.95]:
        for _,q in bk.run_all(dict(P,theta=theta,discount=delta)).iterrows():
            robust.append({"theta":theta,"discount":delta,"scenario":q.scenario,
              "peak_period_compute":q.peak_period_compute,"concentration_ratio":q.concentration_ratio})
save(pd.DataFrame(robust),"B5_theta_discount_robustness")

charts.save_figures(charts.banking_figures(opt, dec, caps, P), close=True)

print("Done.")
