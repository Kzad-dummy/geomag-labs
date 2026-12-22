"""Closed-loop single-trial runner: truth -> sensors -> navigation -> command -> truth.

Mission: init hover -> launch survey square -> scripted outbound leg -> navigator-driven
return. All methods fly the identical truth path until the return begins (same seeds).
Every random stream is spawned from one SeedSequence so a trial is reproducible from
(cfg, seed) alone.
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace
import numpy as np

from env.fields import MagneticEnvironment, random_dipole_anomalies, wmm_background
from sensors.magnetometer import GRADES, Magnetometer, MagGrade
from sensors.imu import IMU, IMU_GRADES, IMUGrade
from sensors.calibration import Calibration
from vehicle.dynamics import Vehicle, VehicleSpec, Wind, WindSpec
from vehicle import trajectories as traj
from nav.ins import NAVIGATORS, NavParams

DEFAULT_GRADIENT_NT_PER_KM = ((400.0, 200.0, 0.0), (200.0, -250.0, 0.0), (0.0, 0.0, -150.0))


@dataclass
class SimConfig:
    method: str = "geomag_a"                     # imu_only | heading_aided | geomag_a
    mag_grade: object = "good"                   # key of GRADES or a MagGrade
    imu_grade: object = "consumer"               # key of IMU_GRADES or an IMUGrade
    calibration: str = "fit"                     # fit | perfect | identity
    dt: float = 0.05
    altitude_m: float = 30.0
    perfect_attitude: bool = False
    # environment
    background_enu: tuple | None = None          # None -> WMM at Puchong (needs pygeomag)
    regional_gradient_nt_per_km: tuple = DEFAULT_GRADIENT_NT_PER_KM
    n_dipoles: int = 0
    dipole_half_width_m: float = 2000.0
    dipole_moment_scale: float = 1.0e4
    # wind
    wind_mean_enu: tuple = (0.0, 0.0, 0.0)
    wind_sigma: float = 0.0
    wind_tau: float = 20.0
    # mission
    init_s: float = 30.0                         # ground alignment: gyro-bias averaging time
    survey_half_side_m: float = 20.0
    survey_speed: float = 2.0
    outbound_profile: str = "straight"           # straight | random_walk
    outbound_distance_m: float = 500.0
    outbound_speed: float = 8.0
    outbound_heading_deg: float = 45.0
    return_timeout_s: float | None = None        # None -> 2 x outbound time + 600 s
    nav: NavParams = field(default_factory=NavParams)
    vehicle: VehicleSpec = field(default_factory=VehicleSpec)


@dataclass
class TrialResult:
    final_error_m: float                         # horizontal distance from home at the end
    p_final: np.ndarray
    p_est_final: np.ndarray
    t_end: float
    timed_out: bool
    method: str
    info: dict
    history: dict | None = None


def build_env(cfg: SimConfig, rng):
    b0 = cfg.background_enu
    if b0 is None:
        b0 = wmm_background(3.0, 101.6, 0.05, 2026.96)
    dp = dm = None
    if cfg.n_dipoles > 0:
        dp, dm = random_dipole_anomalies(rng, cfg.n_dipoles, cfg.dipole_half_width_m,
                                         cfg.dipole_moment_scale)
    return MagneticEnvironment(b0, cfg.regional_gradient_nt_per_km, dp, dm)


def _grade(table, g):
    return table[g] if isinstance(g, str) else g


def run_trial(cfg: SimConfig, seed: int, record: bool = False) -> TrialResult:
    ss = np.random.SeedSequence(seed)
    s_env, s_mag, s_imu, s_wind, s_traj, s_cal = ss.spawn(6)
    dt = cfg.dt

    env = build_env(cfg, np.random.default_rng(s_env))
    mag = Magnetometer(_grade(GRADES, cfg.mag_grade), seed=s_mag)
    imu = IMU(_grade(IMU_GRADES, cfg.imu_grade), dt, seed=s_imu)
    wind = Wind(WindSpec(cfg.wind_mean_enu, cfg.wind_sigma, cfg.wind_tau), dt,
                np.random.default_rng(s_wind))
    p0 = np.array([0.0, 0.0, cfg.altitude_m])
    veh = Vehicle(p0, dt, cfg.vehicle, wind)

    if cfg.calibration == "perfect":
        cal = Calibration.perfect(mag)
    elif cfg.calibration == "fit":
        cal = Calibration.fit(mag, env.b0, np.random.default_rng(s_cal))
    else:
        cal = Calibration.identity()

    oracle_G = env.horizontal_jacobian(p0)
    nav = NAVIGATORS[cfg.method](dt, cal, p0, veh.R, cfg.nav, oracle_G=oracle_G)

    rng_t = np.random.default_rng(s_traj)
    if cfg.outbound_profile == "straight":
        outbound = traj.out_and_back_outbound(cfg.outbound_distance_m, cfg.outbound_speed,
                                              cfg.outbound_heading_deg, dt)
    else:
        outbound = traj.random_walk_outbound(cfg.outbound_distance_m, cfg.outbound_speed,
                                             cfg.outbound_heading_deg, dt, rng_t)
    n_init = int(round(cfg.init_s / dt))
    survey = traj.survey_square(cfg.survey_half_side_m, cfg.survey_speed, dt)
    t_out = len(outbound) * dt
    t_ret_max = cfg.return_timeout_s if cfg.return_timeout_s is not None else 2 * t_out + 600.0
    n_ret_max = int(round(t_ret_max / dt))

    hist = {k: [] for k in ("t", "p", "p_est", "phase")} if record else None
    t, k = 0.0, 0

    def tick(v_cmd, phase, hold_yaw=False):
        nonlocal t, k
        tr = veh.step(v_cmd, hold_yaw)
        t += dt
        k += 1
        gyro, accel = imu.measure(tr["omega_b"], tr["f_b"])
        raw = mag.measure(env.field(tr["p"], t), tr["R"])[0]
        if phase == "init":
            nav.init_sample(gyro, accel, raw)
        else:
            if cfg.perfect_attitude:
                nav.R_override = tr["R"]
            nav.update(gyro, accel, raw)
        if record:
            hist["t"].append(t); hist["p"].append(tr["p"]); hist["p_est"].append(nav.p.copy())
            hist["phase"].append(phase)

    for _ in range(n_init):
        tick(np.zeros(2), "init")
    nav.finish_init()
    for c in survey:
        tick(c, "survey", hold_yaw=True)      # fixed-yaw survey: keeps attitude steady
    nav.set_phase("outbound")
    for c in outbound:
        tick(c, "outbound")
    nav.set_phase("return")
    timed_out = True
    for _ in range(n_ret_max):
        tick(nav.command(), "return")
        if nav.done:
            timed_out = False
            break

    p = veh.p.copy()
    info = dict(nav.info)
    if hist is not None:
        hist = {key: np.array(v) for key, v in hist.items()}
    return TrialResult(final_error_m=float(np.hypot(p[0], p[1])), p_final=p,
                       p_est_final=nav.p.copy(), t_end=t, timed_out=timed_out,
                       method=cfg.method, info=info, history=hist)
