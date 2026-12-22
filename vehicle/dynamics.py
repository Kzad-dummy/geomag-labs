"""Kinematic vehicle truth model with attitude and wind. ENU, SI units.

Air-relative velocity tracks the commanded velocity through a first-order lag with an
acceleration limit. Ground velocity = air velocity + wind. Attitude follows a
thrust-vector (quadrotor) rule: body z along the specific force, yaw slewed toward the
heading of the commanded velocity. Body axes are x forward, y left, z up (FLU), and
R_body_to_enu has the body axes as its columns, matching Magnetometer.measure.

The accelerometer senses only the commanded (air-relative) acceleration: wind gusts do
not appear in the specific force. This is why IMU dead reckoning cannot see wind drift.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from vehicle.rotation import log_so3, cross3

G_MS2 = 9.80665
G_UP = np.array([0.0, 0.0, G_MS2])


@dataclass(frozen=True)
class WindSpec:
    mean_enu: tuple = (0.0, 0.0, 0.0)   # m/s (vertical part is ignored)
    sigma: float = 0.0                  # m/s, 1-sigma of horizontal gust per axis
    tau: float = 20.0                   # s, gust correlation time (first-order Gauss-Markov)


@dataclass(frozen=True)
class VehicleSpec:
    tau_v: float = 1.0                  # s, velocity-tracking lag
    a_max: float = 3.0                  # m/s^2, horizontal acceleration limit
    yaw_rate_max: float = np.pi / 2     # rad/s


class Wind:
    def __init__(self, spec: WindSpec, dt: float, rng):
        self.spec, self.dt, self.rng = spec, dt, rng
        self.mean = np.array([spec.mean_enu[0], spec.mean_enu[1], 0.0])
        self.gust = np.zeros(3)
        if spec.sigma > 0:                      # start in the stationary distribution
            self.gust[:2] = spec.sigma * rng.normal(size=2)

    def step(self):
        s = self.spec
        if s.sigma > 0:
            a = np.exp(-self.dt / s.tau)
            self.gust[:2] = a * self.gust[:2] + s.sigma * np.sqrt(1 - a * a) * self.rng.normal(size=2)
        return self.mean + self.gust


def attitude_from_force(f_enu, yaw):
    z = f_enu / np.sqrt(f_enu @ f_enu)
    xc = np.array([np.cos(yaw), np.sin(yaw), 0.0])
    y = cross3(z, xc)
    y /= np.sqrt(y @ y)
    x = cross3(y, z)
    return np.column_stack([x, y, z])


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


class Vehicle:
    def __init__(self, p0, dt, spec: VehicleSpec, wind: Wind, yaw0=0.0):
        self.dt, self.spec, self.wind = dt, spec, wind
        self.p = np.array(p0, float)
        self.v_air = np.zeros(3)
        self.yaw = yaw0
        self.R = attitude_from_force(G_UP, yaw0)
        self.w = wind.mean.copy()
        self.v_ground = self.v_air + self.w

    def step(self, v_cmd, hold_yaw=False):
        """Advance one step. Returns dict of truth: p, v_ground, R, f_enu, omega_b, wind."""
        s, dt = self.spec, self.dt
        v_cmd = np.array([v_cmd[0], v_cmd[1], 0.0], float)
        a = (v_cmd - self.v_air) / s.tau_v
        an = np.linalg.norm(a)
        if an > s.a_max:
            a *= s.a_max / an
        self.v_air = self.v_air + a * dt
        self.w = self.wind.step()
        self.v_ground = self.v_air + self.w
        self.p = self.p + self.v_ground * dt

        if not hold_yaw and np.hypot(v_cmd[0], v_cmd[1]) > 0.3:
            target = np.arctan2(v_cmd[1], v_cmd[0])
            dpsi = np.clip(_wrap(target - self.yaw), -s.yaw_rate_max * dt, s.yaw_rate_max * dt)
            self.yaw = _wrap(self.yaw + dpsi)

        f = a + G_UP
        R_new = attitude_from_force(f, self.yaw)
        omega_b = log_so3(self.R.T @ R_new) / dt
        self.R = R_new
        return dict(p=self.p.copy(), v_ground=self.v_ground.copy(), R=R_new, f_enu=f,
                    f_b=R_new.T @ f, omega_b=omega_b, wind=self.w.copy())
