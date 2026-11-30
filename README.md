# BOJ Macroeconomic Policy Simulator — V6

Two-page academic Streamlit project:

1. **Main Model — IS–LM:** structural, course-based two-period investment and Euler conditions, goods- and money-market clearing, current labor productivity, and partially sticky prices. Six independent economic shocks can be tested and compared with an internally consistent baseline.
2. **VAR — Impulse Response Analysis:** display Member 5's empirical IRF results once available, without inventing Japan IRFs.

No Taylor Rule page, no AI integration, no About sections, and no generated shock interpretation.

## Run locally

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On Ryan's Windows/Anaconda environment, run from this unzipped directory:

```powershell
& "C:\Users\ryan1\anaconda3\python.exe" -m pip install -r requirements.txt
& "C:\Users\ryan1\anaconda3\python.exe" -m streamlit run app.py
```

## Member 4 — Japan calibration

`config.py` currently calls `make_demo_baseline()` in `model.py`. The demonstrator is **not** estimated Japanese data. Replace `get_baseline()` with an internally consistent, validated `Parameters` instance once Japan calibration is complete. Keep the model units consistent; the default demo normalizes prices around 1 and output around 0.7.

For a candidate baseline (Y₀, i₀, P₀), and assumed (β, μ, η, A₁, G, Mˢ, πᵉ), the demonstration uses:

- A₂ = sqrt[16 β (Y₀ − G)(1+i₀−πᵉ)² / (2+β)]
- K₀ = A₂² / [16(1+i₀−πᵉ)²]
- c₁₀ = Y₀−G−K₀
- χ = [(η−1)/η] (A₁−Y₀) / c₁₀, assuming predetermined sticky price Pˢ=P₀
- λ = Mˢ(1+i₀)/(P₀Y₀)

These are baseline **matching identities**, not statistically identified parameters. Validate `0<Y₀/A₁<1`, consumption > 0, positive PC denominator, and model residuals. The parameter β is literature-inspired, while the μ mapping is an explicit approximation rather than an empirically matched Calvo parameter.

## Member 5 — VAR input

Place the estimated results at `data/irf_results.csv`, or upload CSV in the VAR sidebar. Required columns:

```text
shock,horizon,variable,response,lower,upper
```

Each row is a shock × horizon × response variable; supply actual numeric IRF estimates and confidence bounds. Do **not** use the textual CSV schema example on the page as data. Document shock identification, response units, lag length, sample, horizon units and CI method in the report. The website deliberately does not produce synthetic 'Japan results'.

## Notes on underlying model

- `u(c)=ln c`, `v(1−L)=χ ln(1−L)` (utility from leisure), `Y₁=A₁L`, `Y₂=A₂√K/2`, `mD=λY₁/(1+i)`.
- `Y₁=c₁+K+G`, `c₂=Y₂`, `A₂/(4√K)=1+r`, `1/c₁=β(1+r)/c₂`, `r=i−πᵉ`.
- Price-setting: `P=μPˢ/[1−(1−μ)η/(η−1)·χc₁/(A₁−Y₁)]`.
- Kurlat Chapter 14.7 originally presents a PC example with **exogenous** investment; this implementation combines that pricing condition with endogenous investment and fiscal spending. This is an explicitly stated model extension and should be acknowledged in the report.
- `β` shocks may be negative or slightly positive within the sidebar's constrained range. Interest-rate and expected-inflation units in Python are decimals; the displayed interest rate is percent.
- The displayed IS–LM diagrams use the *equilibrium price* for the LM schedule in each scenario; the PC is a conditional cross-section at the scenario interest rate. All equilibrium points are solved jointly from the structural system.
- VAR IRFs are a separate empirical module; they are not guaranteed to converge to a new theoretical IS–LM equilibrium.

## GitHub / Streamlit Cloud

Upload the **contents** of this directory to the root of `ryan15359350604-hue/BOJ` (not the ZIP). Streamlit Cloud entrypoint: `app.py`, branch `main`. When uploading revisions through GitHub, choose to overwrite / commit the corresponding existing files.
