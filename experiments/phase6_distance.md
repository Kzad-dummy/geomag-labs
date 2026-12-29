# 1 km and 2 km flights

**Script:** `phase6_distance.py`  
**Status:** **Superseded by later filter versions**, kept as the starting point.

## Question

Do breadcrumbs help once dead reckoning starts to fail?

## Set-up and parameters

- Outbound flight records one breadcrumb per second; the drone retraces them home with a 600-particle filter.
- Random surface objects, 300 per 1 km square at density 1: steel structures, reinforced concrete, vehicles, iron-rich rock, magnets, DC cables and non-magnetic controls. Object strengths are our estimates, not measurements.
- Earth field removed; `mag` compares magnitude only, `vec` compares all three components.
- Perfect calibration, no wind, no motor interference, constant height.
- Success: within 50 m of home.
- 30 m, ideal sensor, tactical IMU, 100 trials.

## Results

| Distance | Method | Median | 95th | Success |
|---|---|---|---|---|
| 1 km | Dead reckoning | 75.6 | 170.6 | 26% |
| 1 km | mag | 68.7 | 246.0 | 38% |
| 1 km | vec | 55.6 | 194.0 | 45% |
| 2 km | Dead reckoning | 512.8 | 2,872 | 0% |
| 2 km | mag | 644.3 | 3,416 | 2% |
| 2 km | vec | 934.1 | 3,623 | 3% |

## Evaluation

- Breadcrumbs start to help at 1 km and fail at 2 km.
- The filter was changed afterwards, so rerunning this script now gives different numbers.

## Next step we took

Tuned the filter at 1 km (`phase6_tune.md`).