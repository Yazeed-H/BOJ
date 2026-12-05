"""Tests for the four-variable VAR policy simulation (policy_simulation.py + fitted_var.py)."""
from pathlib import Path
import numpy as np
from config import get_baseline
from fitted_var import FittedVAR
from policy_simulation import simulate, impact_vector
from model import solve, apply_shocks

ROOT = Path(__file__).parent
base = get_baseline()
eq0 = solve(base)
var = FittedVAR.fit(str(ROOT / "BOJ_Master_Dataset.csv"), str(ROOT / "data" / "esri_investment_quarterly.csv"))

# --- The fitted VAR
assert 1 <= var.lag <= 4 and var.spectral_radius < 1.0 and var.nobs > 40
x = np.array([0.4, -0.2, 0.7, 0.05])
assert np.allclose(var.propagate(2 * x, 12), 2 * var.propagate(x, 12))          # linear
assert np.isclose(var.impulse_response(5.0, 4)[0, 3], 0.05)                       # 5 bp = 0.05 pp on impact
assert np.allclose(var.impulse_response(5.0, 4)[0, :3], 0, atol=1e-12)            # rate ordered last

# --- No shock: nothing happens, in every scenario (beta at its BASELINE LEVEL is "no shock")
for policy in ("none", "monetary", "fiscal"):
    out = simulate(base, {"beta": base.beta}, var, horizon=12, policy=policy, fiscal_change=0.0)
    for key in ("no", "with"):
        assert np.allclose(out[key].drop(columns="horizon").to_numpy(), 0, atol=1e-9), (policy, key)

# --- Quarter-0 state equals the IS-LM page for the same shock (beta is a level)
shock = {"beta": 0.95, "a1": 2.0}
out = simulate(base, shock, var, horizon=12, policy="none")
eq = solve(apply_shocks(base, shock), reference_y=eq0.y)
assert np.allclose(out["initial_state"], impact_vector(eq, eq0))
assert abs(out["initial_state"][0]) > 0 and abs(out["initial_state"][3]) > 0

# --- Fiscal: +5% G raises output on impact; monetary rule respects its 25 bp budget
fis = simulate(base, {"a1": 1.0}, var, horizon=12, policy="fiscal", fiscal_change=5.0)
assert fis["with"].Y[0] > fis["no"].Y[0]
mon = simulate(base, {"money": 10.0}, var, horizon=12, policy="monetary", response_strength="Strong")
assert np.abs(mon["innovations_bp"]).sum() <= 25.0 + 1e-9
for policy in ("none", "monetary", "fiscal"):
    for s in ({"a1": 20.0}, {"a2": -20.0}, {"money": 20.0}, {"beta": 0.90}):
        o = simulate(base, s, var, horizon=20, policy=policy)
        assert np.isfinite(o["with"].drop(columns="horizon").to_numpy()).all(), (policy, s)

# --- Productivity assumption changes labor only
perm = simulate(base, {"a1": 5.0}, var, horizon=8, productivity_path="Permanent")
imp = simulate(base, {"a1": 5.0}, var, horizon=8, productivity_path="Impact quarter only")
assert np.allclose(perm["no"][["Y", "P", "K", "i"]], imp["no"][["Y", "P", "K", "i"]])
assert not np.allclose(perm["no"].L, imp["no"].L)

# --- Bad inputs are rejected
for kwargs in ({"horizon": 0}, {"horizon": 41}, {"policy": "magic"}, {"productivity_path": "x"}):
    try:
        simulate(base, {}, var, **{"horizon": 8, **kwargs})
        raise AssertionError(f"accepted {kwargs}")
    except ValueError:
        pass
print("All policy simulation tests passed")
