"""Estimate and export Japan's quarterly 4-variable VAR from committed datasets.

Usage from repo root:
 python analysis/var_analysis.py --master BOJ_Master_Dataset.csv --esri data/esri_investment_quarterly.csv

Cholesky ordering: GDP growth, CPI inflation, real GFCF growth, policy rate.
Outputs: diagnostic txt, coefficient JSON, and 1bp monetary-policy IRFs.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from fitted_var import FittedVAR,load_quarterly_data


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--master',default=str(ROOT/'BOJ_Master_Dataset.csv'))
    ap.add_argument('--esri',default=str(ROOT/'data'/'esri_investment_quarterly.csv'))
    ap.add_argument('--outdir',default=str(ROOT/'var_output'))
    ap.add_argument('--horizon',type=int,default=40)
    a=ap.parse_args()
    model=FittedVAR.fit(a.master,a.esri)
    out=Path(a.outdir);out.mkdir(parents=True,exist_ok=True)
    payload={'variables':list(model.variables),'A':model.A.tolist(),
             'Sigma':model.Sigma.tolist(),'lags':model.lag,
             'spectral_radius':model.spectral_radius,
             'nobs':model.nobs,'sample_start':model.sample_start,
             'sample_end':model.sample_end,'bic':model.bic,
             'identification':'Cholesky order GDP growth, inflation, investment growth, rate',
             'interpretation':'Reduced-form VAR; IS-LM shock mapped to initial VAR state under an explicit assumption.'}
    (out/'fitted_var_four.json').write_text(json.dumps(payload,indent=2))
    impulse=model.impulse_response(1.,a.horizon)
    cumulative=np.cumsum(impulse[:,:3],axis=0)
    labels=['GDP level (cumulative % deviation)','Price level (cumulative % deviation)',
            'Investment level (cumulative % deviation)','Policy rate (pp)']
    rows=[]
    for h in range(a.horizon+1):
        for j,label in enumerate(labels):
            response=float(cumulative[h,j] if j<3 else impulse[h,3])
            rows.append({'shock':'Policy rate +1bp','horizon':h,'variable':label,'response':response})
    pd.DataFrame(rows).to_csv(out/'monetary_irf_four.csv',index=False)
    diagnostics=(f'Four-variable VAR({model.lag})\n'
                 f'Sample: {model.sample_start} to {model.sample_end}; nobs={model.nobs}\n'
                 f'Variables: {model.variables}\n'
                 f'BIC: {model.bic:.6f}; spectral radius: {model.spectral_radius:.6f} (stable <1)\n'
                 'CPI in source is not seasonally adjusted; quarterly seasonality dummies included.\n'
                 'Investment: ESRI real seasonally adjusted gross fixed capital formation, annualized level.\n'
                 'Monetary identification: rate last in Cholesky ordering, no contemporaneous Y/P/K response.\n'
                 'No structural identification of fiscal or productivity shocks.\n')
    (out/'diagnostics.txt').write_text(diagnostics)
    print(diagnostics)

if __name__=='__main__':main()
