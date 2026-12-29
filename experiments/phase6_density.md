# More objects and three heights

**Script:** `phase6_density.py`  
**Status:** **Valid.**

## Question

Is the limit the signal or the filter?

## Set-up and parameters

- Outbound flight records one breadcrumb per second; the drone retraces them home with a 600-particle filter.
- Random surface objects, 300 per 1 km square at density 1: steel structures, reinforced concrete, vehicles, iron-rich rock, magnets, DC cables and non-magnetic controls. Object strengths are our estimates, not measurements.
- Earth field removed; `mag` compares magnitude only, `vec` compares all three components.
- Perfect calibration, no wind, no motor interference, constant height.
- Success: within 50 m of home.
- 1 km, ideal sensor, `vec`, tuned filter, object density ×1, 2, 3, 200 seeds (2000-2199).

## Results

Dead reckoning: 70.7 / 169.8, 31%.

| Height | ×1 | ×2 | ×3 |
|---|---|---|---|
| 10 m | 135 / 1,704, 22% | 132 / 1,877, 24% | 71 / 1,795, 38% |
| 20 m | 59 / 247, 42% | 50 / 213, 50% | 47 / 192, 52% |
| 30 m | 53 / 204, 48% | 46 / 207, 56% | 41 / 141, 58% |

(median / 95th in m, success)

## Evaluation

- More objects help but level off below 60%, so both signal and filter limit accuracy.
- 30 m with ×3 objects beats dead reckoning on all three measures.
- Settings were tuned at 30 m and density 1. Differences of a few points are noise.

## Next step we took

Improved the matching itself (`phase6_sequence.md`).