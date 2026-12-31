# All modelled problems together

**Script:** `phase6_combined.py`
**Status:** **Valid as a what-if.** All error sizes are assumed.

## Question
Does the design hold up with flow error, magnetic offset and motor current at once, and how much north/east flow error can it tolerate?

## Set-up and parameters
- 1 km, 30 m, 3-axis breadcrumbs, tactical IMU (placeholder), 200 flights (seeds 7000-7199).
- Body-fixed flow bias (0.2 m/s spread) plus north/east bias of 0, 0.05, 0.1, 0.2 m/s spread.
- 200 nT offset that follows motor current; corrected by spin and current sensor; fly home nose-first.
- `good` = BMM350-class, `ideal` = RM3100-class magnetometer.
- Not modelled: wind, soft iron, dropouts, delay.

## Results
Median / 95th (m), success within 50 m.

| North/east error | Flow only | + breadcrumbs, good | + breadcrumbs, ideal |
|---|---|---|---|
| 0 | 5.5 / 9.2, 100% | 5.5 / 9.2, 100% | 3.7 / 9.8, 100% |
| 0.05 | 15.0 / 34.4, 100% | 15.0 / 34.4, 100% | 12.5 / 28.9, 100% |
| 0.10 | 28.5 / 64.0, 84% | 28.5 / 64.0, 84% | 23.1 / 67.2, 88% |
| 0.20 | 56.9 / 130.3, 40% | 56.9 / 130.3, 40% | 53.0 / 144.3, 47% |

## Evaluation
- The design meets 80% success up to about 0.1 m/s of non-cancelling flow error.
- With the good-grade magnetometer the results equal flow only, so breadcrumbs contributed nothing.
- With the ideal magnetometer breadcrumbs help a little.

## Next step we took
Measure the real flow sensor's non-cancelling error against the 0.1 m/s limit.