# Leftover magnetometer offset

**Script:** `phase6_offset.py`
**Status:** **Valid for a constant offset.** The spin results are a best case.

## Question

Turning round cancels body-fixed flow error. Does it also break the breadcrumbs if the magnetometer has a leftover offset?

## Set-up and parameters

- 1 km, 30 m, ideal (RM3100-class) sensor, tactical IMU (placeholder values), 100 flights (seeds 5000-5099).
- Constant offset of 0, 10, 50 or 200 nT fixed to the drone, random direction.
- Spin: one 10 s turn on the spot at the turnaround to estimate and remove the horizontal offset.
- Return either turning round or keeping the outbound heading.
- Flow error fixed to the drone (`body`) or to north/east (`world`).
- Not modelled: soft iron, motor current changing with throttle, offset drift.

## Results

Median error / success within 50 m.

**Body-fixed flow error, turning round** (flow only: 5.5 m, 100%)

| Offset | 3-axis | 3-axis + spin | Magnitude | Magnitude + spin |
|---|---|---|---|---|
| 0 nT | 3.7 m, 100% | | 4.2 m, 100% | |
| 10 nT | 4.5 m, 100% | 4.3 m, 100% | 4.6 m, 100% | 4.7 m, 100% |
| 50 nT | 7.1 m, 93% | 3.9 m, 99% | 16.8 m, 68% | 4.5 m, 100% |
| 200 nT | 182.3 m, 7% | 4.1 m, 100% | 166.2 m, 14% | 4.9 m, 100% |

**Keeping heading** (flow only: 57.6 m, 42%): every offset case stayed between 46 and 61 m, 42-54%.

**World-fixed flow error, turning round** (flow only: 59.8 m, 41%)

| Offset | 3-axis | 3-axis + spin |
|---|---|---|
| 0 nT | 49.8 m, 50% | |
| 10 nT | 54.7 m, 47% | 58.8 m, 43% |
| 50 nT | 59.1 m, 43% | 51.8 m, 46% |
| 200 nT | 189.0 m, 5% | 51.8 m, 48% |

## Evaluation

- An offset only does serious damage when the drone turns round, because the offset turns with it.
- 10 nT is harmless. At 200 nT, breadcrumbs are far worse than not using them.
- The spin restored performance in every turning case tested.
- Magnitude matching was hurt more than 3-axis at 50 nT, contrary to our expectation.
- With body-fixed flow error, breadcrumbs improve the median by only 1-2 m over flow alone.
- Differences of a few percentage points are noise at 100 flights.

## Next step we took

Design rule: spin at the turnaround, then fly home nose-first. Next: an offset that changes with motor throttle, which a single spin cannot remove.