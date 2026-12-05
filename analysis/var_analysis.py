import argparse
from pathlib import Path

import numpy as np
import pandas as pd

COLS = {"gdp": "Real_GDP", "cpi": "CPI", "rate": "BOJ_Policy_Rate_Proxy"}
START = "2000-04-01"          
ORDER = ["gdp_growth", "inflation", "rate"]  
CHOLESKY_ORDERS = {
    "gdp-inflation-rate": ("gdp_growth", "inflation", "rate"),
    "gdp-rate-inflation": ("gdp_growth", "rate", "inflation"),
    "rate-gdp-inflation": ("rate", "gdp_growth", "inflation"),
}

PULSES = {
    "gfc_2008Q4": "2008-10-01",
    "gfc_2009Q1": "2009-01-01",
    "tax_2014Q2": "2014-04-01",   # consumption tax 5% -> 8%
    "covid_2020Q2": "2020-04-01",
}
VAR_NAMES = {
    "gdp": "Real GDP level (cumulative % deviation)",
    "infl": "Inflation, QoQ (pp)",
    "rate": "Overnight rate (pp)",
}


def load_data(path, use_dummies=True, pulses=None, start=START, end=None):
    raw = pd.read_excel(path)
    raw["Date"] = pd.to_datetime(raw["Date"])
    raw = raw.sort_values("Date").set_index("Date")
    d = pd.DataFrame(index=raw.index)
    d["gdp_growth"] = 100 * np.log(raw[COLS["gdp"]]).diff()      # % per quarter
    d["inflation"] = 100 * np.log(raw[COLS["cpi"]]).diff()       # % per quarter (CPI is NOT seasonally adjusted)
    d["rate"] = raw[COLS["rate"]]                                # % per year
    # Transform before truncating so the first retained growth rate uses its actual lag.
    d = d.loc[start:end].dropna()
    # exogenous: seasonal dummies (CPI is unadjusted) + optional pulse dummies
    exog = pd.DataFrame(index=d.index)
    for q in (2, 3, 4):
        exog[f"Q{q}"] = (d.index.quarter == q).astype(float)
    if use_dummies:
        for name, date in PULSES.items():
            if pulses is not None and name not in pulses:
                continue
            if pd.Timestamp(date) in d.index:
                exog[name] = (d.index == pd.Timestamp(date)).astype(float)
    return d[ORDER], exog


def build_xy(Y, E, p):
    """Y: (T,k) endogenous, E: (T,m) exogenous. Returns X (T-p, 1+k*p+m), Yt (T-p,k)."""
    T, k = Y.shape
    lags = [Y[p - i - 1 : T - i - 1] for i in range(p)]          # y_{t-1},...,y_{t-p}
    X = np.hstack([np.ones((T - p, 1))] + lags + [E[p:]])
    return X, Y[p:]


def fit_var(Y, E, p):
    X, Yt = build_xy(Y, E, p)
    B = np.linalg.lstsq(X, Yt, rcond=None)[0]                   # (n_reg, k)
    U = Yt - X @ B
    dof = X.shape[0] - X.shape[1]
    Sigma = U.T @ U / dof
    k = Y.shape[1]
    A = [B[1 + i * k : 1 + (i + 1) * k].T for i in range(p)]     # A_i: (k,k)
    return dict(B=B, A=A, U=U, Sigma=Sigma, X=X, p=p, k=k, nobs=X.shape[0])


def companion(A):
    p, k = len(A), A[0].shape[0]
    C = np.zeros((k * p, k * p))
    C[:k, :] = np.hstack(A)
    if p > 1:
        C[k:, :-k] = np.eye(k * (p - 1))
    return C


def ma_coefs(A, H):
    """Phi_0..Phi_H (k,k)."""
    k = A[0].shape[0]
    Phi = [np.eye(k)]
    for h in range(1, H + 1):
        s = np.zeros((k, k))
        for i in range(1, min(h, len(A)) + 1):
            s += Phi[h - i] @ A[i - 1]
        Phi.append(s)
    return np.array(Phi)


def irf_from_fit(fit, H, shock_pp, order=CHOLESKY_ORDERS["gdp-inflation-rate"]):
    """Apply Cholesky in the selected order; return responses in canonical order."""
    perm = [ORDER.index(name) for name in order]
    rate_col = order.index("rate")
    P = np.linalg.cholesky(fit["Sigma"][np.ix_(perm, perm)])
    impact = np.empty(len(ORDER))
    impact[perm] = P[:, rate_col] * (shock_pp / P[rate_col, rate_col])
    Phi = ma_coefs(fit["A"], H)
    return np.array([Phi[h] @ impact for h in range(H + 1)])


def to_reported(irf):
    """Cumulate GDP growth inside (so bootstrap bands are for the LEVEL path)."""
    out = irf.copy()
    gdp_idx = ORDER.index("gdp_growth")
     # Set the size of the overnight rate move in the quarter the shock hits.
    out[:, gdp_idx] = np.cumsum(irf[:, gdp_idx])
    return out


