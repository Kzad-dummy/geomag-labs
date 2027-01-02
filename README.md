# GeoMag Labs: Turtle-Inspired Return-To-Home

A simulation study of how a drone could return home without GNSS, using magnetic cues in the way sea turtles are thought to, combined with inertial sensors and optical flow.

**Status: simulation only. Nothing here has been flown or validated on hardware.**

## The question

After flying out, can a drone with no satellite positioning return to **within 50 m of home**?

## Headline results

For a 1 km flight, with a magnetic offset and motor interference corrected, and the drone turning round to fly home:

| North/east optical-flow error (m/s spread) | Within 50 m: flow only | Flow + breadcrumbs (high-grade magnetometer) |
|---|---|---|
| 0 | 100% | 100% |
| 0.05 | 100% | 100% |
| 0.10 | 84% | 88% |
| 0.20 | 40% | 47% |

Each case is 200 simulated flights. The error sizes are assumed, not measured.

## What we learned

- **Optical flow does most of the work.** Magnetic breadcrumbs add a little with a high-grade magnetometer, and nothing with the BMM350-class sensor in the combined test.
- **Fly home nose-first.** Body-fixed flow error then largely cancels: 100% success against 34% when keeping the outbound heading.
- **Correct the magnetometer before turning.** A 200 nT offset breaks the breadcrumbs. A spin at the turnaround, scaled by measured motor current, fixes it in simulation.
- **Gradient homing does not beat dead reckoning.** Both reached 32% within 50 m on 500 m flights.

An earlier "95% better than dead reckoning" figure was **wrong**: dead-reckoning flights often failed to meet the arrival rule and kept drifting. See `experiments/vv_attitude.md` and `experiments/vv_baseline.md`.

## How the drone works

1. **Before take-off:** measure the gyroscope bias while still.
2. **Outbound:** estimate position from optical flow and gyroscope heading. Once a second, save a *breadcrumb*: the estimated position and the magnetic field left after removing Earth's.
3. **Turnaround:** spin once to estimate the drone's own magnetic offset.
4. **Return:** turn round and retrace the breadcrumbs. A particle filter compares live readings with the trail to correct position.

The flow-based design is in the `phase6_flow.py`, `phase6_yaw.py`, `phase6_offset.py`, `phase6_motor.py` and `phase6_combined.py` scripts. Earlier experiments use accelerometer-based dead reckoning and gradient homing (`nav/ins.py`).

## Getting started

Requires Python 3.10 or newer.

```powershell
git clone https://github.com/Kzad-dummy/geomag-labs.git
cd geomag-labs
python -m venv .venv
.venv\Scripts\Activate.ps1      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m pytest -q
```

Run experiments as modules **from the repository root**:

```powershell
python -m experiments.phase6_combined
```

Large batches take from minutes to over an hour. If a worker process crashes, lower the number of workers in the script.

## Repository layout

| Folder | Contents |
|---|---|
| `env/` | Earth field (WMM), gradients and anomalies, analytic error bound |
| `sensors/` | Magnetometer, IMU and calibration models |
| `vehicle/` | Drone motion and flight paths |
| `nav/` | Dead reckoning and gradient homing |
| `experiments/` | Test scripts, with a `.md` report beside each main test |
| `analysis/` | Theory checks, metrics and plots |
| `tests/` | Automated tests |
| `docs/` | Modelling assumptions |

## Experiments and reports

Each report gives the question, set-up, results, evaluation and next step, and marks superseded results.

| Stage | Report | Finding |
|---|---|---|
| Check | `analysis/theory_check_vector.md` | Simulation matches theory within 1% |
| Gradient | `experiments/vv_attitude.md` | Attitude drift matters (partly superseded) |
| Gradient | `experiments/vv_gradient.md` | Weak gradients fail (partly superseded) |
| Gradient | `experiments/vv_survey.md` | A survey square struggles to learn the gradient |
| Gradient | `experiments/vv_baseline.md` | No gain over dead reckoning |
| Breadcrumbs | `experiments/phase6_breadcrumbs.md` | At 500 m, dead reckoning is already enough |
| Breadcrumbs | `experiments/phase6_distance.md` | Help at 1 km, fail at 2 km |
| Breadcrumbs | `experiments/phase6_tune.md` | Tuning raised success from 28% to 46% |
| Breadcrumbs | `experiments/phase6_density.md` | More objects help, up to about 58% |
| Breadcrumbs | `experiments/phase6_sequence.md` | Sequence matching helps at 10 m, not 30 m |
| Flow | `experiments/phase6_flow.md` | Large gains, depending on the type of flow error |
| Flow | `experiments/phase6_yaw.md` | Turning round is essential to those gains |
| Realism | `experiments/phase6_offset.md` | A spin corrects a constant magnetic offset |
| Realism | `experiments/phase6_motor.md` | Motor interference also needs a current sensor |
| Realism | `experiments/phase6_combined.md` | All modelled problems together |

The breadcrumb filter changed during the study, so rerunning an early script may not reproduce its reported numbers exactly.

## Limitations

- Flow errors, motor interference and object magnetic strengths are assumptions.
- The tactical IMU values are placeholders.
- Wind, soft-iron distortion, sensor dropouts and delay are not modelled in the Phase 6 tests.
- Flight height is constant, and flow is assumed to know it.
- `nav/ins.py` still defaults to the strict arrival rule (1 m held for 5 s). `vv_baseline.py` overrides it; other gradient experiments may not.

See `docs/` for the modelling assumptions.

## Next steps

1. Measure a real optical-flow sensor on out-and-back runs, against the 0.1 m/s limit.
2. Bench-test magnetometer interference against motor current, and measure real object strengths.
3. Add wind, soft iron, dropouts and delay.
4. Test magnetics as a backup when optical flow fails.
5. Move to hardware-in-the-loop, then flight testing.