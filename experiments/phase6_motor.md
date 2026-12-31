# Magnetic offset that follows motor current

**Script:** `phase6_motor.py`
**Status:** **Valid as a what-if.** The size of the motor effect is assumed, not measured.

## Question

A spin measures the offset at hover, but motors draw more in forward flight. Is one spin still enough?

## Set-up and parameters

- 1 km, 30 m, ideal sensor, 3-axis breadcrumbs, tactical IMU (placeholder), turning round, body-fixed flow error, 100 flights (seeds 6000-6099).
- Offset at hover: 50, 200, 1,000 nT, proportional to current.
- Relative current: 1 + 0.3 (speed/8)^2, plus 10% gusty variation.
- Corrections: none; one spin; spin plus a current sensor (3% gain error, 2% noise).

## Results

Flow only: 5.5 m, 100%. No motor offset: 3.7 m, 99%.

Median / 95th (m), success within 50 m.

| Offset | None | Spin | Spin + current sensor |
|---|---|---|---|
| 50 nT | 8.3 / 177, 80% | 4.0 / 10.6, 100% | 3.6 / 8.2, 100% |
| 200 nT | 182 / 206, 15% | 6.7 / 17.2, 96% | 4.2 / 9.7, 100% |
| 1,000 nT | 183 / 214, 7% | 9.2 / 187, 77% | 4.6 / 10.4, 100% |

## Evaluation

- With no correction, breadcrumbs are much worse than flow alone from 200 nT.
- A spin is enough for small offsets, but leaves large failures at 1,000 nT.
- Adding a current sensor restored performance at every size.
- This assumes the magnetic field is exactly proportional to current.

## Next step we took

Design rule: spin at the turnaround and scale the correction by measured current. Next: all problems at once (`phase6_combined.py`).