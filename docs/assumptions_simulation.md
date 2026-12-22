## Simulation layers: IMU, vehicle, calibration, navigation, runner (A41+)

Status legend as in the magnetometer section: **Datasheet**, **VERIFY**, **Judgement**, **Simplification**, **Gap**.

### IMU (`sensors/imu.py`)

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A41 | Each axis is `y = (1 + sf)·x + b(t) + n`. There is no cross-axis coupling, g-sensitivity, temperature dependence, vibration rectification, quantisation or saturation. | Keeps the model to the terms the Testing Plan §7.2 names (bias, random walk, scale factor). | Simplification |
| A42 | Turn-on bias is fixed per instance, N(0, σ²). Bias instability is approximated by a rate random walk, not flicker (1/f) noise. | A random walk grows without bound, whereas real bias instability has a floor. This is pessimistic over long runs. | Simplification |
| A43 | White noise has per-sample σ = density / √dt, with the sensor bandwidth taken as 1/(2·dt). | The IMU output rate equals the simulation step. | Simplification |
| A44 | Consumer-grade values: noise densities are BMI088-class from memory. The turn-on bias, bias random walk and scale errors are engineering estimates. | Must be replaced with datasheet or Allan-variance figures. | VERIFY |
| A45 | Tactical-grade values are placeholders that represent no specific part. | Meant only to bracket a much better IMU. | VERIFY |
| A46 | The IMU and magnetometer are sampled synchronously at dt = 0.05 s (20 Hz), with no latency. Strapdown integration at 20 Hz ignores coning and sculling. | The truth motion is smooth, so the error is small. A 50 Hz mains line would alias at this rate, so power-line interference is not physically represented. | Simplification |

### Vehicle and wind (`vehicle/`)

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A47 | Air-relative velocity follows the command through a first-order lag (τ = 1 s) with an acceleration limit of 3 m/s² and a yaw-rate limit of 90°/s. | Fast kinematic model for Monte Carlo (Testing Plan §8.1). | Simplification |
| A48 | Attitude follows a thrust-vector rule: body z is along the specific force, and yaw follows the commanded heading. During the survey yaw is held fixed. | Quadrotor-style. A fixed-wing would bank instead. | Simplification |
| A49 | Flight is at constant altitude (30 m). Vertical command and vertical wind are zero. | The vertical channel is not exercised. Altitude variation is a later test variable. | Simplification |
| A50 | The accelerometer senses only the commanded air-relative acceleration plus gravity. Drag, rotor effects and gusts are not in the specific force. | Deliberate: IMU dead reckoning therefore cannot see wind drift, which is the physical reason the method needs another reference. | Simplification |
| A51 | Wind is a constant mean plus a horizontal first-order Gauss-Markov gust (σ, τ = 20 s). It starts in the stationary distribution. | Plan §8.1 suggests a Dryden-type model. This is a simpler stand-in. | Gap |
| A52 | Gravity is constant (9.80665 m/s²) over a flat Earth. There is no Coriolis, transport rate or Earth rate. The ENU origin is the home point. | Negligible over a few kilometres and about 15 minutes. | Simplification |
| A53 | There is no motor or battery interference and no vibration. | See A29. Needs the throttle coupling in §8.3. | Gap |

### Mission and scoring (`vehicle/trajectories.py`, `experiments/run_one.py`)

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A54 | Every trial flies: 30 s stationary alignment, a fixed-yaw square survey (±20 m at 2 m/s), a scripted outbound leg, then the navigator-driven return. All methods fly the survey. | A paired comparison. The baselines carry the same survey time, so their drift is slightly larger than a no-survey flight. | Simplification |
| A55 | The outbound leg is scripted open-loop velocity commands (the pilot). It does not depend on wind or navigation. | The truth path is therefore identical across methods up to the return (checked by a test). | Simplification |
| A56 | The random-walk outbound heading has a diffusion of 3°/√s. The straight outbound heading is a fixed compass bearing. | Judgement values for the trajectory library. | Judgement |
| A57 | The return timeout is 2 × outbound time + 600 s. A trial that times out is scored at the true final position. | Avoids infinite runs. Timeouts are reported in the result. | Simplification |
| A58 | The score is the true horizontal distance from home at the end of the trial. | Matches CEP in Testing Plan §3. | Simplification |

### Calibration (`sensors/calibration.py`)

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A59 | `perfect` applies the exact inverse of the true error model at T0. It is an upper bound on calibration quality. | For isolating other error sources. | Simplification |
| A60 | `fit` tumbles the sensor through 400 uniformly random orientations at the launch site and fits an ellipsoid to the data, centred on the data mean. The field magnitude is assumed known (from WMM). | Recovers offset and soft-iron/scale distortion up to an unknown rotation. | Simplification |
| A61 | The residual rotation, and any distortion the fit misses, is not corrected. Calibration is done once at T0 with noise included. There is no in-flight recalibration and no temperature compensation. | Residual calibration error is likely a dominant factor (Testing Plan §7.3). | Simplification |

