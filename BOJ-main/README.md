# BOJ Macroeconomic Policy Simulator — Four-variable VAR integration

## Purpose and current status

The web dashboard retains the structural IS–LM + partially sticky-price model and six
external shock controls (A1, A2, M, G, expected inflation, beta). A1, A2, M and G are
relative percentage changes, expected inflation is a change in percentage points, and the discount factor
**beta is set directly as a level** (baseline 0.9975), not as a percentage. Its Policy Response &
Dynamic Simulation page estimates a **four-variable VAR** from Japanese quarterly data:

1. GDP growth — log difference of real GDP, % per quarter
2. Inflation — log difference of CPI, % per quarter (seasonality dummies)
3. Real gross fixed capital formation growth — log difference of ESRI series, % per quarter
4. Policy rate — BOJ policy rate proxy, percentage points

The GUI displays **Y, P, L, K, i**:
- GDP Y, CPI price level P and investment K are obtained by cumulating the estimated VAR's log growth and inflation deviations; interest rate i comes from the VAR.
- Labor L is calculated structurally using `L_t = Y_t / A1_t`. The user selects whether an A1 shock permanently affects productivity or is an impact-quarter-only change. **L is not an estimated VAR variable.**
- K is the current investment flow (gross fixed capital formation), **not capital stock**.

## Input data

- `BOJ_Master_Dataset.csv` — **already in the user's GitHub repository root**; it must stay there. Contains quarterly real GDP, CPI and rate proxy.
- `data/esri_investment_quarterly.csv` — included in this update, extracted **without changing the source numbers** from the provided ESRI real seasonally adjusted national accounts CSV, column 27, `Gross Fixed Capital Formation`, in 2020 chained-price billions of yen, annualized levels, 1994Q1–2026Q3.

Dates are normalized to quarter starts and joined on overlapping observations. No interpolation.
The master file is read at Streamlit startup; coefficients are fitted locally in the app and cached for the session. This avoids relying on a separately uploaded coefficient JSON. The script `analysis/var_analysis.py` separately exports fitted coefficients, diagnostics and the four-variable identified monetary IRF.

## Run and deploy

```bash
python -m pip install -r requirements.txt
python analysis/var_analysis.py --master BOJ_Master_Dataset.csv --esri data/esri_investment_quarterly.csv
python -m streamlit run app.py
```

To deploy, upload the changed root `.py` files and `data/esri_investment_quarterly.csv` to the corresponding GitHub paths. **Do not overwrite or delete the existing `BOJ_Master_Dataset.csv`.** The current deployed site should continue using `main / app.py`.

## Dynamics and policy scenarios

- VAR lag order is selected by BIC among **stable** reduced-form VAR(p) fits, p=1..4. The resulting 4×4 lag coefficient matrices determine adjustment; **no 0.80 persistence assumption** remains.
- External shock mapping: the IS–LM comparative-static differences in output, price, investment and nominal rate are treated as **time-zero deviations** in the transformed VAR variables. This mapping is a modeling assumption, **not structural shock identification**.
- No additional policy: initial mapped state then no further unexpected innovations. VAR rate can move endogenously.
- Monetary intervention: a hypothetical inflation-targeting feedback rule adds Cholesky-identified rate innovations over time (10/25/40bp per one percentage point of annual inflation gap; capped at 25bp cumulative absolute action). Monetary policy is not assumed to fix inflation exactly at its target.
- Fiscal intervention: change G in the structural model, recompute the impact equilibrium and feed the altered **initial condition** into the same estimated VAR. This is *not* an empirically identified fiscal-policy IRF.
- The 2% baseline annual CPI inflation is assumed for the feedback rule; quarterly CPI growth responses are summed across up to four quarters to approximate the annual deviation.
- A stable VAR in differences does not necessarily imply GDP level or price level deviations return to zero. Report long horizons as conditional cumulative responses, not permanent equilibrium predictions.

## Identification and caveats

The rate is ordered last in Cholesky identification: output growth, inflation, investment growth, rate. A monetary innovation has no contemporaneous effects on the first three transformed variables. Different ordering changes the result. The reduced-form VAR's coefficients are estimated, but the structural shock-to-initial-state bridge, monetary reaction function and fiscal response mapping are scenario assumptions. No claim of causally identified fiscal, productivity or other structural shocks is made. Inflation targets are annual CPI; the empirical VAR uses quarterly CPI inflation. The IS–LM baseline remains a demonstration calibration awaiting group input.

## Interface notes

- `theme.py` holds the visual themes (`THEME = "classic"` is the default; `"purple"` is the Western Purple palette kept on the side; for purple also copy `.streamlit/config_purple.toml` over `.streamlit/config.toml`).
- The IS–LM and Phillips-curve charts open in pan mode (scroll wheel zooms; the toolbar has box-zoom and reset), and hover boxes use larger, higher-contrast text.
- Scenario Results on the IS–LM page groups all six key figures under the charts; the Home page is a short description, navigation cards and a baseline summary.

## Tests

```bash
python test_model.py
python test_fitted_var.py
python test_policy_simulation.py
python validate_model.py      # independent validation; see VALIDATION.md for manual checks
```

`test_fitted_var.py` includes a synthetic quarterly dataset to test the fitting pipeline without inventing Japan estimates. To verify the real Japan VAR estimates, run the analysis script with the repository's master file and review the `var_output/diagnostics.txt` report.
