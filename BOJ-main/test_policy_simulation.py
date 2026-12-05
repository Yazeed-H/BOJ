"""Tests for the policy simulation, including beta (a level) decaying to baseline."""
from pathlib import Path
import numpy as np
from config import get_baseline
from policy_simulation import simulate, load_monetary_irfs, decayed_shocks, DECAY

base = get_baseline()
irfs = load_monetary_irfs(Path(__file__).with_name('data') / 'irf_results.csv')

# Beta decays toward its baseline LEVEL; percent shocks decay toward zero.
s = decayed_shocks(base, {'beta': 0.95, 'g': 5.0}, 0)
assert np.isclose(s['beta'], 0.95) and np.isclose(s['g'], 5.0)
s = decayed_shocks(base, {'beta': 0.95, 'g': 5.0}, 40)
assert np.isclose(s['beta'], base.beta, atol=1e-6) and abs(s['g']) < 1e-3
s = decayed_shocks(base, {'beta': 0.95}, 1)
assert np.isclose(s['beta'], base.beta + (0.95 - base.beta) * DECAY)

# No shock -> no deviation. A beta shock fades back toward zero deviation.
out = simulate(base, {'beta': base.beta}, irfs, policy='none')
assert np.allclose(out['no'].drop(columns='horizon').to_numpy(), 0, atol=1e-8)
out = simulate(base, {'beta': 0.95}, irfs, policy='none')
dev = out['no']
vals = dev.drop(columns='horizon').abs()
assert vals.iloc[0].max() > 0
assert vals.iloc[-1].max() < vals.iloc[0].max()
for policy in ('monetary', 'fiscal'):
    res = simulate(base, {'beta': 0.95, 'a1': 2.0}, irfs, policy=policy)
    assert np.isfinite(res['with'].drop(columns='horizon').to_numpy()).all()
print('All policy simulation tests passed')
