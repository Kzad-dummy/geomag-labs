# Can the drone learn the gradient from its own survey square?

**Script:** `vv_survey.py`
**Status:** **Run, but confounded by the old stopping rule.** The failure to home stands; large error figures should not be quoted.

## Question

Without a known map, can the drone estimate the gradient from a survey square well enough to home?

## Set-up and parameters

- Tactical IMU (placeholder values), perfect calibration, 500 m outbound, 200 trials, 4 workers.
- Survey-fit map mode with the normal significance test and confidence gate.
- Default gradient at scale 3 and 1; square widths 40, 100 and 200 m.

## Results

| Scale | Width (m) | Median (m) | 95th (m) | Used magnetics |
|---|---|---|---|---|
| 3 | 40 | 1,330 | 3,713 | 0% |
| 3 | 100 | 59 | 5,306 | 70% |
| 3 | 200 | 5,304 | 6,216 | 32% |
| 1 | 40 | 1,330 | 3,713 | 0% |
| 1 | 100 | 3,152 | 5,325 | 0% |
| 1 | 200 | 5,381 | 6,216 | 9.5% |

## Evaluation

- A 40 m square never gave a usable gradient estimate.
- A 100 m square at scale 3 often worked (59 m median), but the worst cases were kilometres off.
- A 200 m square was worse. A likely reason is that the longer survey adds drift, both to the positions used for the fit and to the flight.
- The kilometre errors are probably inflated by the stopping rule described in `vv_attitude.md`. We did not record timeouts, so this is not confirmed.

## Next step we took

Moved to breadcrumb maps. Still to do: rerun with a fair stopping rule, and with optical flow to reduce survey drift.