def bootstrap_irf(Y, E, fit, H, shock_pp, B=2000, seed=123, order=CHOLESKY_ORDERS["gdp-inflation-rate"]):
    rng = np.random.default_rng(seed)
    p, k = fit["p"], fit["k"]
    T = Y.shape[0]
    U = fit["U"] - fit["U"].mean(axis=0)
    coefB = fit["B"]
    draws, bad = [], 0
    for _ in range(B):
        Ustar = U[rng.integers(0, U.shape[0], size=T - p)]
        Ys = np.zeros_like(Y)
        Ys[:p] = Y[:p]                                           # actual initial values
        for t in range(p, T):
            x = np.concatenate([[1.0], *[Ys[t - i - 1] for i in range(p)], E[t]])
            Ys[t] = x @ coefB + Ustar[t - p]
        try:
            f = fit_var(Ys, E, p)
            draws.append(to_reported(irf_from_fit(f, H, shock_pp, order)))
        except np.linalg.LinAlgError:
            bad += 1
    return np.array(draws), bad


def lag_table(Y, E, pmax):
    """Compare lags on a COMMON sample (first pmax obs dropped for every p)."""
    rows = []
    Yc = Y
    for p in range(1, pmax + 1):
        X, Yt = build_xy(Yc, E, p)
        X, Yt = X[pmax - p :], Yt[pmax - p :]
        B = np.linalg.lstsq(X, Yt, rcond=None)[0]
        U = Yt - X @ B
        n, k = U.shape
        S = U.T @ U / n
        ll = np.linalg.slogdet(S)[1]
        npar = k * X.shape[1]
        rows.append(dict(p=p, AIC=ll + 2 * npar / n, BIC=ll + np.log(n) * npar / n, HQ=ll + 2 * np.log(np.log(n)) * npar / n))
    return pd.DataFrame(rows).set_index("p")


def ljung_box(u, lags=8):
    from scipy.stats import chi2
    n = len(u)
    u = u - u.mean()
    acf = [np.sum(u[l:] * u[:-l]) / np.sum(u * u) for l in range(1, lags + 1)]
    Q = n * (n + 2) * sum(a * a / (n - l) for l, a in enumerate(acf, start=1))
    return Q, 1 - chi2.cdf(Q, lags)


