# BOJ Macroeconomic Policy Simulator

## Overview

A white-and-navy Streamlit dashboard with a Home/Overview page, a structural IS–LM and Price-Level PC page, and a Policy Response & Dynamic Simulation page. The core model and its calibration are kept separate from the interface. There is no AI integration, Taylor rule, or About section.

## File layout

- `app.py` — Streamlit interface and Plotly visualization
- `model.py` — structural equilibrium equations and numerical solver
- `config.py` — loads the 2026 Q1 Japan baseline via `calibrate_boj.py` and `BOJ_Master_Dataset.csv`
- `policy_simulation.py` — hybrid structural/empirical policy scenarios
- `var_io.py` — empirical VAR CSV validation and import
- `data/irf_results.csv` — monetary-policy VAR impulse responses (analysis/var_analysis.py)
- `.streamlit/config.toml` — approved app palette
- `test_model.py`, `test_policy_simulation.py` — numerical tests
- `requirements.txt` — runtime dependencies

## Run locally

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Deploy

Deploy the repository's `main` branch on Streamlit Community Cloud with `app.py` as the entry point. Commit the `.streamlit/` folder to keep the theme, and make sure `BOJ_Master_Dataset.csv`, `sources/` and `data/` are included. An already-deployed app should redeploy after you commit changes.

## Japan calibration

The default baseline is calibrated to 2026 Q1 Japanese data (rates are quarterly); see `CALIBRATION.md` and `JAPAN.md`. The discount factor β (0.9975), η, μ and available hours are model assumptions, not estimates.

Shock sliders: `A1`, `A2`, `M^S` and `G` are relative percentage changes; expected inflation `πᵉ` is a change in percentage points; the discount factor `β` is set directly as a level (baseline 0.9975), not as a percentage. In the dynamic simulation, a β shock fades back toward its baseline level, while the other shocks fade toward zero.

## VAR data

`data/irf_results.csv` holds the monetary-policy impulse responses, with columns:

```text
shock,horizon,variable,response,lower,upper
```

One row per shock x horizon x response variable. It is produced by `analysis/var_analysis.py` from `BOJ_Master_Dataset.csv`. Confidence bounds and response units correspond to that identified VAR specification.

## Chart interpretation

The IS–LM plot holds each respective scenario's equilibrium price fixed when displaying its LM curve; the price-level plot holds each scenario's investment/interest rate conditions fixed. The *equilibrium points themselves* are computed jointly from the structural model. The current model combines a course-based optimizing IS with an extended partially-sticky-price rule; this is a calibrated teaching model, not a fully estimated Japan DSGE.


## Theme

`app.py` includes built-in navy/blue CSS fallbacks so the theme stays stable even if the hidden `.streamlit/` folder is not uploaded. `.streamlit/config.toml` is still recommended.

## Policy Response & Dynamic Simulation (integrated scenario page)

Use the **Main Model — IS–LM** sidebar to set the six structural economic
shocks. Navigate to **Policy Response & Dynamic Simulation** to compare five
variables, **Output (Y), Price Level (P), Labor (L), Investment (K), and
Nominal Interest Rate (i)**, over the available quarterly horizon (currently
12 quarters). Select no additional policy, a monetary policy aimed at an
annual CPI inflation target (default 2%), or a discretionary government
spending change. There is no implementation-delay input or manual interest
rate adjustment input. Download each two-scenario comparison as CSV.

### Important empirical limitation

This repo contains only the **three-variable reduced-form/Cholesky monetary
policy IRF CSV**, not the source estimation workbook, estimated VAR coefficient
matrices or a fiscal-shock identification. The five-variable output is therefore
**an illustrative hybrid simulation, not five estimated VAR impulse responses**:

- Baseline without additional intervention: repeatedly solve structural
  comparative-static equilibria after assuming the economic shock decays by
  a factor of **0.80 per quarter**. This persistence is a scenario assumption,
  **not empirically estimated**.
- Monetary response: infer price-level responses by cumulating the supplied
  quarterly-inflation IRFs and add the supplied GDP-level and policy-rate IRFs.
  A **hypothetical** annual inflation-feedback rule generates policy innovations
  using Gradual / Standard / Strong coefficients of **10 / 25 / 40 bp per 1pp
  annual inflation gap**, with an absolute **25bp total-policy-innovation cap**
  to avoid extreme extrapolation. The starting baseline assumes 2% annual CPI
  inflation. These are **not** calibrated BOJ reaction-function parameters.
- Labor is computed from the structural Y/A1 production identity and Investment
  (K) from the investment condition conditional on the chosen interest path.
  These are **derived**, not empirically estimated labor and investment IRFs.
- Fiscal response: re-solve the static structural model with a persistent
  government-spending change. **Not** a fiscal VAR impulse response.
- The baseline is calibrated to 2026 Q1 data, but the simulated paths are scenarios, not forecasts of Japan.

Do not describe these plots as estimated causal effects, or as VAR estimates
under a literal no-policy-response restriction. No additional policy innovations
is different from holding the interest rate constant.

Run `python test_model.py` and `python test_policy_simulation.py` before deploy.
For a fully estimated integrated empirical scenario, provide the original
`BOJ_Master_Dataset.xlsx`, export VAR coefficient matrices and identify fiscal
shocks using additional fiscal-spending data/assumptions.
