## Sensor layer: magnetometer (`sensors/magnetometer.py`)

Status legend: **Datasheet** = checked against the manufacturer datasheet; **VERIFY** = placeholder from memory, must be checked; **Judgement** = engineering choice, not from a datasheet; **Simplification** = deliberate omission or idealisation; **Gap** = in the Testing Plan but not yet implemented.

### Structure and frame

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A13 | The measurement chain runs in this order: rotate ENU to body, apply M (scale, misalignment, soft iron), add hard iron, add temperature drift, add white noise, quantise. | Field-acting errors (M) come before additive sensor errors (offset, drift, noise), and quantisation is the last step in the ADC. | Simplification |
| A14 | Sensor axes are aligned with the body frame. The vehicle supplies `R_body_to_enu`; if none is given, body = ENU. | Mounting error is folded into the misalignment term of M, so there is no separate mounting rotation. | Simplification |
| A15 | Rotation uses the row-vector form `B_body = B_enu @ R`, which equals Rᵀb. | Matches (N,3) array shapes. Callers must pass a body-to-ENU matrix, not its transpose. | Convention |
| A16 | All fields and outputs are in nT, shape (N,3), axes (x, y, z). | Matches `env/fields.py`. | Convention |
| A17 | The sensor is a point sensor. It sees the true field at the vehicle position, with no gradient across the sensor body and no airframe field apart from the hard/soft-iron terms. | Valid because the sensor is much smaller than the gradient length scale. Motor interference is not yet included (see A29). | Simplification |

### Per-instance errors (drawn once at construction)

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A18 | One `Magnetometer` object is one physical sensor. Scale, misalignment, soft-iron, hard-iron and temperature coefficients are drawn once from Gaussians and stay fixed. Noise is drawn fresh on every sample. | Real sensors have fixed unit-to-unit errors. A Monte Carlo over hardware needs one instance (one seed) per trial. | Simplification |
| A19 | Scale error is diagonal, independent per axis, N(0, `scale_err`²). | Datasheet gain error is quoted per axis and treated as independent. | Simplification |
| A20 | Misalignment is first-order small-angle. The six off-diagonal entries are independent N(0, (`misalign_deg` in rad)²) and the diagonal is zero. `(I + small)` is not an exact rotation and is not orthogonalised. | Valid for misalignments of a few degrees or less. The model also covers axis non-orthogonality. | Simplification |
| A21 | The soft-iron matrix is `I + σ·N`, then symmetrised as `0.5(S + Sᵀ)`. Diagonal entries keep σ, and off-diagonal entries have σ/√2. | Soft-iron distortion is a symmetric (permeability-like) effect. The symmetrisation halves the off-diagonal variance, so `soft_iron` is not the 1σ of every entry. | Simplification |
| A22 | M = scale · (I + misalign) · soft. | All three terms are small, so the ordering changes the result only at second order. | Simplification |
| A23 | Hard iron is a constant, body-fixed offset, N(0, `hard_iron_nT`²) per axis, added after M. It does not depend on attitude, time, temperature or throttle. | Models permanently magnetised parts on the airframe. Current-dependent fields are a separate term (A29). | Simplification |

### Temperature

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A24 | Offset drift is linear in (T − T0) with T0 = 25 °C. The per-axis coefficient is N(0, `temp_drift_nT_per_C`²), with σ taken from the datasheet TCO. `T_C=None` means no drift. No hysteresis, thermal lag or self-heating. | Matches how TCO is specified. | Simplification |
| A25 | The temperature coefficient of sensitivity (BMM350: ±0.010 %/K) is not modelled. | At ΔT = 30 K this is about 0.3 %, small next to the 1 % gain error, but it is an omission. | Simplification |

### Noise

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A26 | Noise is white, Gaussian, and independent across samples and axes. The z axis has its own σ (`sigma_z_nT`); `None` means the same as x/y. | Matches the datasheet's separate x/y and z noise figures. | Datasheet (BMM350) |
| A27 | Datasheet noise is quoted for a specific output data rate and averaging setting (3 dB bandwidth = ODR/2). The sim assumes the sensor runs at that setting. Per-sample σ does not change with the simulation timestep, and the ODR–noise trade-off is not modelled. | The simulation sample rate must therefore be kept consistent with the sensor ODR assumed for each grade. | Simplification |
| A28 | There is no bias random walk or 1/f noise. | Testing Plan §7.1 lists "slow bias drift (random walk)". Add it if Allan-variance data or long-flight results show it matters. | Gap |
| A29 | There is no motor/battery interference term `b_interference(t)`. | Planned in Testing Plan §7.1 and §8.3. It needs the vehicle throttle, so it is added once the vehicle layer exists. | Gap |

### Quantisation and timing

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A30 | Quantisation is mid-tread rounding to `lsb_nT`, applied last. There is no saturation at ±2000 µT, no ADC offset and no nonlinearity. | The Earth field (about 45 µT) plus offsets up to 25 µT is far inside the range. | Simplification |
| A31 | BMM350 `lsb_nT` = 6.3 is not verified. Distributor pages quote about 0.1 µT resolution, and the raw registers are 24-bit. | Negligible next to 190 nT noise, but the value should be checked. | VERIFY |
| A32 | There is no latency, timing jitter, output filter dynamics or dropped samples. Output is an instantaneous function of the true field at the sample time. | Keeps the sensor layer simple. Timing effects belong with the SITL stage. | Simplification |

### Grades and parameter values

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A33 | Three grades (consumer, good, ideal) bracket sensor quality. They represent classes of sensor, not exact parts. | Lets results show the specification needed for viability (Testing Plan §7.1). | Judgement |
| A34 | The BMM350 ("good") values for noise (190 nT x/y, 450 nT z), zero-field offset drift (25 µT), TCO (200 nT/K) and gain error (1 %) were checked against Bosch's datasheet and flyer. | Typical values from the Bosch documents. | Datasheet |
| A35 | Datasheet "typ." bounds (for example ±25 µT) are used as the 1σ spread of a Gaussian. | Conservative: about a third of drawn instances will exceed the quoted bound on any given axis. | Judgement |
| A36 | `misalign_deg` and `soft_iron` for all grades, and `scale_err` for the consumer and ideal grades, are not taken from datasheets. | Datasheets do not give these in a usable form. They are engineering estimates. | Judgement / VERIFY |
| A37 | Consumer data (QMC5883L-class) is correctly filled according to product specifications but ideal (RM3100-class) values are placeholders from memory. |scale_err (0.002), misalign_deg (0.1°) and temp_drift_nT_per_C (1.0) are placeholders.
hard_iron_nT (200) is a placeholder, and soft_iron (0.005) is a judgement value. | VERIFY |
| A38 | Grade values describe the uncalibrated (raw) sensor. The 25 µT hard-iron figure is the offset before calibration. | Calibration and its residual error are a separate model (Testing Plan §7.3). | Simplification |

### Randomness and testing

| ID | Assumption | Justification / effect | Status |
|----|-----------|------------------------|--------|
| A39 | Each instance uses one `default_rng(seed)` stream for both the fixed errors and the noise. | Results are reproducible only for the same sequence of calls. Changing the number of draws in the constructor, or the order of `measure` calls, changes the noise realisations. Use separate or spawned streams for Monte Carlo runs. | Simplification |
| A40 | Unit tests isolate one error term at a time with `ideal_version` (all others zeroed, `lsb_nT` = 1e-9). Statistical tests use 20,000 samples with tolerances at least 6σ of the estimator. | False failures are negligible. The tests check the code against the stated model, not the model against hardware. | Simplification |