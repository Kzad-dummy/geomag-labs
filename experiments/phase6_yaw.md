# Does turning round matter?

**Script:** `phase6_yaw.py`  
**Status:** **Preliminary.** 30 flights run by Claude; our 200-flight run is pending.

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

| Return | Flow only: median, success | Flow + breadcrumbs |
|---|---|---|
| Turns round | 5.2 m, 100% | 3.4 m, 100% |
| Keeps heading | 51.9 m, 47% | 39.9 m, 53% |

## Evaluation

- Supports the explanation: turning round makes a constant body-fixed error largely cancel on a retraced path.
- Design rule: fly home nose-first.
- Real flow errors may not be constant; this needs measuring.

## Next step we took

Run the 200-flight version, then measure a real flow sensor on an out-and-back line.