def adjusted_portmanteau(U, var_lags, max_lag):
    """Joint test of residual autocorrelation through max_lag; asymptotic p-value."""
    from scipy.stats import chi2

    n, k = U.shape
    if not var_lags < max_lag < n:
        raise ValueError("The test requires VAR lags < test lags < residual observations.")
    inverse_cov = np.linalg.inv(U.T @ U / n)
    stat = 0.0
    for lag in range(1, max_lag + 1):
        autocov = U[lag:].T @ U[:-lag] / n
        stat += np.trace(autocov.T @ inverse_cov @ autocov @ inverse_cov) / (n - lag)
    stat *= n**2
    df = k**2 * (max_lag - var_lags)
    return stat, df, chi2.sf(stat, df)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="BOJ_Master_Dataset.xlsx")
    ap.add_argument("--lags", type=int, default=3, help="VAR order (default 3)")
    ap.add_argument("--start", default=START, help="first usable quarterly observation (before forming VAR lags)")
    ap.add_argument("--end", help="last date included in the data window, e.g. 2023-12-31")
    ap.add_argument("--maxlag", type=int, default=4)
    ap.add_argument("--shock-bp", type=float, default=5.0, help="reference shock to the overnight rate, in bp")
    ap.add_argument("--order", choices=CHOLESKY_ORDERS, default="gdp-inflation-rate")
    ap.add_argument("--horizon", type=int, default=12)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--level", type=float, default=95.0)
    ap.add_argument("--no-dummies", action="store_true")
    ap.add_argument("--pulses", default="tax_2014Q2,covid_2020Q2", help="pulse dummies to keep; available: gfc_2008Q4,gfc_2009Q1,tax_2014Q2,covid_2020Q2")
    ap.add_argument("--outdir", default="var_output")
    a = ap.parse_args()

    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    D, E = load_data(a.data, use_dummies=not a.no_dummies,
                   pulses=a.pulses.split(",") if a.pulses else None, start=a.start, end=a.end)
    if D.empty:
        ap.error("No usable observations in the selected date window.")
    Y, Ev = D.values, E.values
    shock_pp = a.shock_bp / 100.0
    log = []
    log.append(f"Sample: {D.index[0].date()} .. {D.index[-1].date()}  (T={len(D)})")
    order = CHOLESKY_ORDERS[a.order]
    log.append(f"Variables (Cholesky order): {list(order)}")
    log.append(f"Exogenous: {list(E.columns)}")

    lt = lag_table(Y, Ev, a.maxlag)
    log.append("\nLag selection (common sample; smaller is better):\n" + lt.round(4).to_string())
    p = a.lags
    log.append(f"\nVAR order used: p = {p}")

    fit = fit_var(Y, Ev, p)
    log.append(f"Estimation sample: {D.index[p].date()} .. {D.index[-1].date()}  (n={fit['nobs']})")
    eig = np.abs(np.linalg.eigvals(companion(fit["A"])))
    log.append(f"Max |eigenvalue| of companion matrix = {eig.max():.3f}  (stable if < 1)")
    if eig.max() >= 1:
        unstable_log = "\n".join(log) + "\nUnstable fit: IRFs not exported.\n"
        (out / "var_diagnostics.txt").write_text(unstable_log)
        raise SystemExit(unstable_log)
    log.append("\nResidual Ljung-Box (8 lags) p-values (want > 0.05):")
    for j, n in enumerate(ORDER):
        Q, pv = ljung_box(fit["U"][:, j])
        log.append(f"  {n:11s} Q={Q:6.2f}  p={pv:.3f}")
    log.append("\nAdjusted multivariate Portmanteau test (H0: no joint residual autocorrelation through h):")
    for h in (6, 8, 12):
        if not p < h < fit["nobs"]:
            log.append(f"  h={h:2d}: skipped (requires VAR lags < h < residual observations)")
            continue
        try:
            stat, df, pv = adjusted_portmanteau(fit["U"], p, h)
        except np.linalg.LinAlgError:
            log.append(f"  h={h:2d}: unavailable (singular residual covariance)")
            continue
        log.append(f"  h={h:2d}: Q={stat:7.2f}  df={df:2d}  p={pv:.5f}")
    log.append("\nResidual correlation matrix:\n" + pd.DataFrame(np.corrcoef(fit["U"].T), index=ORDER, columns=ORDER).round(3).to_string())
    names = ["const"] + [f"{v}_L{i+1}" for i in range(p) for v in ORDER] + list(E.columns)
    log.append("\nCoefficients (rows=regressors, cols=equations):\n" + pd.DataFrame(fit["B"], index=names, columns=ORDER).round(4).to_string())

    H = a.horizon
    point = to_reported(irf_from_fit(fit, H, shock_pp, order))
    draws, bad = bootstrap_irf(Y, Ev, fit, H, shock_pp, B=a.boot, order=order)
    lo_q, hi_q = (100 - a.level) / 2, 100 - (100 - a.level) / 2
    lo, hi = np.percentile(draws, [lo_q, hi_q], axis=0)
    # Keep the empirical percentile endpoints even when a point estimate falls outside.
    n_outside = int(((lo > point) | (hi < point)).sum())
    log.append(f"\nBootstrap draws: {len(draws)} (failed: {bad}); {a.level:.0f}% pointwise percentile bands; "
               f"{n_outside} point estimates outside their raw percentile bands")

    shock_name = f"Overnight rate +{a.shock_bp:g}bp"
    rows = []
    for j, key in enumerate(["gdp", "infl", "rate"]):
        for h in range(H + 1):
            rows.append(dict(shock=shock_name, horizon=h, variable=VAR_NAMES[key],
                             response=point[h, j], lower=lo[h, j], upper=hi[h, j]))
    df = pd.DataFrame(rows).round(6)
    df.to_csv(out / "irf_results.csv", index=False)

    g = point[:, 0]
    checkpoints = "; ".join(f"h={h}: {g[h]:+.3f}% [{lo[h,0]:+.3f}, {hi[h,0]:+.3f}]" for h in (4, 8) if h <= H)
    log.append(f"\nGDP level: {checkpoints}; minimum {g.min():+.3f}% at h={int(g.argmin())}")
    ih = int(np.abs(point[:, 1]).argmax())
    log.append(f"Inflation peak response {point[ih,1]:+.3f}pp at h={ih} [{lo[ih,1]:+.3f}, {hi[ih,1]:+.3f}]")
    (out / "var_diagnostics.txt").write_text("\n".join(log))
    print("\n".join(log[:12]))
    print("\n".join(log[-4:]))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
        for j, key in enumerate(["gdp", "infl", "rate"]):
            ax[j].fill_between(range(H + 1), lo[:, j], hi[:, j], alpha=0.2)
            ax[j].plot(range(H + 1), point[:, j])
            ax[j].axhline(0, color="grey", ls="--", lw=0.8)
            ax[j].set_title(VAR_NAMES[key], fontsize=9)
            ax[j].set_xlabel("Quarters after shock")
        fig.tight_layout()
        fig.savefig(out / "irf_plot.png", dpi=150)
    except ImportError:
        pass
    print(f"\nWrote {out/'irf_results.csv'}")


if __name__ == "__main__":
    main()
