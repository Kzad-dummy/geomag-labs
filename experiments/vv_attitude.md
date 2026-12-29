# Attitude error, IMU grade and baselines

**Script:** `vv_attitude.py`  
**Status:** **Partly superseded.** The baseline comparison was wrong (see below).

## Question

How much error comes from attitude drift, and does magnetic homing beat dead reckoning?

## Set-up and parameters

- 500 m outbound, known (oracle) gradient map, perfect calibration, default gradient.
- IMU: consumer (BMI088-class) or tactical. The tactical values in the code are marked **placeholder**.
- Methods: dead reckoning (`imu_only`), `heading_aided`, `geomag_a`.
- We fixed a bug first: the gradient significance test ran even with a known map, so homing never started.

## Results

Median error, 20 trials:

| IMU | Perfect attitude | Real attitude |
|---|---|---|
| Consumer | 29.7 m | 5,203 m |
| Tactical | 27.5 m | 74.7 m |

**SUPERSEDED baseline table** (median / 95th, m; trial count was probably 20):

| IMU | Dead reckoning | Heading aided | Magnetic |
|---|---|---|---|
| Consumer | 5,268 / 6,119 | 5,263 / 6,113 | 5,203 / 5,901 |
| Tactical | 1,506 / 3,935 | 1,518 / 3,914 | 75 / 198 |

**Why it is wrong:** a flight only counted as home if the estimate stayed within 1 m for 5 s. Dead reckoning usually missed this, kept flying until the 725 s timeout and drifted much further. The "95% better" claim came from this and must not be quoted.

Recheck with a 10 m tolerance and no hold (tactical, 20 trials, run by Claude):

| Method | Median | 95th |
|---|---|---|
| Dead reckoning | 63 m | 374 m |
| Magnetic | 88 m | 229 m |

## Evaluation

- Attitude drift matters a great deal for the gradient method.
- With fair stopping, the gradient method improves the worst cases but not the median.
- The consumer and perfect-attitude figures used the old stopping rule and have not been rechecked.
- **Still to do:** make the fair stopping rule permanent and rerun with 200 trials.

## Next step we took

Swept gradient strength (`vv_gradient.md`), then built a test with its own stopping rule (`phase6_breadcrumbs.md`).