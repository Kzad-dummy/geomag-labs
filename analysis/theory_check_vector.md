# Simulation against the analytic bound

**Script:** `theory_check_vector.py`  
**Status:** **Valid.** Run by us; agrees with theory.

## Question

Do the simulated magnetometer noise and field gradient give the position error that theory predicts?

## Set-up and parameters

- One noisy reading at home and one on return, with a static least-squares position fix from the three field components.
- Earth field from WMM for Puchong (3.0° N, 101.6° E, 50 m, 2026.96).
- Noise per axis: 190, 190, 450 nT (BMM350-class).
- Gradient: the default, scaled by 1, 3, 10 and 30 (about 310 nT/km in the worst direction at scale 1).
- 20,000 trials per level. The script lives in `analysis/`, not `experiments/`.

## Results

| Scale | Simulated CEP50 (m) | Theory (m) | Ratio |
|---|---|---|---|
| 1 | 856 | 855 | 1.002 |
| 3 | 287 | 285 | 1.008 |
| 10 | 86 | 85 | 1.003 |
| 30 | 28 | 29 | 0.992 |

## Evaluation

- Ratios within 1% show the sensor model and field model are consistent with the bound.
- This checks the simulation's correctness only. It does not show that the drone can get home.
- A first version used intensity and inclination alone. With our default gradient those two cannot fix both horizontal directions, while our navigator uses all three components, so we use the three-component bound.

## Next step we took

Added a perfect-attitude switch to separate attitude error from magnetometer error (`vv_attitude.md`).