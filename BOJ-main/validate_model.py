"""Independent validation of the BOJ simulator.   Run:  python validate_model.py

It does NOT reuse the app's own formulas to check themselves. Each section
re-derives or re-solves things a different way, then prints PASS / WARN / FAIL.

  1  Baseline      : equations hold, and the calibration traces back to the data
  2  Independent solve : re-solve the 6 raw equations with a different algorithm
  3  Comparative statics : every shock moves Y, i, P, K in the direction theory says
  4  Theory limits : money neutrality, fully sticky and fully flexible prices
  5  Slider sweeps : feasibility and no jumping between equilibria
  6  Plausibility  : sizes and signs of results at the slider extremes
  7  Policy page   : consistency of the dynamic simulation (fitted four-variable VAR)
  8  Fitted VAR    : stability, persistence and size of the monetary-policy response
"""
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import fsolve

from config import get_baseline
from model import (Parameters, solve, apply_shocks, baseline_checks, residual,
                   is_interest, price_level, lm_interest)
from fitted_var import FittedVAR
from policy_simulation import simulate, impact_vector

ROOT = Path(__file__).resolve().parent
results = []


def check(status, name, detail=""):
    results.append((status, name, detail))
    mark = {"PASS": "  ok  ", "WARN": " WARN ", "FAIL": " FAIL "}[status]
    print(f"[{mark}] {name}" + (f"\n         {detail}" if detail else ""))


def section(title):
    print(f"\n=== {title} ===")


base = get_baseline()
eq0 = solve(base)
rng = np.random.default_rng(7)

# ------------------------------------------------------------------ 1. baseline
section("1. Baseline")
res = baseline_checks(base, eq0)
check("PASS" if max(abs(v) for v in res.values()) < 1e-9 else "FAIL",
      "Baseline satisfies investment, Euler, goods-market and money-market equations",
      f"largest residual {max(abs(v) for v in res.values()):.1e}")
check("PASS" if abs(eq0.y + 0 - (eq0.c1 + eq0.k + base.g)) < 1e-9 else "FAIL",
      "Goods market adds up: Y = c1 + K + G",
      f"{eq0.y:.4f} = {eq0.c1:.4f} + {eq0.k:.4f} + {base.g:.4f}")
euler_gap = eq0.c2 / eq0.c1 - base.beta * (1 + eq0.r)
check("PASS" if abs(euler_gap) < 1e-9 else "FAIL",
      "Euler equation: c2/c1 = beta(1+r)", f"gap {euler_gap:.1e}")
shares = {"consumption": eq0.c1 / eq0.y, "investment": eq0.k / eq0.y, "government": base.g / eq0.y}
print("         baseline GDP shares: " + ", ".join(f"{k} {v:.1%}" for k, v in shares.items()))
check("WARN", "Investment is NOT taken from data",
      "K/Y is set by the model (a function of beta and G/Y) rather than observed investment; "
      "consumption is the remainder. Only G/Y, hours, the policy rate and expected inflation are data-based.")
ann_i = (1 + eq0.i) ** 4 - 1
data = pd.read_csv(ROOT / "BOJ_Master_Dataset.csv", encoding="utf-8-sig")
row = data[data.Date.str.startswith("2026/1/")].iloc[0]
check("PASS" if abs(ann_i * 100 - row.BOJ_Policy_Rate_Proxy) < 1e-6 else "FAIL",
      "Baseline interest rate matches the 2026 Q1 policy-rate proxy in the dataset",
      f"model {ann_i*100:.3f}% annual vs data {row.BOJ_Policy_Rate_Proxy}% (the app shows the QUARTERLY rate {eq0.i*100:.2f}%)")
check("WARN", "Interest rates are shown as quarterly rates without saying so",
      "KPI cards and chart axes label them '%', which a reader will take as annual. See notes.")

# ------------------------------------------------------------------ 2. independent solve
section("2. Independent re-solve of the raw equations (200 random scenarios)")


