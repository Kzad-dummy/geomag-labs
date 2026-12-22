import numpy as np
from dataclasses import replace

from sensors.magnetometer import GRADES, Magnetometer, ideal_version
from sensors.imu import IMU, IMU_GRADES, ideal_imu, ZERO_IMU
from sensors.calibration import Calibration
from vehicle.rotation import exp_so3, log_so3
from vehicle.dynamics import Vehicle, VehicleSpec, Wind, WindSpec, G_MS2
from experiments.run_one import SimConfig, run_trial
from analysis.metrics import cep, success_rate

ZM = dict(sigma_nT=0.0, sigma_z_nT=None, scale_err=0.0, misalign_deg=0.0, hard_iron_nT=0.0,
          soft_iron=0.0, temp_drift_nT_per_C=0.0, lsb_nT=1e-9)
PERFECT_MAG = ideal_version(GRADES["good"], **ZM)
PERFECT_IMU = ideal_imu(IMU_GRADES["consumer"], **ZERO_IMU)
B0 = (0.0, 40000.0, -2000.0)
ZERO_G = ((0, 0, 0), (0, 0, 0), (0, 0, 0))


def quick(**kw):
    base = dict(mag_grade=PERFECT_MAG, imu_grade=PERFECT_IMU, calibration="perfect",
                background_enu=B0, outbound_distance_m=200, init_s=5.0)
    return SimConfig(**{**base, **kw})


# ---- rotation / IMU ----------------------------------------------------------------
def test_exp_log_roundtrip():
    w = np.array([0.3, -0.2, 0.5])
    assert np.allclose(log_so3(exp_so3(w)), w, atol=1e-9)


def test_perfect_imu_returns_input():
    imu = IMU(PERFECT_IMU, dt=0.05, seed=1)
    w, f = np.array([0.1, -0.2, 0.3]), np.array([0.5, 0.0, 9.8])
    g, a = imu.measure(w, f)
    assert np.allclose(g, w) and np.allclose(a, f)


def test_imu_noise_sigma_is_density_over_sqrt_dt():
    dt = 0.05
    imu = IMU(ideal_imu(PERFECT_IMU, gyro_noise=1e-3, accel_noise=2e-2), dt, seed=2)
    x = np.array([imu.measure(np.zeros(3), np.zeros(3)) for _ in range(20000)])
    assert abs(x[:, 0].std() - 1e-3 / np.sqrt(dt)) / (1e-3 / np.sqrt(dt)) < 0.03
    assert abs(x[:, 1].std() - 2e-2 / np.sqrt(dt)) / (2e-2 / np.sqrt(dt)) < 0.03


def test_imu_grades_ordered():
    c, t = IMU_GRADES["consumer"], IMU_GRADES["tactical"]
    assert c.gyro_noise > t.gyro_noise and c.accel_noise > t.accel_noise


# ---- vehicle -----------------------------------------------------------------------
def test_hover_specific_force_and_zero_rate():
    v = Vehicle([0, 0, 30], 0.05, VehicleSpec(), Wind(WindSpec(), 0.05, np.random.default_rng(0)))
    tr = v.step(np.zeros(2))
    assert np.allclose(tr["f_b"], [0, 0, G_MS2]) and np.allclose(tr["omega_b"], 0)


def test_attitude_is_rotation_with_z_along_force():
    v = Vehicle([0, 0, 30], 0.05, VehicleSpec(), Wind(WindSpec(), 0.05, np.random.default_rng(0)))
    for _ in range(40):
        tr = v.step([5.0, 2.0])
    R = tr["R"]
    assert np.allclose(R.T @ R, np.eye(3), atol=1e-9) and np.isclose(np.linalg.det(R), 1.0)
    assert np.allclose(R[:, 2], tr["f_enu"] / np.linalg.norm(tr["f_enu"]))


