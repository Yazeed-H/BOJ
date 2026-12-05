"""Pipeline test for fitted_var.py on a SYNTHETIC quarterly dataset (no Japan estimates are invented)."""
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from fitted_var import FittedVAR, load_quarterly_data

rng = np.random.default_rng(0)
dates = pd.date_range("1999-01-01", periods=120, freq="QS")
gdp = 100 * np.exp(np.cumsum(rng.normal(0.2, 0.5, 120)) / 100)
cpi = 100 * np.exp(np.cumsum(rng.normal(0.1, 0.3, 120)) / 100)
rate = np.clip(0.5 + np.cumsum(rng.normal(0, 0.05, 120)), 0, None)
gfcf = 100 * np.exp(np.cumsum(rng.normal(0.1, 1.0, 120)) / 100)

with tempfile.TemporaryDirectory() as tmp:
    master, esri = Path(tmp) / "master.csv", Path(tmp) / "esri.csv"
    pd.DataFrame({"Date": dates.strftime("%Y-%m-%d"), "Real_GDP": gdp, "CPI": cpi,
                  "BOJ_Policy_Rate_Proxy": rate}).to_csv(master, index=False)
    pd.DataFrame({"Date": dates.strftime("%Y-%m-%d"), "Real_GFCF_ESRI": gfcf}).to_csv(esri, index=False)
    frame, exog = load_quarterly_data(master, esri)
    assert list(frame.columns) == ["gdp_growth", "inflation", "investment_growth", "rate"]
    assert exog.shape == (len(frame), 3) and not frame.isna().any().any()
    model = FittedVAR.fit(master, esri)
    assert 1 <= model.lag <= 4 and model.spectral_radius < 1 and model.A.shape[1:] == (4, 4)
    irf = model.impulse_response(5.0, 12)
    assert irf.shape == (13, 4) and np.isclose(irf[0, 3], 0.05) and np.allclose(irf[0, :3], 0)

    bad = pd.read_csv(esri); bad.loc[3, "Real_GFCF_ESRI"] = -1.0; bad.to_csv(esri, index=False)
    try:
        load_quarterly_data(master, esri)
        raise AssertionError("accepted a non-positive level")
    except ValueError:
        pass
print("All fitted VAR pipeline tests passed")
