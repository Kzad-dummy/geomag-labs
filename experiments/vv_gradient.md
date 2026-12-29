# How weak can the gradient be?

**Script:** `vv_gradient.py`  
**Status:** **Partly superseded.** Error figures with homing stand as oracle-map results; comparisons with 1,330 m do not.

## Question

What is the smallest magnetic gradient at which gradient homing works?

## Set-up and parameters

- Tactical IMU, perfect calibration, **known gradient map**, 500 m outbound, 200 trials.
- Default gradient scaled by 3, 1, 0.5, 0.25, 0.1 (about 920, 310, 150, 77, 31 nT/km, worst direction).
- Confidence gate `max_sigma_pos_m`: 100, then 300 and 1,000 m.
- Run with 4 workers after a process-pool crash.

## Results

Median / 95th (m), homing fraction:

| Scale | Gate 100 | Gate 300 | Gate 1,000 |
|---|---|---|---|
| 3 | 26 / 77 (100%) | | |
| 1 | 87 / 230 (100%) | | |
| 0.5 | 195 / 2,110 (74%) | 156 / 417 | 156 / 417 |
| 0.25 | 1,330 / 3,713 (0%) | 322 / 648 | 322 / 648 |
| 0.1 | 1,330 / 3,713 (0%) | 1,330 / 3,713 (0%) | 512 / 775 |

## Evaluation

- The 100 m gate, not physics, stopped homing at weak gradients.
- At 31 nT/km the median (512 m) is as large as the 500 m outbound leg, so it is not useful.
- **SUPERSEDED:** the 1,330 m fallback is inflated by the stopping rule described in `vv_attitude.md`. Percentage reductions against it are invalid.
- Earth's smooth field changes by only a few nT/km, so these gradients need strong local sources.

## Next step we took

Turned to fields from surface objects, with the drone recording its own map (`phase6_breadcrumbs.md`).