def raw_system(x, p):
    """Six primitive equations in unknowns y, i, k, c1, c2, P. No shortcuts from model.py."""
    y, i, k, c1, c2, P = x
    r = i - p.pi_e
    mc = p.chi * c1 / (p.a1 - y)
    return [
        p.a2 / (4 * np.sqrt(abs(k))) - (1 + r),                              # investment FOC
        c2 - p.a2 * np.sqrt(abs(k)) / 2,                                      # period-2 consumption
        c2 - p.beta * (1 + r) * c1,                                           # Euler
        y - c1 - k - p.g,                                                     # goods market
        p.money / P - p.lam * y / (1 + i),                                    # money market
        P * (1 - (1 - p.mu) * p.eta / (p.eta - 1) * mc) - p.mu * p.p_sticky,  # price setting
    ]


def random_shock():
    return {"a1": rng.uniform(-20, 20), "a2": rng.uniform(-20, 20), "money": rng.uniform(-20, 20),
            "g": rng.uniform(-20, 20), "pi_e": rng.uniform(-3, 3), "beta": rng.uniform(0.90, 1.0)}


n_ok = n_fail_solver = n_mismatch = n_other_root = 0
for _ in range(200):
    p = apply_shocks(base, random_shock())
    try:
        eq = solve(p, reference_y=eq0.y)
    except ValueError:
        n_fail_solver += 1
        continue
    app = np.array([eq.y, eq.i, eq.k, eq.c1, eq.c2, eq.p])
    if np.max(np.abs(raw_system(app, p))) > 1e-8:
        n_mismatch += 1
        continue
    n_ok += 1
    # Different algorithm and random starts: does it ever find a second feasible root?
    for _s in range(12):
        x0 = app * rng.uniform(0.6, 1.4, 6)
        sol, info, ier, _ = fsolve(raw_system, x0, args=(p,), full_output=True, xtol=1e-12)
        if ier == 1 and np.max(np.abs(raw_system(sol, p))) < 1e-9:
            y, i, k, c1, c2, P = sol
            feasible = 0 < y / p.a1 < 1 and c1 > 0 and k > 0 and P > 0 and y > p.g and 1 + i - p.pi_e > 0
            if feasible and np.max(np.abs(sol - app) / np.maximum(1e-9, np.abs(app))) > 1e-5:
                n_other_root += 1
                break
check("PASS" if n_mismatch == 0 else "FAIL",
      "App solutions satisfy all six raw equations", f"{n_ok} solved scenarios checked, {n_mismatch} mismatches")
check("PASS" if n_other_root == 0 else "WARN",
      "No second feasible equilibrium found from random restarts",
      f"{n_other_root} scenarios had another feasible root" if n_other_root else "equilibrium looks unique")
check("PASS" if n_fail_solver < 20 else "WARN",
      "Random combinations of all six sliders are mostly feasible",
      f"{n_fail_solver}/200 random full-range combinations had no feasible equilibrium (the app shows an error message)")

# ------------------------------------------------------------------ 3. comparative statics
section("3. Comparative statics (+1 unit shock, vs theory)")
EXPECT = {  # shock: expected sign of change in (Y, i, P, K)
    "a1":    (+1, -1, -1, +1),   # more productive today: output up, prices and rates down
    "a2":    (+1, +1, +1, +1),   # better future: invest more, IS shifts out
    "money": (+1, -1, +1, +1),   # LM shifts out
    "g":     (+1, +1, -1, -1),   # IS shifts out, crowds out K; P FALLS (see the wealth-effect check below)
    "pi_e":  (+1, +1, +1, +1),   # real rate falls, investment rises
}
names = ("Y", "i", "P", "K")
for key, signs in EXPECT.items():
    size = 0.25 if key == "pi_e" else 1.0
    s = solve(apply_shocks(base, {key: size}), reference_y=eq0.y)
    d = (s.y - eq0.y, s.i - eq0.i, s.p - eq0.p, s.k - eq0.k)
    got = tuple(int(np.sign(v)) if abs(v) > 1e-12 else 0 for v in d)
    bad = [n for n, e, g_ in zip(names, signs, got) if e != g_]
    check("PASS" if not bad else "FAIL", f"Shock {key:6s} -> signs of change in Y, i, P, K",
          f"got {got}, theory {signs}" + (f"   MISMATCH: {bad}" if bad else ""))
