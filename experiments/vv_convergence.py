"""V&V check: results must converge as the timestep shrinks (Testing Plan section 10).

Only deterministic error sources are active (fixed IMU biases and scale errors, constant
wind, perfect magnetometer and calibration), so any change with dt is pure discretisation.
Stochastic sensor noise is excluded on purpose: the magnetometer noise is specified per
sample at a given output rate (assumption A27), so noisy results are tied to dt = 0.05 s.
"""
from dataclasses import replace
import numpy as np
from experiments.run_one import SimConfig, run_trial
from sensors.magnetometer import GRADES, ideal_version
from sensors.imu import IMU_GRADES, ideal_imu

B0 = (0.0, 40000.0, -2000.0)
GRAD = ((4000.0, 2000.0, 0.0), (2000.0, -2500.0, 0.0), (0.0, 0.0, -1500.0))
MAG = ideal_version(GRADES["good"], sigma_nT=0.0, sigma_z_nT=None, scale_err=0.0, misalign_deg=0.0,
                    hard_iron_nT=0.0, soft_iron=0.0, temp_drift_nT_per_C=0.0, lsb_nT=1e-9)
IMU = ideal_imu(IMU_GRADES["tactical"], gyro_noise=0.0, gyro_bias_rw=0.0, accel_noise=0.0,
                accel_bias_rw=0.0)


def run(dts=(0.2, 0.1, 0.05, 0.025), seeds=(0, 1, 2), methods=("imu_only", "geomag_a")):
    out = {}
    for m in methods:
        for dt in dts:
            cfg = SimConfig(method=m, mag_grade=MAG, imu_grade=IMU, calibration="perfect",
                            background_enu=B0, regional_gradient_nt_per_km=GRAD, dt=dt,
                            wind_mean_enu=(1.5, -1.0, 0.0), outbound_distance_m=300)
            out[(m, dt)] = np.array([run_trial(cfg, s).p_final[:2] for s in seeds])
    return out


def report(out, dts):
    finest = dts[-1]
    lines = []
    for m in sorted({k[0] for k in out}):
        lines.append(f"{m}: |p_final(dt) - p_final({finest})| in metres, per seed; final error")
        for dt in dts:
            d = np.linalg.norm(out[(m, dt)] - out[(m, finest)], axis=1)
            e = np.linalg.norm(out[(m, dt)], axis=1)
            lines.append(f"  dt={dt:<6} diff {np.round(d, 2).tolist()}   error {np.round(e, 1).tolist()}")
    return "\n".join(lines)


if __name__ == "__main__":
    dts = (0.2, 0.1, 0.05, 0.025)
    print(report(run(dts), dts))
