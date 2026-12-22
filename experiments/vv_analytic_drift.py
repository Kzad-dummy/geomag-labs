"""V&V check: simulated IMU dead-reckoning drift against closed-form results.

A stationary vehicle (hover, attitude known, no gyro-bias compensation) is driven through
the real IMU model and strapdown navigator with ONE error source active at a time:

  accel bias b            : p = 0.5 * b * t^2
  gyro bias b (about x)   : p_y = -g * b * t^3 / 6        (tilt grows linearly, gravity leaks)
  accel white noise N     : sigma_p = N * sqrt(t^3 / 3)   (velocity random walk)
  gyro white noise N      : sigma_p = g * N * sqrt(t^5 / 20)  (per horizontal axis)
"""
import numpy as np
from experiments.run_one import SimConfig  # noqa: F401  (keeps imports consistent)
from sensors.imu import IMU, IMU_GRADES, ideal_imu, ZERO_IMU
from sensors.calibration import Calibration
from vehicle.dynamics import Vehicle, VehicleSpec, Wind, WindSpec, G_MS2
from nav.ins import INSNavigator

DT = 0.05
P0 = np.array([0.0, 0.0, 30.0])


def hover_drift(T, seed=0, accel_bias=None, gyro_bias=None, **grade_overrides):
    """Position error (nav - truth) after T seconds of hover with the given error sources."""
    imu = IMU(ideal_imu(IMU_GRADES["tactical"], **{**ZERO_IMU, **grade_overrides}), DT, seed)
    if accel_bias is not None:
        imu.ba = np.array(accel_bias, float)
    if gyro_bias is not None:
        imu.bg = np.array(gyro_bias, float)
    veh = Vehicle(P0, DT, VehicleSpec(), Wind(WindSpec(), DT, np.random.default_rng(0)))
    nav = INSNavigator(DT, Calibration.identity(), P0, veh.R)
    nav.phase = "outbound"
    one = np.array([1.0, 0.0, 0.0])
    for _ in range(int(round(T / DT))):
        tr = veh.step(np.zeros(2))
        g, a = imu.measure(tr["omega_b"], tr["f_b"])
        nav.update(g, a, one)
    return nav.p - tr["p"]


def monte_carlo_sigma(T, n, **kw):
    e = np.array([hover_drift(T, seed=s, **kw) for s in range(n)])
    return e[:, :2].std(axis=0, ddof=1)      # per horizontal axis


if __name__ == "__main__":
    T = 60.0
    d = hover_drift(T, accel_bias=[0.01, 0, 0])
    print(f"accel bias 0.01 m/s^2, t={T:.0f}s : sim {d[0]:.3f} m   analytic {0.5*0.01*T*(T+DT):.3f} m")
    d = hover_drift(T, gyro_bias=[1e-4, 0, 0])
    print(f"gyro bias 1e-4 rad/s,  t={T:.0f}s : sim {d[1]:.2f} m   analytic {-G_MS2*1e-4*T**3/6:.2f} m")
    T = 30.0
    s = monte_carlo_sigma(T, 300, accel_noise=0.01)
    print(f"accel noise 0.01,      t={T:.0f}s : sim sigma {s.round(3).tolist()} m   analytic {0.01*np.sqrt(T**3/3):.3f} m")
    s = monte_carlo_sigma(T, 300, gyro_noise=1e-3)
    print(f"gyro noise 1e-3,       t={T:.0f}s : sim sigma {s.round(2).tolist()} m   analytic {G_MS2*1e-3*np.sqrt(T**5/20):.2f} m")