# Government spending: why does P fall? Because crowding out lowers consumption c1, which lowers the
# marginal cost  mc = chi*c1/(a1-Y)  of producing. Check the mechanism, then flag it as counter-intuitive.
pg = apply_shocks(base, {"g": 5.0})
eg = solve(pg, reference_y=eq0.y)
mc0, mc1 = base.chi * eq0.c1 / (base.a1 - eq0.y), pg.chi * eg.c1 / (pg.a1 - eg.y)
mult = (eg.y - eq0.y) / (pg.g - base.g)
check("PASS" if eg.c1 < eq0.c1 and mc1 < mc0 and eg.p < eq0.p else "FAIL",
      "Mechanism behind 'G up -> P down': consumption is crowded out, so marginal cost and the price level fall",
      f"+5% G: dc1={eg.c1-eq0.c1:+.4f}, marginal cost {100*(mc1/mc0-1):+.2f}%, P {100*(eg.p/eq0.p-1):+.3f}%")
check("WARN", "Fiscal expansion LOWERS the price level and has a multiplier below 1",
      f"output multiplier dY/dG = {mult:.2f}. It follows from the equations (consumption is pinned down by the Euler "
      f"equation, so spending crowds it out) but users may expect higher prices from stimulus.")

# Patience (beta). Lower beta = less patient = spends more today. Higher beta = saves more.
for b_, word in ((0.99, "less patient (beta 0.99)"), (0.95, "much less patient (beta 0.95)")):
    s2 = solve(apply_shocks(base, {"beta": b_}), reference_y=eq0.y)
    up = s2.y > eq0.y and s2.i > eq0.i and s2.c1 > eq0.c1 and s2.p > eq0.p
    check("PASS" if up else "FAIL", f"{word}: current consumption, Y, i and P all rise",
          f"dY={s2.y-eq0.y:+.4f}, di={(s2.i-eq0.i)*100:+.3f}pp/qtr, dP={(s2.p/eq0.p-1)*100:+.3f}%, dc1={s2.c1-eq0.c1:+.4f}")

# ------------------------------------------------------------------ 4. theory limits
section("4. Theory limits")
k = 3.0
nm = solve(replace(base, money=base.money * k, p_sticky=base.p_sticky * k), reference_y=eq0.y)
check("PASS" if abs(nm.y - eq0.y) < 1e-8 and abs(nm.p / eq0.p - k) < 1e-8 and abs(nm.i - eq0.i) < 1e-8 else "FAIL",
      "Money neutrality: scaling M and the sticky price together scales P, leaves real variables unchanged",
      f"P x{nm.p/eq0.p:.4f}, dY={nm.y-eq0.y:.1e}, di={nm.i-eq0.i:.1e}")
dy = {}
for mu in (0.05, 0.65, 0.95):
    pb = replace(base, mu=mu)
    try:
        e_mu = solve(pb, reference_y=eq0.y)
        e_m = solve(apply_shocks(pb, {"money": 5}), reference_y=e_mu.y)
        dy[mu] = ((e_m.y / e_mu.y - 1) * 100, (e_m.p / e_mu.p - 1) * 100)
    except ValueError as exc:
        dy[mu] = (np.nan, np.nan)