def test_wind_is_invisible_to_the_accelerometer():
    calm = Vehicle([0, 0, 30], 0.05, VehicleSpec(), Wind(WindSpec(), 0.05, np.random.default_rng(0)))
    windy = Vehicle([0, 0, 30], 0.05, VehicleSpec(),
                    Wind(WindSpec((4.0, 0.0, 0.0), 1.0), 0.05, np.random.default_rng(0)))
    for _ in range(100):
        a, b = calm.step([3.0, 0.0]), windy.step([3.0, 0.0])
    assert np.allclose(a["f_b"], b["f_b"]) and not np.allclose(a["p"], b["p"])


# ---- calibration -------------------------------------------------------------------
def test_perfect_calibration_inverts_the_error_model():
    mag = Magnetometer(replace(GRADES["good"], sigma_nT=0.0, sigma_z_nT=None, lsb_nT=1e-9), seed=4)
    cal = Calibration.perfect(mag)
    B = np.array([1000.0, 40000.0, -2000.0])
    assert np.allclose(cal.apply(mag.measure(B)[0]), B, atol=1e-3)


def test_ellipsoid_fit_recovers_offset_and_magnitude():
    mag = Magnetometer(replace(GRADES["good"], sigma_nT=0.0, sigma_z_nT=None, lsb_nT=1e-9), seed=5)
    B = np.array([0.0, 40000.0, -2000.0])
    cal = Calibration.fit(mag, B, np.random.default_rng(1), n=500)
    assert np.allclose(cal.b, mag.b_hard, atol=50.0)
    F = np.linalg.norm(B)
    mags = [np.linalg.norm(cal.apply(mag.measure(B, R)[0]))
            for R in [exp_so3(np.random.default_rng(i).normal(size=3)) for i in range(20)]]
    assert np.allclose(mags, F, rtol=2e-3)


# ---- end-to-end limits and design checks --------------------------------------------
def test_zero_error_imu_only_returns_home():
    assert run_trial(quick(method="imu_only"), 1).final_error_m < 1.0


def test_zero_error_geomag_a_returns_home():
    r = run_trial(quick(method="geomag_a"), 1)
    assert r.final_error_m < 1.0 and r.info["homing"]


def test_zero_gradient_is_reported_unobservable_and_does_not_home():
    cfg = SimConfig(method="geomag_a", imu_grade="tactical", background_enu=B0,
                    regional_gradient_nt_per_km=ZERO_G, outbound_distance_m=200, init_s=5.0)
    r = run_trial(cfg, 1)
    assert r.info["observable"] is False and r.info["homing"] is False


def test_same_seed_same_result_and_different_seed_differs():
    cfg = quick(method="imu_only", mag_grade="good", imu_grade="consumer", calibration="fit")
    a, b, c = run_trial(cfg, 3), run_trial(cfg, 3), run_trial(cfg, 4)
    assert a.final_error_m == b.final_error_m and a.final_error_m != c.final_error_m


def test_methods_fly_identical_truth_until_the_return():
    h = {}
    for m in ("imu_only", "heading_aided", "geomag_a"):
        h[m] = run_trial(quick(method=m, mag_grade="good", imu_grade="consumer",
                               calibration="fit"), 7, record=True).history
    n = int(np.argmax(h["imu_only"]["phase"] == "return"))
    for m in ("heading_aided", "geomag_a"):
        assert np.allclose(h[m]["p"][:n], h["imu_only"]["p"][:n])


def test_metrics():
    e = np.arange(1, 101, dtype=float)
    assert np.isclose(cep(e, 0.5), 50.5) and success_rate(e, 25) == 0.25


def test_parallel_batch_matches_serial_in_seed_order():
    from experiments.monte_carlo import run_batch
    cfg = quick(method="imu_only", mag_grade="good", imu_grade="consumer", calibration="fit")
    seeds = [5, 6, 7, 8]
    a, b = run_batch(cfg, seeds, n_workers=1), run_batch(cfg, seeds, n_workers=2, chunksize=1)
    assert np.array_equal(a["seeds"], b["seeds"]) and np.allclose(a["err"], b["err"])
