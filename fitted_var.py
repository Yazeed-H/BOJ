"""Quarterly four-variable reduced-form VAR for Japanese macroeconomic data.

Uses Japanese Master Dataset (GDP, CPI, rate) and ESRI real GFCF (investment).
The Cholesky monetary shock and mapping of IS–LM impact deviations into a VAR
initial condition are identifying / simulation assumptions, not causal facts.
"""
from dataclasses import dataclass
import numpy as np
import pandas as pd

VARIABLES = ('gdp_growth', 'inflation', 'investment_growth', 'rate')


def load_quarterly_data(master_csv, esri_csv, start='2000-04-01'):
    master = pd.read_csv(master_csv, encoding='utf-8-sig')
    esri = pd.read_csv(esri_csv, encoding='utf-8-sig')
    for d in (master, esri):
        d['Date'] = pd.to_datetime(d['Date']).dt.to_period('Q').dt.start_time
        if d['Date'].duplicated().any():
            raise ValueError('Duplicate quarterly dates in input data')
    master = master.set_index('Date').sort_index()
    esri = esri.set_index('Date').sort_index()
    cols = ['Real_GDP', 'CPI', 'BOJ_Policy_Rate_Proxy']
    missing = [c for c in cols if c not in master.columns]
    if missing or 'Real_GFCF_ESRI' not in esri.columns:
        raise ValueError(f'Missing required series: {missing or "Real_GFCF_ESRI"}')
    d = master[cols].join(esri[['Real_GFCF_ESRI']], how='inner')
    for c in [*cols, 'Real_GFCF_ESRI']:
        d[c] = pd.to_numeric(d[c], errors='coerce')
    for c in ['Real_GDP', 'CPI', 'Real_GFCF_ESRI']:
        if (d[c].dropna() <= 0).any():
            raise ValueError(f'Non-positive levels in {c}')
    transformed = pd.DataFrame(index=d.index)
    transformed['gdp_growth'] = np.log(d['Real_GDP']).diff() * 100
    transformed['inflation'] = np.log(d['CPI']).diff() * 100
    transformed['investment_growth'] = np.log(d['Real_GFCF_ESRI']).diff() * 100
    transformed['rate'] = d['BOJ_Policy_Rate_Proxy'] # policy rate in percentage points
    transformed = transformed.loc[pd.Timestamp(start):].dropna()
    if len(transformed) < 40:
        raise ValueError('Fewer than 40 aligned quarterly observations')
    # CPI from Master Dataset is not SA; four quarterly seasonality indicators
    # are reduced to Q2, Q3 and Q4 dummies (Q1 is the omitted category).
    exog = np.column_stack([(transformed.index.quarter == q).astype(float)
                            for q in (2,3,4)])
    return transformed, exog


def _design(y, exog, p):
    n,k=y.shape
    X=np.column_stack([np.ones(n-p)] + [y[p-j:n-j] for j in range(1,p+1)]
                      + [exog[p:]])
    return X,y[p:]


def _companion(a):
    p,k=a.shape[:2]
    c=np.zeros((p*k,p*k));c[:k,:]=np.hstack(a)
    if p>1:c[k:,:-k]=np.eye((p-1)*k)
    return c


@dataclass
class FittedVAR:
    A: np.ndarray
    Sigma: np.ndarray
    variables: tuple
    spectral_radius: float
    lag: int
    nobs: int
    sample_start: str
    sample_end: str
    bic: float

    @classmethod
    def fit(cls, master_csv, esri_csv, max_lags=4):
        frame, exog = load_quarterly_data(master_csv, esri_csv)
        y=frame.loc[:, VARIABLES].to_numpy(float)
        results=[]
        for p in range(1,min(max_lags, 4)+1):
            X,Y=_design(y,exog,p)
            if len(Y)<=X.shape[1]+8:continue
            coef=np.linalg.lstsq(X,Y,rcond=None)[0]
            errors=Y-X@coef
            dof=len(Y)-X.shape[1]
            sigma=errors.T@errors/dof
            a=np.stack([coef[1+(j-1)*4:1+j*4].T for j in range(1,p+1)])
            radius=float(np.max(np.abs(np.linalg.eigvals(_companion(a)))))
            sign, logdet=np.linalg.slogdet(errors.T@errors/len(Y))
            if sign<=0:continue
            bic=float(logdet+np.log(len(Y))*(4*X.shape[1])/len(Y))
            results.append((bic,radius,p,a,sigma,len(Y)))
        stable=[r for r in results if r[1]<1.0]
        if not stable:
            raise ValueError('No stable fitted VAR among lag orders 1–4; cannot present stable long-run responses')
        bic,radius,p,a,sigma,nobs=min(stable,key=lambda r:r[0])
        return cls(a,sigma,VARIABLES,radius,p,nobs,
                   str(frame.index[p].date()),str(frame.index[-1].date()),bic)

    def propagate(self, initial, horizon):
        """Response to impact-state deviation, with no additional innovations.

        Each component is a deviation of the transformed quarterly series
        (GDP growth %, inflation %, GFCF growth %, rate pp) from the baseline.
        Pre-impact lagged deviations are zero, so all change is dated t=0.
        """
        initial=np.asarray(initial,float)
        if initial.shape!=(4,) or not np.isfinite(initial).all() or horizon<0:
            raise ValueError('Invalid four-variable initial impact vector')
        result=np.zeros((horizon+1,4));result[0]=initial
        for h in range(1,horizon+1):
            for j,a in enumerate(self.A,1):
                if h-j>=0:result[h]+=a@result[h-j]
        return result

    def monetary_impact(self, basis_points=1.0):
        """Orthogonalized rate innovation, Cholesky order Y,π,K,i.

        This ordering places the rate last, i.e. assumes no contemporaneous
        impact on Y, π, K. Alternative orders produce different results.
        """
        chol=np.linalg.cholesky(self.Sigma)
        impact=chol[:,3]/chol[3,3]*(basis_points/100.)
        return impact

    def impulse_response(self, basis_points, horizon):
        return self.propagate(self.monetary_impact(basis_points),horizon)