print("         +5% money -> (%dY, %dP) by sticky share mu:", {m: tuple(round(x, 3) for x in v) for m, v in dy.items()})
ok = dy[0.95][0] > dy[0.65][0] > dy[0.05][0] and dy[0.05][1] > dy[0.65][1] > dy[0.95][1]
check("PASS" if ok else "FAIL", "Stickier prices (higher mu): money moves output more and prices less",
      "as expected: sticky -> real effects, flexible -> price effects" if ok else "ordering violated")
p1 = replace(base, mu=0.999)
e1 = solve(p1, reference_y=eq0.y)
check("PASS" if abs(e1.p - 1.0) < 2e-3 else "WARN", "As mu -> 1 (all prices sticky) the price level stays near the sticky price",
      f"P = {e1.p:.4f} vs P_sticky = {base.p_sticky}")

# ------------------------------------------------------------------ 5. slider sweeps
section("5. Slider sweeps (full slider ranges, one slider at a time)")
SLIDERS = {"a1": (-20, 20), "a2": (-20, 20), "money": (-20, 20), "g": (-20, 20),
           "pi_e": (-3, 3), "beta": (0.90, 1.00)}
for key, (lo_, hi_) in SLIDERS.items():
    vals = np.linspace(lo_, hi_, 81)
    ys, bad = [], []
    prev = eq0.y
    for v in vals:
        try:
            e = solve(apply_shocks(base, {key: float(v)}), reference_y=prev)
            ys.append(e.y)
            prev = e.y
        except ValueError:
            ys.append(np.nan)
            bad.append(round(float(v), 4))
    ys = np.array(ys)
    jumps = np.nanmax(np.abs(np.diff(ys[np.isfinite(ys)]))) if np.isfinite(ys).sum() > 1 else np.nan
    status = "PASS" if not bad and jumps < 0.1 else ("WARN" if not bad or jumps < 0.1 else "FAIL")
    check(status, f"Slider {key:6s} range [{lo_}, {hi_}]",
          f"infeasible at {len(bad)}/81 points" + (f" (e.g. {bad[:3]})" if bad else "") +
          f"; largest step in Y between neighbouring points {jumps:.4f}")

# ------------------------------------------------------------------ 6. plausibility
section("6. Plausibility at the slider extremes")
worst = {}
for key, (lo_, hi_) in SLIDERS.items():
    for v in (lo_, hi_):
        try:
            e = solve(apply_shocks(base, {key: float(v)}), reference_y=eq0.y)
            worst[(key, v)] = e
        except ValueError:
            pass
print("         slider extreme  ->  output, annualised interest rate, price level (vs baseline)")
for (k_, v), e in worst.items():
    print(f"           {k_:6s} {v:>6}:  Y {100*(e.y/eq0.y-1):+6.2f}%   i {((1+e.i)**4-1)*100:+7.1f}%   P {100*(e.p/eq0.p-1):+6.2f}%")
wild = [(k_, v, round(((1 + e.i) ** 4 - 1) * 100)) for (k_, v), e in worst.items() if abs((1 + e.i) ** 4 - 1) > 0.20]
check("WARN" if wild else "PASS", "Slider extremes imply annualised interest rates beyond +/-20%",
      "; ".join(f"{k_} {v}: {r:+d}%" for k_, v, r in wild) +
      ". Output barely moves (steep IS curve) while the rate has to swing wildly to clear the money market." if wild else "")
neg_i = [(k_, round(e.i * 100, 2)) for k_, e in worst.items() if e.i < 0]
check("WARN" if neg_i else "PASS", "Nominal rate can go negative with no lower bound in the model",
      "e.g. " + ", ".join(f"{k_}: {v}%/qtr" for k_, v in neg_i[:4]) if neg_i else "")
