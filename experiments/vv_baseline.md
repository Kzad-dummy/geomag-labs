# Gradient method against baselines, fair stopping rule

**Script:** `vv_baseline.py`
**Status:** **Valid for the tactical IMU.** Replaces the old baseline table in `vv_attitude.md`.

## Question
With a fair stopping rule, does gradient homing beat dead reckoning?

## Set-up and parameters
- 500 m outbound, known gradient map, default gradient, perfect calibration, 200 flights.
- Arrival: estimate within 10 m of home, no hold.
- Tactical (placeholder values) and consumer IMU.

## Results
| IMU | Method | Median (m) | 95th (m) | Within 50 m | Timed out |
|---|---|---|---|---|---|
| Tactical | Dead reckoning | 64.8 | 160.1 | 32% | 0% |
| Tactical | Heading aided | 63.0 | 157.8 | 32% | 0% |
| Tactical | Gradient homing | 87.3 | 230.4 | 32% | 0% |
| Consumer | Dead reckoning | 5,247 | 6,095 | 0% | 94% |
| Consumer | Heading aided | 5,243 | 6,086 | 0% | 95% |
| Consumer | Gradient homing | 5,014 | 6,069 | 0% | 79% |

## Evaluation
- Gradient homing does **not** beat dead reckoning: same success rate, worse median and worst cases.
- The earlier 20-trial recheck suggested better worst cases. With 200 flights that did not hold.
- Consumer-IMU distances mostly reflect flights that timed out, so read them only as failure.

## Next step we took
The design moved to breadcrumbs and optical flow.