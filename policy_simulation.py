"""Hybrid structural / empirical *scenario illustration* for the BOJ dashboard.

This is NOT an estimated five-variable VAR. The uploaded repository contains
only three-series IRFs for one identified 5bp monetary-policy shock, not VAR
coefficient matrices or the original estimation dataset. We therefore use:
  - independently solved IS–LM equilibria at each hypothesized shock amplitude;
  - empirical monetary-policy IRFs for GDP growth/price and policy rate;
  - structural accounting/optimization identities for labor and investment;
  - structural comparative statics for fiscal policy (NOT empirical fiscal IRFs).

All paths are deviations from the 2026 Q1 Japan baseline in config.py. No fitted
causal persistence is claimed for exogenous or fiscal shock schedules.
"""
from dataclasses import replace
from pathlib import Path
import re
import numpy as np
import pandas as pd
from model import apply_shocks, solve, investment
from var_io import load_irf

DECAY = 0.80  # disclosed scenario assumption, NOT a VAR estimate
VARIABLES = ['Y', 'P', 'L', 'K', 'i']
LABELS = {'Y':'Output (Y)', 'P':'Price Level (P)', 'L':'Labor (L)',
          'K':'Investment (K)', 'i':'Nominal Interest Rate (i)'}
UNITS = {'Y':'% deviation', 'P':'% deviation', 'L':'% deviation',
         'K':'% deviation', 'i':'percentage points'}


def load_monetary_irfs(path):
    """Find the existing monetary rate shock and extract all three IRF series.

    Input: GDP level cumulative % response, inflation qoq pp, rate pp.
    Output: arrays per +1bp of structural monetary innovation.
    """
    df = load_irf(path)
    shocks = [str(s) for s in df.shock.unique() if 'rate' in str(s).lower() and 'bp' in str(s).lower()]
    if not shocks:
        raise ValueError('No identified monetary policy shock found in IRF CSV.')
    shock = shocks[0]
    match = re.search(r'([+-]?\d+(?:\.\d+)?)\s*bp', shock, flags=re.I)
    if not match or float(match.group(1)) == 0:
        raise ValueError('Reference rate shock magnitude must be specified in bp.')
    ref_bp = float(match.group(1))
    d = df[df.shock == shock]
    outputs = {}
    for key, term in [('Y','gdp'),('pi','inflation'),('i','rate')]:
        candidates = [v for v in d.variable.unique() if term in str(v).lower()]
        if not candidates:
            raise ValueError(f'Monetary IRF missing {key} ({term}).')
        sub = d[d.variable == candidates[0]].sort_values('horizon')
        n = int(sub.horizon.max())
        if list(sub.horizon.astype(int)) != list(range(n+1)):
            raise ValueError('IRF horizons must be consecutive from zero.')
        outputs[key] = sub.response.to_numpy(dtype=float)/ref_bp
    if len(set(len(v) for v in outputs.values())) != 1:
        raise ValueError('IRF variables have different horizons.')
    # Convert quarter-on-quarter inflation response to cumulative price-level deviation.
    outputs['P'] = np.cumsum(outputs['pi'])
    outputs['horizon'] = len(outputs['Y'])-1
    outputs['source'] = shock
    return outputs


def decayed_shocks(baseline, shocks, h, decay=DECAY):
    """Shocks remaining h quarters after impact.

    Percent / pp shocks scale by decay**h. Beta is a LEVEL, so its deviation from
    the baseline discount factor decays instead (beta -> baseline.beta, not -> 0).
    """
    out={}
    for k,v in shocks.items():
        if k=='beta':
            out[k]=baseline.beta+(float(v)-baseline.beta)*decay**h
        else:
            out[k]=float(v)*decay**h
    return out


def structural_path(baseline, shocks, horizon, decay=DECAY):
    """Solve the structural equilibrium for an explicitly assumed fading shock.

    At horizon 0: full external shock. At h: parameter perturbations decay**h.
    This creates comparative-static *snapshots*, not estimated transition laws.
    """
    eq0 = solve(baseline)
    rows=[]
    for h in range(horizon+1):
        p=apply_shocks(baseline,decayed_shocks(baseline,shocks,h,decay))
        eq=solve(p,reference_y=eq0.y)
        rows.append(dict(horizon=h,Y=eq.y,P=eq.p,L=eq.labor,K=eq.k,
                         i=eq.i, a1=p.a1, a2=p.a2, pi_e=p.pi_e,
                         money=p.money, g=p.g))
    return pd.DataFrame(rows),eq0