big = [(k_, round((e.y / eq0.y - 1) * 100, 1)) for k_, e in worst.items() if abs(e.y / eq0.y - 1) > 0.15]
check("WARN" if big else "PASS", "Output moves by more than 15% from a single slider", f"{big}" if big else "")
e_hi_beta = worst.get(("beta", 0.90))
if e_hi_beta is not None:
    check("WARN" if e_hi_beta.i > 0.02 else "PASS",
          "beta = 0.90 (very impatient) implies a quarterly interest rate of",
          f"{e_hi_beta.i*100:.1f}% per quarter = {((1+e_hi_beta.i)**4-1)*100:.0f}% annual; far outside Japan's recent range")

# ------------------------------------------------------------------ 7. policy page
section("7. Policy page consistency")
var = FittedVAR.fit(str(ROOT / "BOJ_Master_Dataset.csv"), str(ROOT / "data" / "esri_investment_quarterly.csv"))
zero = simulate(base, {"beta": base.beta}, var, horizon=12, policy="monetary")
check("PASS" if np.allclose(zero["with"].drop(columns="horizon").to_numpy(), 0, atol=1e-9) else "FAIL",
      "No shock (beta at its baseline level) + monetary rule: nothing happens", "")
shock = {"a1": 5.0}
out0 = simulate(base, shock, var, horizon=12, policy="none")
main = solve(apply_shocks(base, shock), reference_y=eq0.y)
check("PASS" if np.allclose(out0["initial_state"], impact_vector(main, eq0)) else "FAIL",
      "Policy page starting point equals the IS-LM page for the same shock", "")
# Plausibility of the 'no added policy' path: a modest shock should not explode.
rows, worst_amp = [], 0.0
for label, sh in [("A1 +5%", {"a1": 5}), ("A2 +5%", {"a2": 5}), ("Money +5%", {"money": 5}),
                  ("G +5%", {"g": 5}), ("beta 0.99", {"beta": 0.99})]:
    o = simulate(base, sh, var, horizon=20, policy="none")["no"]
    rows.append((label, o.Y[0], o.Y[4], o.Y[12], o.Y[20], o.K[20]))
    if abs(o.Y[12]) > 5 and abs(o.Y[12]) > 5 * abs(o.Y[0]):
        worst_amp = max(worst_amp, abs(o.Y[12]) / max(abs(o.Y[0]), 1e-9))
print("         Output deviation (%) with NO added policy:  impact   Q4    Q12    Q20   | investment Q20")
for r in rows:
    print(f"           {r[0]:10s}                           {r[1]:7.2f} {r[2]:6.2f} {r[3]:7.2f} {r[4]:7.2f}  | {r[5]:8.2f}")
check("FAIL" if worst_amp else "PASS", "Paths after a modest shock stay the same order of magnitude as the shock",
      "output deviation grows far beyond the impact effect (e.g. A2 +5%: +1.9% on impact, about -40% after 12 quarters). "
      "Likely causes: the IS-LM LEVEL difference is fed into the VAR as a one-quarter GROWTH rate, the VAR is close to a unit "
      "root, and the rate is passed in quarterly percentage points while the VAR is estimated on annual percent."
      if worst_amp else "")
check("WARN", "Unit mismatch in the interest rate fed to the VAR",
      "impact_vector uses 100*(i - i0) with i a QUARTERLY decimal; the VAR rate is in ANNUAL percentage points "
      "(BOJ_Master_Dataset.csv: 0.728 = 0.728% a year). A factor of about 4.")
out_f = simulate(base, shock, var, horizon=12, policy="fiscal", fiscal_change=5.0)
d_y = out_f["with"].Y - out_f["no"].Y
check("PASS" if d_y.iloc[0] > 0 else "FAIL", "+5% government spending raises output vs no policy on impact",
      f"quarter 0 {d_y.iloc[0]:+.3f}%, quarter 12 {d_y.iloc[-1]:+.3f}%")
out_m = simulate(base, {"money": 10.0}, var, horizon=12, policy="monetary", response_strength="Strong")
inn = out_m["innovations_bp"]
check("PASS" if np.abs(inn).sum() <= 25.0 + 1e-9 else "FAIL",
      "Monetary rule respects the 25 bp total budget", f"total absolute innovations {np.abs(inn).sum():.1f} bp")
