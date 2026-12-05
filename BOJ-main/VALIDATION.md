# How to validate the model yourself

## 1. One command (automatic)

```
python validate_model.py
```

Prints PASS / WARN / FAIL for about 40 checks: baseline equations, an independent re-solve of the raw equations,
comparative statics against theory, theory limits (money neutrality, sticky vs flexible prices), slider sweeps,
the policy page, and the impulse-response data. WARN means "works as coded, but look at this".

## 2. In the app (no code)

On **Main Model — IS–LM**, change ONE slider at a time and compare with this table.

| Slider (increase)       | Output Y | Interest i | Price P | Investment K |
|-------------------------|----------|------------|---------|--------------|
| Current productivity A₁ | up       | down       | down    | up           |
| Future productivity A₂  | up       | up         | up      | up           |
| Money supply            | up       | down       | up      | up           |
| Government spending     | up       | up         | **down**| down         |
| Expected inflation πᵉ   | up       | up         | up      | up           |
| Discount factor β (up)  | down     | down       | down    | (see note)   |

Reset (button) → every Δ in Scenario Results should be exactly 0.
Note: in the IS–LM chart the IS curve slopes down, the LM curve slopes up, and the price curve slopes up.
Spending lowering prices is a property of this model (it crowds out consumption, which lowers marginal cost).

## 3. By hand: check the baseline with a calculator

Open the **Baseline parameters** panel (sidebar). Baseline values (2026 Q1):
β = 0.9975, a₂ = 1.98627, G = 0.252868, πᵉ = 0.0059467, λ = 1.001815, χ = 4.61139, a₁ = 3.68192, μ = 0.65, η = 7, Y = 1, P = 1, M = 1

1. **IS curve** at Y = 1:  i = πᵉ − 1 + √( a₂²(2+β) / (16 β (Y − G)) )
   = 0.0059467 − 1 + √( 3.94524 × 2.9975 / (16 × 0.9975 × 0.747132) ) = **0.001815**
2. **LM curve:**  i = λ P Y / M − 1 = 1.001815 × 1 × 1 / 1 − 1 = **0.001815**   (same number, so IS and LM cross at Y = 1)
3. **Price setting:** marginal cost mc = χ c₁ / (a₁ − Y) = 4.61139 × 0.498503 / (3.68192 − 1) = 0.857143.
   Denominator = 1 − (1−μ) η/(η−1) × mc = 1 − 0.35 × 1.16667 × 0.857143 = 0.65, so P = μ P_sticky / 0.65 = **1**
4. **Goods market:** c₁ + K + G = 0.498503 + 0.248628 + 0.252868 = **1.000000**
5. **Euler:** c₂ / c₁ = 0.495202 / 0.498503 = 0.993378 and β(1 + r) = 0.9975 × (1 − 0.004132) = **0.993378**
6. **Data link:** BOJ_Master_Dataset.csv, row 2026/1/1: policy rate proxy 0.728% per year.
   (1.00728)^(1/4) − 1 = **0.001815** per quarter, the model's baseline i. This is a QUARTERLY rate.

The same arithmetic works in Excel. To re-solve a shocked scenario independently: apply the shock to the
parameter (e.g. G × 1.05), put Y in one cell, compute i from the IS formula and from the LM formula
(LM needs P from step 3, which needs c₁ = Y − K − G with K = a₂²/(16(1+i−πᵉ)²)), and use **Goal Seek** to set
"IS i − LM i" to 0 by changing Y. The answer should match the app's Y to 4 decimals.

## 4. Check the policy page (four-variable VAR)

The policy page estimates a VAR(2) in the app from `BOJ_Master_Dataset.csv` and `data/esri_investment_quarterly.csv`.

1. On **Main Model — IS–LM** set only **Future productivity A₂ = +5%** (output rises about 1.9% on impact).
2. Open **Policy Response & Dynamic Simulation**, choose "No additional policy intervention" and horizon 20.
3. Sanity rule: after a modest shock the path should stay the same order of magnitude as the impact effect.
   Today the output line falls to about **−40% by quarter 12**, which is not credible. Try A₁ +5% (investment about +100% by quarter 20) as a second case.
4. Rerun `python validate_model.py`; section 7 prints the table of these paths and section 8 checks the fitted VAR
   (stability, early GDP rise after a rate hike, size of the 12-quarter response).
5. To inspect the estimates yourself: `python analysis/var_analysis.py` writes diagnostics and impulse responses to `var_output/`.
