# Breadcrumbs from surface objects, 500 m

**Script:** `phase6_breadcrumbs.py`  
**Status:** **Valid** for the filter version at the time.

## Question

Can breadcrumbs from surface objects help the drone retrace its path?

## Set-up and parameters

- Outbound flight records one breadcrumb per second; the drone retraces them home with a 600-particle filter.
- Random surface objects, 300 per 1 km square at density 1: steel structures, reinforced concrete, vehicles, iron-rich rock, magnets, DC cables and non-magnetic controls. Object strengths are our estimates, not measurements.
- Earth field removed; `mag` compares magnitude only, `vec` compares all three components.
- Perfect calibration, no wind, no motor interference, constant height.
- Success: within 50 m of home.
- Tactical IMU, 500 m, 100 trials. `good` = BMM350-class (190/450 nT noise), `ideal` = RM3100-class (15 nT).

## Results

Median / 95th (m), success. Dead reckoning: 13.5 / 24.8, 100%.

| Height | good mag | good vec | ideal mag | ideal vec |
|---|---|---|---|---|
| 10 m | 13.5 / 25.6, 100% | 11.7 / 25.6, 100% | 28.9 / 93.3, 74% | 19.5 / 74.1, 80% |
| 20 m | 13.5 / 24.8, 100% | 12.6 / 25.6, 100% | 11.0 / 46.0, 96% | 8.4 / 39.2, 97% |
| 30 m | 13.5 / 24.8, 100% | 13.5 / 24.8, 100% | 10.6 / 32.0, 99% | 7.6 / 28.8, 100% |

By object type (20 m, ideal, magnitude): ferrous 11.6 m, rock and magnet 13.5 m, cables 9.7 m, non-magnetic 13.5 m (same as dead reckoning).

## Evaluation

- Dead reckoning alone meets the target at 500 m, so there is little to improve.
- 30 m `vec` gave the best median; 10 m was worse than using no magnetics.
- The non-magnetic control matches dead reckoning, as it should.

## Next step we took

Flew further, where dead reckoning drifts more (`phase6_distance.md`).