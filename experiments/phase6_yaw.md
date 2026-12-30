# Does turning round matter?

**Script:** `phase6_yaw.py`  
**Status:** **Valid as a what-if.** Our 200-flight run (seeds 4000-4199). Flow error sizes are assumed.

## Question

Does body-fixed flow error cancel only because the drone turns to face home?

## Set-up and parameters

- Outbound flight records one breadcrumb per second; the drone retraces them home with a 600-particle filter.
- Random surface objects, 300 per 1 km square at density 1: steel structures, reinforced concrete, vehicles, iron-rich rock, magnets, DC cables and non-magnetic controls. Object strengths are our estimates, not measurements.
- Earth field removed; `mag` compares magnitude only, `vec` compares all three components.
- Perfect calibration, no wind, no motor interference, constant height.
- Success: within 50 m of home.
- 1 km, 30 m, ideal sensor, `vec`, body-fixed flow error as in `phase6_flow.md`.
- Return either turning to face the direction of travel, or keeping the outbound heading.

## Results

| Return | Method | Median | 95th | Success |
|---|---|---|---|---|
| Turns round | Flow only | 5.2 m | 8.7 m | 100% |
| Turns round | Flow + breadcrumbs | 3.6 m | 8.1 m | 100% |
| Keeps heading | Flow only | 61.6 m | 117.6 m | 34% |
| Keeps heading | Flow + breadcrumbs | 53.5 m | 141.1 m | 45% |

## Evaluation

- Supports the explanation: turning round makes a constant body-fixed error largely cancel on a retraced path.
- Design rule: fly home nose-first.
- Real flow errors may not be constant; this needs measuring.

## Next step we took

Next: test leftover magnetometer calibration error, which turning round may make worse, and measure a real flow sensor on an out-and-back line.