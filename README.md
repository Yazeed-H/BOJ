# BOJ Macroeconomic Policy Simulator — V7

## What changed

The V7 app redesign implements the approved white-and-navy dashboard aesthetic: a centered institutional masthead, navigation sidebar, Home/Overview, structural IS–LM and Price-Level PC, and VAR impulse-response pages. The core model and its calibration interface remain separate from the design. There is no AI integration, Taylor rule, or About section.

## File layout

- `app.py` — Streamlit interface and Plotly visualization (V7)
- `model.py` — structural equilibrium equations and numerical solver
- `config.py` — baseline configuration; replace demonstration values after Member 4 calibration
- `var_io.py` — empirical VAR CSV validation and import
- `data/irf_results.csv` — optional future Member 5 results (not included)
- `.streamlit/config.toml` — approved app palette
- `test_model.py` — numerical tests
- `requirements.txt` — runtime dependencies

## Run locally

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Deploy to existing GitHub repository

Open the **contents** of `BOJ_Simulator_V7` on your computer and upload the files into the **root** of your existing `BOJ` repository. Do not upload an enclosing `BOJ_Simulator_V7` folder. Also upload `.streamlit/config.toml` into the GitHub `.streamlit/` directory to preserve the theme. Replace `app.py`, `model.py`, `config.py`, `var_io.py`, `requirements.txt`, `README.md`, `test_model.py`.

An already-deployed Streamlit Community Cloud app pointed at `main / app.py` should redeploy after committing changes.

## Japan calibration

The present default baseline is an internally consistent **demonstration** scenario, not Japanese macroeconomic estimates. Member 4 should adjust `get_baseline()` in `config.py` after the parameter definition, frequency, units and equilibrium checks are resolved. The six shock sliders are defined as relative percentage changes for `A1`, `A2`, `M^S`, `G`, `beta`; expected inflation uses percentage points.

## VAR data

Member 5 can export a CSV with columns:

```text
shock,horizon,variable,response,lower,upper
```

One row per shock x horizon x response variable. Place it at `data/irf_results.csv` or upload it in the VAR page. Confidence bounds and response units must correspond to Member 5's identified VAR specification. No fake Japanese IRFs are included. The layout and charts automatically populate from the real file.

## Chart interpretation

The IS–LM plot holds each respective scenario's equilibrium price fixed when displaying its LM curve; the price-level plot holds each scenario's investment/interest rate conditions fixed. The *equilibrium points themselves* are computed jointly from the structural model. The current model combines a course-based optimizing IS with an extended partially-sticky-price rule; this is a calibrated teaching model, not a fully estimated Japan DSGE.


## V7.1 theme compatibility
V7.1 adds built-in navy/blue CSS fallbacks to `app.py` so that theme color is stable even if the `.streamlit/` hidden folder is not uploaded. The `.streamlit/config.toml` file remains recommended.
