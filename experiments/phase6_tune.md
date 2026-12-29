# Filter tuning at 1 km

**Script:** `phase6_tune.py`  
**Status:** **Valid.** Final figures come from flights not used for tuning.

## Question

Can better filter settings raise success towards 80% (our working goal)?

## Set-up and parameters

- Outbound flight records one breadcrumb per second; the drone retraces them home with a 600-particle filter.
- Random surface objects, 300 per 1 km square at density 1: steel structures, reinforced concrete, vehicles, iron-rich rock, magnets, DC cables and non-magnetic controls. Object strengths are our estimates, not measurements.
- Earth field removed; `mag` compares magnitude only, `vec` compares all three components.
- Perfect calibration, no wind, no motor interference, constant height.
- Success: within 50 m of home.
- 1 km, 30 m, ideal sensor, `vec`.
- 12 settings (motion noise ×1, 2, 4, 8; match selectivity `conf` 1.0, 0.7, 0.4), seeds 0-99. Tested on seeds 1000-1199.
- Also fixed a flaw: particle weights now carry over until resampling.

## Results

| Fresh seeds | Median | 95th | Success |
|---|---|---|---|
| Dead reckoning | 71.8 | 154.9 | 28% |
| Original settings | 103.0 | 1,690 | 28% |
| Tuned (noise ×2, conf 0.4) | 54.5 | 176.0 | 46% |

## Evaluation

- Using only distinctive matches removed most large failures.
- Success rose from 28% to 46%, well short of 80%. Worst cases stay slightly worse than dead reckoning.

## Next step we took

Tested whether a stronger signal would help (`phase6_density.md`).