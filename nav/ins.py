"""Navigation layer: strapdown INS core, two baselines, and GeoMag Approach A.

The navigator never sees ground truth. It consumes gyro/accel/raw-magnetometer samples
and returns a velocity command for the return phase. All three methods share the same
strapdown core so comparisons differ only in what is aided or corrected.

  imu_only      : strapdown dead reckoning, no aiding            (baseline 1)
  heading_aided : strapdown + magnetometer attitude aiding       (baseline 2, 'compass + IMU')
  geomag_a      : strapdown + magnetic-signature homing near home (Approach A)

See docs/assumptions.md (A41+) for the modelling choices.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from vehicle.rotation import exp_so3, cross3
from vehicle.dynamics import G_UP
from env.p4_bound import effective_gradient


@dataclass(frozen=True)
class NavParams:
    return_speed: float = 8.0        # m/s cruise toward estimated home
    approach_gain: float = 0.2       # 1/s, speed = min(return_speed, gain * distance)
    hover_tol_m: float = 1.0         # arrival tolerance on the estimated position
    hold_s: float = 5.0              # arrival must hold this long
    kp_mag: float = 0.1              # 1/s, magnetometer heading-aiding gain
    # GeoMag Approach A
    r_switch_m: float = 100.0        # switch to magnetic homing inside this DR distance
    acquire_s: float = 30.0          # hover and average before homing
    tau_avg_s: float = 10.0          # field-average time constant
    homing_gain: float = 0.05        # 1/s
    homing_speed: float = 3.0        # m/s
    homing_timeout_s: float = 240.0
    max_sigma_pos_m: float = 100.0   # observability gate on predicted position sigma
    gradient_snr: float = 5.0        # learned gradient must exceed this x its own 1-sigma error
    map_mode: str = "survey"         # 'survey' (learn G in flight) or 'oracle' (given G)


class INSNavigator:
    name = "imu_only"
    attitude_aiding = "none"

    def __init__(self, dt, calibration, p0, R0, params: NavParams = NavParams(), oracle_G=None):
        self.dt, self.cal, self.par = dt, calibration, params
        self.p = np.array(p0, float)
        self.v = np.zeros(3)
        self.R = np.array(R0, float)
        self.bg_hat = np.zeros(3)
        self.phase = "init"
        self.oracle_G = oracle_G
        self._init_g, self._init_B = [], []
        self.b_ref = None
        self._arrived_s = 0.0
        self.done = False
        self.info = dict(observable=None, homing=False, sigma_pos_pred=None)
        self.R_override = None

    # ---- launch ritual -------------------------------------------------------------
    def init_sample(self, gyro, accel, mag_raw):
        self._init_g.append(gyro)
        self._init_B.append(self.R @ self.cal.apply(mag_raw))

    def finish_init(self):
        self.bg_hat = np.mean(self._init_g, axis=0)          # vehicle is stationary
        self.b_home = np.mean(self._init_B, axis=0)
        self.b_ref = self.b_home.copy()
        self.phase = "survey"

    def set_phase(self, phase):
        self.phase = phase
        if phase == "outbound":
            self._on_survey_done()
        elif phase == "return":
            self._on_return_start()

    # ---- hooks for subclasses ------------------------------------------------------
    def _on_survey_done(self): pass
    def _on_return_start(self): pass
    def _after_update(self, B_hat): pass

    # ---- per-step update -----------------------------------------------------------
    def update(self, gyro, accel, mag_raw):
        dt = self.dt
        m_cal = self.cal.apply(mag_raw)
        w = gyro - self.bg_hat
        R_pred = self.R @ exp_so3(w * dt)                 # attitude at the sample time
        if self.attitude_aiding == "mag":
            vm = m_cal / np.sqrt(m_cal @ m_cal)
            vp = R_pred.T @ self.b_ref
            vp = vp / np.sqrt(vp @ vp)
            e_up = (R_pred @ cross3(vm, vp))[2]          # heading-only: vertical axis (ENU)
            R_pred = exp_so3(np.array([0.0, 0.0, self.par.kp_mag * e_up * dt])) @ R_pred
        self.R = R_pred if self.R_override is None else self.R_override
        a = self.R @ accel - G_UP
        self.v = self.v + a * dt
        self.p = self.p + self.v * dt
        self._after_update(self.R @ m_cal)

    # ---- return guidance -----------------------------------------------------------
    def _dr_return_command(self):
        d = -self.p[:2]
        r = np.linalg.norm(d)
        if r < self.par.hover_tol_m:
            self._arrived_s += self.dt
            if self._arrived_s >= self.par.hold_s:
                self.done = True
        else:
            self._arrived_s = 0.0
        if r < 1e-6:
            return np.zeros(2)
        return min(self.par.return_speed, self.par.approach_gain * r) * d / r

    def command(self):
        return self._dr_return_command()


class HeadingAidedNavigator(INSNavigator):
    name = "heading_aided"
    attitude_aiding = "mag"


class GeoMagANavigator(INSNavigator):
    name = "geomag_a"
    attitude_aiding = "none"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._sp, self._sB = [], []
        self.G = None
        self.b0 = None
        self.x_mag = np.zeros(2)
        self._y = None
        self._n = 0
        self._homing_t = 0.0
        self._acq_t = 0.0

    def _after_update(self, B_hat):
        if self.phase == "survey":
            self._sp.append(self.p[:2].copy())
            self._sB.append(B_hat)
        elif self.phase == "return" and self.G is not None:
            self._n += 1
            alpha = max(self.dt / self.par.tau_avg_s, 1.0 / self._n)
            e = B_hat - self.b0
            self._y = e if self._y is None else self._y + alpha * (e - self._y)
            self.x_mag = self._Gpinv @ self._y

    def _on_survey_done(self):
        P, B = np.array(self._sp), np.array(self._sB)
        A = np.column_stack([np.ones(len(P)), P])
        coef, *_ = np.linalg.lstsq(A, B, rcond=None)
        self.b0 = coef[0]
        self.G = coef[1:].T if self.par.map_mode == "survey" else np.asarray(self.oracle_G, float)
        self._Gpinv = np.linalg.pinv(self.G)
        resid = B - A @ coef
        sigma_b = float(np.sqrt(np.mean(resid ** 2)))
        g_eff = effective_gradient(self.G)
        # Significance test: the learned gradient must stand clear of its own estimation
        # error, otherwise noise alone looks like a gradient (zero-gradient false positive).
        cov = np.linalg.inv(A.T @ A) * sigma_b ** 2
        sigma_g = float(np.sqrt(np.max(np.diag(cov)[1:])))
        significant = self.par.map_mode == "oracle" or g_eff > self.par.gradient_snr * sigma_g
        alpha = self.dt / self.par.tau_avg_s
        n_eff = (2.0 - alpha) / alpha
        sig = sigma_b / (g_eff * np.sqrt(n_eff)) if g_eff > 0 else np.inf
        self.info.update(sigma_b_est=sigma_b, g_eff_nt_per_m=g_eff, sigma_pos_pred=float(sig),
                         sigma_g_nt_per_m=sigma_g,
                         observable=bool(significant and sig <= self.par.max_sigma_pos_m), G_est=self.G.copy())

    def _on_return_start(self):
        self._n, self._y = 0, None

    def command(self):
        par = self.par
        r_dr = np.linalg.norm(self.p[:2])
        if not self.info["homing"]:
            if self.info["observable"] and r_dr < par.r_switch_m:
                self.info["homing"] = True
                self._n, self._y = 0, None          # restart averaging at the switch
            else:
                return self._dr_return_command()
        # magnetic homing: hover and average, then steer on the averaged fix
        if self._acq_t < par.acquire_s:
            self._acq_t += self.dt
            return np.zeros(2)
        self._homing_t += self.dt
        r = np.linalg.norm(self.x_mag)
        if r < par.hover_tol_m * 2:
            self._arrived_s += self.dt
            if self._arrived_s >= 10.0:
                self.done = True
        else:
            self._arrived_s = 0.0
        if self._homing_t > par.homing_timeout_s:
            self.done = True
        v = -par.homing_gain * self.x_mag
        s = np.linalg.norm(v)
        return v if s <= par.homing_speed else v * par.homing_speed / s


NAVIGATORS = {"imu_only": INSNavigator, "heading_aided": HeadingAidedNavigator,
              "geomag_a": GeoMagANavigator}
