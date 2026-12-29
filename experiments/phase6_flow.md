# Adding optical flow

**Script:** `phase6_flow.py`  
**Status:** **Valid as a what-if.** Flow error sizes are assumed.

## Question

What could a downward ground-speed camera add?

## Set-up and parameters

- Outbound flight records one breadcrumb per second; the drone retraces them home with a 600-particle filter.
- Random surface objects, 300 per 1 km square at density 1: steel structures, reinforced concrete, vehicles, iron-rich rock, magnets, DC cables and non-magnetic controls. Object strengths are our estimates, not measurements.
- Earth field removed; `mag` compares magnitude only, `vec` compares all three components.
- Perfect calibration, no wind, no motor interference, constant height.
- Success: within 50 m of home.
- 30 m, ideal sensor, `vec`, 200 seeds (4000-4199), 1 and 2 km.
- Flow error: 5% scale, 0.5 m/s white noise, constant bias (0.2 m/s spread per axis) fixed to the drone (`body`) or to north/east (`world`).
- Velocity comes from flow and heading from the gyroscope; the accelerometer no longer affects position.
- No dropouts, delay, lighting or height error.

## Results

| Distance, error | Flow only: median, success | Flow + breadcrumbs |
|---|---|---|
| 1 km body | 5.2 m, 100% | 3.6 m, 100% |
| 1 km world | 64.2 m, 34% | 55.7 m, 45% |
| 2 km body | 5.6 m, 100% | 4.6 m, 100% |
| 2 km world | 125.0 m, 12% | 126.4 m, 14% |

## Evaluation

- The result depends on the kind of flow error.
- With `world` error, flow is not better than breadcrumbs alone.
- The 100% must not be quoted without the condition in `phase6_yaw.md`.

## Next step we took

Tested why body-fixed error does so well (`phase6_yaw.md`).