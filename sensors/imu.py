"""IMU sensor model (gyro + accelerometer). SI units. See docs/assumptions.md (A41+).

Per axis:  y = (1 + sf) * x + b(t) + n
  sf      fixed scale-factor error, N(0, scale_err^2)
  b(t)    turn-on bias N(0, turn_on^2) + random walk with density bias_rw
  n       white noise with density `noise` (per sample sigma = noise / sqrt(dt))
No cross-axis coupling, no g-sensitivity, no temperature dependence.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
import numpy as np

D2R = np.pi / 180.0


@dataclass(frozen=True)
class IMUGrade:
    name: str
    gyro_noise: float        # rad/s/sqrt(Hz)
    gyro_bias_rw: float      # rad/s/sqrt(s)   (rate random walk)
    gyro_turn_on: float      # rad/s, 1-sigma residual turn-on bias
    gyro_scale_err: float    # fractional, 1-sigma
    accel_noise: float       # m/s^2/sqrt(Hz)
    accel_bias_rw: float     # m/s^2/sqrt(s)
    accel_turn_on: float     # m/s^2, 1-sigma residual turn-on bias
    accel_scale_err: float   # fractional, 1-sigma


# PLACEHOLDER values (BMI088-class noise densities from memory; the rest are
# engineering estimates). Mark VERIFY in assumptions.md.
IMU_GRADES = {
    "consumer": IMUGrade("consumer (BMI088-class)",
                         0.014 * D2R, 1.0e-6, 0.2 * D2R, 0.005,
                         175e-6 * 9.80665, 1.0e-4, 0.01, 0.005),
    "tactical": IMUGrade("tactical (placeholder)",
                         0.0008 * D2R, 1.0e-8, 0.005 * D2R, 1.0e-4,
                         20e-6 * 9.80665, 1.0e-6, 1.0e-3, 1.0e-4),
}


def ideal_imu(grade: IMUGrade, **overrides) -> IMUGrade:
    """Copy of a grade with chosen terms overridden (use zeros for isolated tests)."""
    return replace(grade, **overrides)


ZERO_IMU = dict(gyro_noise=0.0, gyro_bias_rw=0.0, gyro_turn_on=0.0, gyro_scale_err=0.0,
                accel_noise=0.0, accel_bias_rw=0.0, accel_turn_on=0.0, accel_scale_err=0.0)


class IMU:
    """One physical IMU instance: fixed errors drawn once, bias walks and noise per sample."""

    def __init__(self, grade: IMUGrade, dt: float, seed=0):
        self.grade, self.dt = grade, dt
        self.rng = np.random.default_rng(seed)
        g = grade
        self.sf_g = 1.0 + self.rng.normal(0, g.gyro_scale_err, 3)
        self.sf_a = 1.0 + self.rng.normal(0, g.accel_scale_err, 3)
        self.bg = self.rng.normal(0, g.gyro_turn_on, 3)
        self.ba = self.rng.normal(0, g.accel_turn_on, 3)

    def measure(self, omega_b, f_b):
        """True body rate (rad/s) and specific force (m/s^2) -> (gyro, accel) readings."""
        g, dt, rng = self.grade, self.dt, self.rng
        self.bg = self.bg + g.gyro_bias_rw * np.sqrt(dt) * rng.normal(size=3)
        self.ba = self.ba + g.accel_bias_rw * np.sqrt(dt) * rng.normal(size=3)
        gyro = self.sf_g * omega_b + self.bg + (g.gyro_noise / np.sqrt(dt)) * rng.normal(size=3)
        accel = self.sf_a * f_b + self.ba + (g.accel_noise / np.sqrt(dt)) * rng.normal(size=3)
        return gyro, accel