def _annual_inflation_gap(prices, h, base_price):
    """Annual CPI *deviation* from baseline inferred from modeled price levels.

    For h<4 use the unshocked baseline as the pre-shock price reference.
    Assumes baseline annual CPI inflation is target-consistent at 2%.
    """
    old = prices[h-4] if h >= 4 else base_price
    return 100.0*np.log(prices[h]/old)


def simulate(baseline, shocks, irfs, horizon=12, policy='none',
             inflation_target=2.0, response_strength='Standard', fiscal_change=5.0,
             decay=DECAY):
    """Return scenario comparison in LEVEL units and separately %/pp deviations.

    Policy innovation at t is a 5bp-normalized empirically identified monetary
    innovation. An assumed feedback compares annual inflation against a chosen
    target; coefficient is a SCENARIO setting, not estimated BOJ behavior.
    Fiscal G changes are re-solved using the structural model, not VAR.
    """
    if not 0 <= horizon <= irfs['horizon']:
        raise ValueError('Horizon exceeds available empirical monetary IRFs.')
    if policy not in ('none','monetary','fiscal'):
        raise ValueError('Unknown policy scenario.')
    structural, eq0=structural_path(baseline,shocks,horizon,decay)
    no=structural[['horizon']+VARIABLES].copy()
    yes=no.copy()
    innovations=np.zeros(horizon+1)
    if policy=='fiscal':
        for h in range(horizon+1):
            p=apply_shocks(baseline,decayed_shocks(baseline,shocks,h,decay))
            # Persistent discretionary change in G relative to SAME external-shock scenario.
            new=replace(p,g=p.g*(1+fiscal_change/100.0))
            eq=solve(new,reference_y=no.iloc[h].Y)
            for v,attr in [('Y','y'),('P','p'),('L','labor'),('K','k'),('i','i')]:
                yes.loc[h,v] = getattr(eq,attr)
    elif policy=='monetary':
        # Response strength: bp per 1 percentage-point annual inflation target gap.
        multipliers={'Gradual':10.,'Standard':25.,'Strong':40.}
        phi = multipliers[response_strength]
        prices=[]
        for h in range(horizon+1):
            # Contributions from past monetary policy innovations, in response units.
            impulse_y=impulse_p=impulse_i=0.
            for t in range(h):
                lag=h-t
                impulse_y += innovations[t]*irfs['Y'][lag]
                impulse_p += innovations[t]*irfs['P'][lag]
                impulse_i += innovations[t]*irfs['i'][lag]
            row=structural.iloc[h]
            pre_price=row.P*np.exp(impulse_p/100.0)
            # annual inflation TARGET = baseline 2% + deviation from modeled price path
            forecast_prices=prices+[pre_price]
            annual_gap=_annual_inflation_gap(forecast_prices,h,eq0.p) + 2.0 - inflation_target
            # Feedback assumed to act contemporaneously, capped for transparent numerics.
            # Cap total *absolute* discretionary policy innovations at 25bp.
            # A one-shot 5bp empirical IRF cannot validate aggressive repeated
            # feedback actions. This budget prevents explosive extrapolation.
            remaining=max(0.0,25.0-sum(abs(innovations[:h])))
            bp=float(np.clip(phi*annual_gap,-remaining,remaining))
            innovations[h]=bp
            impulse_y += bp*irfs['Y'][0]
            impulse_p += bp*irfs['P'][0]
            impulse_i += bp*irfs['i'][0]
            y=row.Y*np.exp(impulse_y/100.)
            price=row.P*np.exp(impulse_p/100.)
            i=row.i+impulse_i/100.0
            a1=row.a1
            # Derive L/K using structural identities, not estimated VAR equations.
            labor=y/a1
            p_now=apply_shocks(baseline,decayed_shocks(baseline,shocks,h,decay))
            try:
                k=investment(i,p_now)
            except ValueError:
                k=np.nan
            yes.loc[h,['Y','P','L','K','i']]=[y,price,labor,k,i]
            prices.append(price)
    base=dict(Y=eq0.y,P=eq0.p,L=eq0.labor,K=eq0.k,i=eq0.i)
    def as_deviations(frame):
        out=frame[['horizon']].copy()
        for key in VARIABLES:
            if key=='i': out[key]=(frame[key]-base[key])*100.0
            else: out[key]=100.0*(frame[key]/base[key]-1.0)
        return out
    return {
        'no':as_deviations(no), 'with':as_deviations(yes),
        'raw_no':no,'raw_with':yes,'innovations_bp':innovations,
        'structural_path':structural, 'baseline':eq0,
    }
