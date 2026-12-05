"""VAR result loader: one row per shock × horizon × response variable.

Accepts a tidy CSV with columns shock,horizon,variable,response,lower,upper.
Units, transformation and shock identification come from the VAR specification (analysis/var_analysis.py).
"""
import pandas as pd

REQUIRED=['shock','horizon','variable','response','lower','upper']


def load_irf(source):
    df = pd.read_csv(source)
    missing=[x for x in REQUIRED if x not in df.columns]
    if missing:
        raise ValueError('Missing CSV columns: '+', '.join(missing))
    df=df.copy()
    for col in ('horizon','response','lower','upper'):
        df[col]=pd.to_numeric(df[col],errors='raise')
    if df[REQUIRED].isna().any().any():
        raise ValueError('Missing values detected in IRF columns')
    if not (df['horizon'] >= 0).all():
        raise ValueError('Horizon must be nonnegative')
    if not (df.lower <= df.response).all() or not (df.response <= df.upper).all():
        raise ValueError('Require lower <= response <= upper')
    if df.duplicated(['shock','horizon','variable']).any():
        raise ValueError('Duplicate shock/horizon/variable combinations')
    return df.sort_values(['shock','variable','horizon'])
