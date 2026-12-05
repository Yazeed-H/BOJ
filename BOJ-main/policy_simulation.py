"""BOJ hybrid scenario transmission: estimated four-variable VAR + structural labor.

Initial IS–LM equilibrium difference is mapped to one quarter's transformed
VAR deviations (a modeling assumption). VAR lag matrices determine persistence.
Policy rate responses use a Cholesky-identified rate innovation; fiscal changes
are mapped through the IS–LM impact difference, NOT identified fiscal IRFs.
"""
from dataclasses import replace
import numpy as np
import pandas as pd
from model import solve,apply_shocks

VARIABLES=['Y','P','L','K','i']
LABELS={'Y':'Output (Y)','P':'Price Level (P)','L':'Labor (L)',
        'K':'Investment (K)','i':'Nominal Interest Rate (i)'}
UNITS={'Y':'% deviation','P':'% deviation','L':'% deviation',
       'K':'% deviation','i':'percentage points'}


def impact_vector(eq,base):
    return np.array([100*np.log(eq.y/base.y),
                     100*np.log(eq.p/base.p),
                     100*np.log(eq.k/base.k),
                     100*(eq.i-base.i)])


def levels_from_var(path, eq0, a1_path):
    """VAR uses quarterly log-growth percentage deviations for Y,P,K."""
    y=eq0.y*np.exp(np.cumsum(path[:,0])/100)
    p=eq0.p*np.exp(np.cumsum(path[:,1])/100)
    k=eq0.k*np.exp(np.cumsum(path[:,2])/100)
    rate=eq0.i+path[:,3]/100
    labor=y/np.asarray(a1_path,float)
    return pd.DataFrame({'horizon':np.arange(len(path)), 'Y':y,'P':p,
                         'L':labor,'K':k,'i':rate})


def simulate(baseline, shocks, fitted_var, horizon=20, policy='none',
             inflation_target=2., response_strength='Standard', fiscal_change=5.,
             productivity_path='Permanent'):
    """Two scenario paths for one external shock, with and without added policy.

    Exogenous productivity A1 is assumed permanent or impact-only and this
    assumption controls reconstructed labor, not VAR persistence.
    A fiscal intervention changes G immediately and remains in place, but
    its initial equilibrium difference is treated as the initial VAR state;
    no identified fiscal shock is inferred.
    """
    if fitted_var is None:raise ValueError('A fitted four-variable VAR is required')
    if horizon<1 or horizon>40:raise ValueError('Horizon must be 1–40 quarters')
    if policy not in ('none','monetary','fiscal'):raise ValueError('Unknown policy')
    if productivity_path not in ('Permanent','Impact quarter only'):
        raise ValueError('Unsupported productivity schedule')
    eq0=solve(baseline)
    shocked=apply_shocks(baseline,shocks)
    eq=solve(shocked,reference_y=eq0.y)
    h=np.arange(horizon+1)
    a1_path=np.full(len(h),baseline.a1)
    if productivity_path=='Permanent':
        a1_path[:]=shocked.a1
    else:
        a1_path[0]=shocked.a1
    baseline_var=fitted_var.propagate(impact_vector(eq,eq0),horizon)
    with_var=baseline_var.copy()
    innovations=np.zeros(horizon+1)
    if policy=='fiscal':
        intervention=replace(shocked,g=shocked.g*(1+fiscal_change/100))
        eq_policy=solve(intervention,reference_y=eq.y)
        with_var=fitted_var.propagate(impact_vector(eq_policy,eq0),horizon)
    if policy=='monetary':
        # Incremental rate innovations identified from current estimated
        # four-variable VAR, with response magnitudes calibrated in bp.
        strength={'Gradual':10.,'Standard':25.,'Strong':40.}[response_strength]
        if not 0<=inflation_target<=4:raise ValueError('Inflation target must be 0–4 percent')
        kernel=fitted_var.impulse_response(1.0,horizon) # +1bp impulse in all four series
        max_total_bp=25.
        for t in h:
            # Annual (four-quarter cumulative) inflation deviation at t,
            # using candidate current output before that quarter's action.
            pre=with_var[t,1]
            infl_history=np.concatenate([np.zeros(3),with_var[:t,1],[pre]])
            four_quarter_dev=float(infl_history[-4:].sum())
            # Baseline annual inflation is assumed equal to 2%; actual
            # rate target is NOT estimated BOJ feedback behavior.
            gap=(2.+four_quarter_dev)-inflation_target
            remaining=max(0.,max_total_bp-sum(abs(innovations[:t])))
            bp=float(np.clip(strength*gap,-remaining,remaining))
            innovations[t]=bp
            for future in range(t,horizon+1):
                with_var[future]+=bp*kernel[future-t]
    raw_no=levels_from_var(baseline_var,eq0,a1_path)
    raw_with=levels_from_var(with_var,eq0,a1_path)
    base={'Y':eq0.y,'P':eq0.p,'L':eq0.labor,'K':eq0.k,'i':eq0.i}
    def dev(df):
        out=df[['horizon']].copy()
        for k in VARIABLES:
            out[k]=((df[k]-base[k])*100 if k=='i' else
                    100*(df[k]/base[k]-1))
        return out
    return {'no':dev(raw_no),'with':dev(raw_with),'raw_no':raw_no,
            'raw_with':raw_with,'innovations_bp':innovations,'baseline':eq0,
            'estimated_var':fitted_var,'initial_state':impact_vector(eq,eq0)}
