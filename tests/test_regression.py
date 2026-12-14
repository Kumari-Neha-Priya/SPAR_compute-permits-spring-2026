"""Regression tests for the enforcement and banking models"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import enforcement
import banking
from parameters import DEFAULT_PARAMS, ENFORCEMENT_PARAMS


def test_enforcement_baseline_prices_compute_and_evasion():
    e=ENFORCEMENT_PARAMS
    df=enforcement.run_cap_grid(e['cap_grid'],e['mu'],e['F'],e['alphas'],e['betas'])
    assert list(df.A_bar)==[220,200,196,180,160,140,120,100]
    assert np.allclose(df.tau, [20,30,32,32,32,32,32,32])
    assert np.allclose(df.total_actual_compute,[220,200,196,196,196,196,196,196])
    assert np.allclose(df.total_evasion,[0,0,0,16,36,56,76,96])
    # Market price = min((260 - cap) / 2, muF)
    assert np.allclose(df.tau, np.minimum((260-df.A_bar)/2, df.muF), atol=1e-6)
    assert np.allclose(df.total_actual_compute-df.total_permit_holdings,df.total_evasion)
    assert (df.tau<=df.muF+1e-8).all()


@pytest.mark.parametrize('cap,pen,expected_compute,expected_price', [
    (220,32,220,20),(200,32,200,30),(180,32,196,32),
    (140,32,196,32),(180,40,180,40),(200,16,228,16)])
def test_static_scenarios(cap,pen,expected_compute,expected_price):
    _,a=enforcement.simulate_cap_scenario(cap,0.4,pen/.4,[140,120],[1,1])
    assert a['total_actual_compute']==pytest.approx(expected_compute,abs=.001)
    assert a['tau']==pytest.approx(expected_price,abs=.001)
    assert a['total_evasion']==pytest.approx(max(expected_compute-cap,0),abs=.001)


def test_no_fabricated_lab_surrender_at_price_ceiling():
    labs,agg=enforcement.simulate_cap_scenario(180,.4,80,[140,120],[1,1])
    assert agg['total_evasion']==pytest.approx(16)
    assert labs['permit_holdings'].isna().all()
    assert labs['evasion'].isna().all()
    labs,agg=enforcement.simulate_cap_scenario(200,.4,80,[140,120],[1,1])
    assert (labs['evasion']==0).all()
    assert labs['permit_holdings'].sum()==pytest.approx(200)


@pytest.mark.parametrize('cap,price,min_fine,min_audit',[(200,30,75,.375),(180,40,100,.5),(140,60,150,.75)])
def test_exact_compliance_thresholds(cap,price,min_fine,min_audit):
    al,be=[140,120],[1,1]
    assert enforcement.full_compliance_price(cap,al,be)==pytest.approx((260-cap)/2,abs=1e-8)
    assert enforcement.minimum_fine(cap,.4,al,be)==pytest.approx(min_fine,abs=1e-6)
    assert enforcement.minimum_audit_rate(cap,80,al,be)==pytest.approx(min_audit,abs=1e-8)
    for mu,F in [(.4,min_fine),(min_audit,80)]:
        _,at=enforcement.simulate_cap_scenario(cap,mu,F,al,be)
        assert at['total_evasion']==pytest.approx(0,abs=1e-6)
    _,below=enforcement.simulate_cap_scenario(cap,.4,min_fine-0.5,al,be)
    assert below['total_evasion']>0.3
    _,below=enforcement.simulate_cap_scenario(cap,min_audit-0.01,80,al,be)
    assert below['total_evasion']>0.3


def test_cap_196_is_lowest_full_compliance_cap():
    al,be=[140,120],[1,1]
    _,r=enforcement.simulate_cap_scenario(196,.4,80,al,be)
    assert r['tau']==pytest.approx(32,abs=1e-6) and r['total_evasion']==pytest.approx(0,abs=1e-6)
    _,r=enforcement.simulate_cap_scenario(195,.4,80,al,be)
    assert r['total_evasion']==pytest.approx(1,abs=1e-6)


def test_policy_grids_and_price_ceiling():
    e=ENFORCEMENT_PARAMS
    f=enforcement.run_policy_grid([200,180,140],[.4],[40,60,80,100,120,160],e['alphas'],e['betas'])
    m=enforcement.run_policy_grid([200,180,140],[.1,.2,.4,.6,.8,1.0],[80],e['alphas'],e['betas'])
    assert len(f)==len(m)==18
    for df in [f,m]:
        assert (df.tau <= df.muF+1e-7).all()
        assert np.allclose(df.total_actual_compute-df.total_permit_holdings,df.total_evasion,atol=1e-7)
        assert (df.total_evasion >= -1e-8).all()


@pytest.mark.parametrize('scenario,peak,concentration',[
    ('no_banking',190,.339),('unlimited_banking',257.857,.435),
    ('banking_with_decay',190,.339),('banking_cap',247,.419)])
def test_banking_current_baseline(scenario,peak,concentration):
    d=banking.simulate_optimal(DEFAULT_PARAMS,scenario)
    s=banking.summarise(d)
    assert s['peak_period_compute']==pytest.approx(peak,abs=.02)
    assert s['concentration_ratio']==pytest.approx(concentration,abs=.001)
    assert np.all(d['permits_used']>=-1e-6)
    assert np.all(d['banked_end']>=-1e-6)
    assert np.allclose(d.banked_start+d.current_permits,
                       d.permits_used+d.banked_end+d.expired,atol=1e-5)


def test_banking_decay_and_withdrawal_constraints():
    decay=banking.simulate_optimal(DEFAULT_PARAMS,'banking_with_decay')
    assert np.allclose(decay.banked_end,0,atol=.001)
    cap=banking.simulate_optimal(DEFAULT_PARAMS,'banking_cap')
    assert (cap.permits_used <= 1.3*cap.current_permits+1e-5).all()
    assert cap.banked_end.iloc[2]==pytest.approx(30,abs=.002)


def test_terminal_salvage_optimizing_rule():
    base=banking.simulate_optimal(dict(DEFAULT_PARAMS,salvage_value=0),'unlimited_banking')
    sensitivity=banking.simulate_optimal(dict(DEFAULT_PARAMS,salvage_value=.15),'unlimited_banking')
    assert base.banked_end.iloc[-1]==pytest.approx(0,abs=.001)
    assert sensitivity.banked_end.iloc[-1] > 100
    assert sensitivity.effective_compute.iloc[-1] < base.effective_compute.iloc[-1]


def test_horizon_and_curvature_sensitivity():
    q=banking.extend_params(DEFAULT_PARAMS,8)
    assert len(banking.simulate_optimal(q,'unlimited_banking'))==8
    low=banking.summarise(banking.simulate_optimal(dict(DEFAULT_PARAMS,theta=.3),'unlimited_banking'))
    high=banking.summarise(banking.simulate_optimal(dict(DEFAULT_PARAMS,theta=.7),'unlimited_banking'))
    assert low['concentration_ratio'] < high['concentration_ratio']


def test_saved_outputs_are_current():
    o=ROOT/'outputs/tables'
    assert np.allclose(pd.read_csv(o/'E1_cap_grid_corrected.csv').tau,[20,30,32,32,32,32,32,32])
    e5=pd.read_csv(o/'E5_exact_compliance_thresholds.csv')
    assert np.allclose(e5.minimum_fine,[75,100,150]) and np.allclose(e5.minimum_audit_rate,[.375,.5,.75])
    assert len(pd.read_csv(o/'B1_baseline_optimal.csv'))==4
    assert len(pd.read_csv(o/'B4_terminal_salvage_sensitivity.csv'))==16


def test_notebooks_and_script_share_figure_code():
    import json
    script = (ROOT / 'scripts/reproduce_corrected.py').read_text()
    enforcement_nb = json.loads((ROOT / 'notebooks/04_enforcement_corrected.ipynb').read_text())
    banking_nb = json.loads((ROOT / 'notebooks/05_banking_common_rule.ipynb').read_text())
    ecode = '\n'.join(''.join(c.get('source', [])) for c in enforcement_nb['cells'])
    bcode = '\n'.join(''.join(c.get('source', [])) for c in banking_nb['cells'])
    for source in (script, ecode):
        assert 'charts.enforcement_figures(' in source
        assert 'charts.save_figures(' in source
    for source in (script, bcode):
        assert 'charts.banking_figures(' in source
        assert 'charts.save_figures(' in source
    for source in (script, ecode, bcode):
        assert 'charts.set_figure_style()' in source
        assert 'plt.subplots(' not in source
