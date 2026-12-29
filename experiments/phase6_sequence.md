# Denser breadcrumbs and sequence matching

**Script:** `phase6_sequence.py`  
**Status:** **Valid.**

## Question

Does matching a stretch of readings beat matching one at a time?

## Set-up and parameters

- Outbound flight records one breadcrumb per second; the drone retraces them home with a 600-particle filter.
- Random surface objects, 300 per 1 km square at density 1: steel structures, reinforced concrete, vehicles, iron-rich rock, magnets, DC cables and non-magnetic controls. Object strengths are our estimates, not measurements.
- Earth field removed; `mag` compares magnitude only, `vec` compares all three components.
- Perfect calibration, no wind, no motor interference, constant height.
- Success: within 50 m of home.
- 1 km, ideal sensor, `vec`, 200 seeds (3000-3199).
- New matching: breadcrumb every 2 m, last 20 s of readings compared.

## Results

| Case | Median | 95th | Success |
|---|---|---|---|
| Dead reckoning | 68.3 | 145.5 | 32% |
| 10 m old | 169.7 | 1,887 | 15% |
| 10 m sequence | 91.8 | 1,077 | 28% |
| 30 m old | 49.1 | 205.6 | 52% |
| 30 m sequence | 50.3 | 176.9 | 50% |

## Evaluation

- Large gain at 10 m, though still no better than dead reckoning.
- No real difference at 30 m. We stopped tuning the filter here.

## Next step we took

Added a second sensor, optical flow (`phase6_flow.md`).