### Navigation (`nav/ins.py`)

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A62 | At the start, position, velocity and attitude are known exactly (R0 = truth, p0 = home, v = 0). | Optimistic. Real initial alignment has attitude error, which would make all methods worse. | Simplification |
| A63 | The gyro bias is estimated by averaging the stationary gyro during the 30 s alignment. Accelerometer biases are not estimated. | Standard practice. The estimate carries noise error, which becomes tilt drift. This noise error dominates the tactical-grade results. | Simplification |
| A64 | Strapdown uses exact exponential-map attitude integration, and Euler velocity and position integration, matching the truth scheme. | With zero sensor error the dead-reckoning error is zero (tested). | Simplification |
| A65 | There is no accelerometer tilt aiding in any method. | Leveling from specific force would also absorb genuine thrust tilt in a multirotor. Without GNSS velocity, tilt is unobservable. | Simplification |
| A66 | `imu_only` is pure strapdown dead reckoning. It estimates air-relative displacement, so wind drift appears as error. | Baseline 1 (Plan §9.1). | Simplification |
| A67 | `heading_aided` applies heading-only magnetometer correction about the vertical axis (gain 0.1/s). The reference field is the calibrated field at home, assumed uniform for the whole flight. | Baseline 2 (compass + IMU). Field gradients and calibration residuals bias the heading. Full-vector aiding was rejected because it turns gradients into tilt error. | Simplification |
| A68 | GeoMag Approach A learns an affine field map `B = b0 + G·x` from the survey (horizontal coordinates only) and extrapolates it over the whole return. | Valid for a regional gradient. Not valid near strong dipole anomalies. | Simplification |
| A69 | The magnetic position fix is `x̂ = G⁺ (B̂_avg − b0)`, where B̂ is the calibrated magnetometer vector rotated by the gyro-only attitude estimate. Attitude error therefore enters the fix directly. | Includes the attitude-error effect that the P4 bound ignores. | Simplification |
| A70 | Homing starts when the dead-reckoned distance to home is below 100 m and the observability gate passes. The vehicle hovers 30 s to average, then steers with gain 0.05/s up to 3 m/s. It stops after 10 s within 2 m of the fix, or after 240 s. | Judgement values, to be tuned. | Judgement |
| A71 | The observability gate requires the learned gradient to exceed 5 times its own estimation error and the predicted position σ to be at most 100 m. It catches noise but cannot detect a systematic false gradient. A fixed-yaw survey reduces the main source of one (calibration residual combined with yaw change). | Reproduces the planned zero-gradient failure case (tested). | Simplification |
| A72 | The switch to homing uses the dead-reckoned distance. If dead-reckoning error is large, homing may start far from home, outside the region where the learned map is valid. | Likely failure mode for the consumer IMU. | Simplification |
| A73 | `map_mode='oracle'` gives the navigator the true Jacobian at home. | For debugging only, never for reported results. | Simplification |

### Runner and statistics

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A74 | One `SeedSequence(seed)` spawns separate random streams for the environment, magnetometer, IMU, wind, trajectory and calibration. A trial is reproducible from (config, seed). | Resolves the shared-stream issue in A39 at the trial level. | Simplification |
| A75 | The same seed gives the same hardware and environment for every method (paired comparison). | Reduces variance when comparing methods. | Simplification |
| A76 | A trial takes about 1 s in pure Python after optimisation (cross products and a per-step least-squares removed). 1000 trials takes about 17 minutes on one core. `experiments/monte_carlo.py` parallelises over seeds, and results are identical for any worker count (tested). | Parallel speed-up was not benchmarked, because the development sandbox had one core. | Simplification |
| A77 | Tests check the code against the stated model (zero-error limits, reproducibility, the zero-gradient case). They do not validate the model against hardware. | Matches the boundary stated in Testing Plan §1. | Simplification |

### V&V notes (numerics and statistics)

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A78 | Timestep convergence is checked only with deterministic error sources (fixed IMU biases and scale errors, constant wind, perfect magnetometer and calibration). Stochastic results are tied to dt = 0.05 s. | Magnetometer noise is specified per sample at one output rate (A27), so changing dt changes the noise physics, not just the numerics. | Simplification |
| A79 | Seed independence is checked with 5 batches of 50 trials on one configuration per method (tactical IMU, "good" magnetometer, high gradient, 300 m straight outbound, no wind). | Small batches give a coarse test. CEP95 cannot be resolved at this size. | Simplification |

| A80 | The analytic drift check covers the strapdown chain only (small-angle, stationary vehicle, one error source at a time). Combined and manoeuvring cases are not checked analytically. | Matches closed forms: accel bias ½bt² (exact), gyro bias gbt³/6 (0.3%), velocity and angle random walk (within sampling error). | Simplification |

### Preliminary observations (6 seeds per cell, tactical IMU, 500 m straight outbound, indicative only)

| Case | IMU-only | Heading-aided | GeoMag A |
|------|----------|---------------|----------|
| Default gradient (about 400 nT/km), "good" magnetometer | median 1307 m | 1317 m | 1307 m (gate refuses to home, so it falls back to dead reckoning) |
| Default gradient, "ideal" magnetometer | 1307 m | 1312 m | 47 m |
| High gradient (about 4000 nT/km), "good" magnetometer | 1307 m | 720 m | 26 m |
| High gradient, "ideal" magnetometer | 1307 m | 714 m | 5 m |

These are not results yet. They come from placeholder sensor values (A44, A45, A37) and a handful of seeds, with no wind.