bad_runs = 0
for pol in ("none", "monetary", "fiscal"):
    for key, (lo_, hi_) in SLIDERS.items():
        for v in (lo_, hi_):
            try:
                o = simulate(base, {key: float(v)}, var, horizon=20, policy=pol)
                if not np.isfinite(o["with"].drop(columns="horizon").to_numpy()).all():
                    bad_runs += 1
            except ValueError:
                pass
check("PASS" if bad_runs == 0 else "WARN", "All policy scenarios at slider extremes return finite numbers", f"{bad_runs} runs with NaN")
check("WARN", "A beta (or any) shock is mapped into the VAR as a one-quarter jump in growth rates",
      "The IS-LM level difference is treated as a single-quarter growth deviation (a stated modelling assumption), "
      "so one-off level shifts then evolve like estimated growth shocks.")

# ------------------------------------------------------------------ 8. fitted VAR
section("8. Fitted four-variable VAR (BOJ_Master_Dataset.csv + ESRI investment)")
check("PASS" if var.spectral_radius < 1 else "FAIL", f"VAR({var.lag}) is stable",
      f"spectral radius {var.spectral_radius:.3f}, {var.nobs} observations, {var.sample_start} to {var.sample_end}")
check("WARN" if var.spectral_radius > 0.95 else "PASS", "Persistence is close to a unit root",
      f"spectral radius {var.spectral_radius:.3f}: responses die out extremely slowly, so 20-40 quarter paths are "
      "dominated by that persistence" if var.spectral_radius > 0.95 else "")
irf = var.impulse_response(5.0, 40)
cum = np.cumsum(irf[:, :3], axis=0)          # GDP, price, investment LEVEL responses (%)
check("PASS" if abs(irf[0, 3] - 0.05) < 1e-12 and np.allclose(irf[0, :3], 0) else "FAIL",
      "+5 bp shock: rate moves 0.05 pp on impact, nothing else does (rate ordered last)", "")
early = [h for h in range(1, 4) if cum[h, 0] > 0]
check("WARN" if early else "PASS", "GDP RISES after a rate increase in the first quarters",
      f"GDP level response quarter 1: {cum[1,0]:+.2f}%, quarter 2: {cum[2,0]:+.2f}%; theory says it should fall" if early else "")
avg_bp = irf[:13, 3].mean() * 100
per100 = cum[12, 0] / avg_bp * 100
check("WARN", "Size of the GDP / investment response looks large",
      f"after 12 quarters GDP {cum[12,0]:+.2f}% and investment {cum[12,2]:+.2f}% for a rate path averaging {avg_bp:.1f} bp "
      f"(about {per100:.0f}% GDP per 100 bp). Compare with published monetary-VAR estimates for Japan.")
check("WARN", "No mean reversion in levels at long horizons",
      f"quarter 40: GDP {cum[40,0]:+.2f}%, prices {cum[40,1]:+.2f}%, investment {cum[40,2]:+.2f}% from a single 5 bp impulse "
      f"even though the rate itself fades to {irf[40,3]*100:.1f} bp")
check("WARN", "The policy page scales this response LINEARLY by basis points",
      "the feedback rule may add up to 25 bp, five times the reference shock, with no check that the VAR remains valid at that size")
check("WARN", "Identification rests on Cholesky ordering and a near-zero-rate sample",
      "Japan's policy rate was close to zero for much of 2000-2024, so there is little rate variation to estimate from.")

# ------------------------------------------------------------------ summary
n = {s: sum(1 for r in results if r[0] == s) for s in ("PASS", "WARN", "FAIL")}
print(f"\nSummary: {n['PASS']} passed, {n['WARN']} warnings, {n['FAIL']} failed")
sys.exit(1 if n["FAIL"] else 0)
