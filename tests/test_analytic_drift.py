import numpy as np
from experiments.vv_analytic_drift import hover_drift, monte_carlo_sigma, DT
from vehicle.dynamics import G_MS2


def test_accel_bias_gives_half_b_t_squared():
    T, b = 60.0, 0.01
    d = hover_drift(T, accel_bias=[b, 0, 0])
    assert np.isclose(d[0], 0.5 * b * T * (T + DT), rtol=1e-3) and abs(d[1]) < 1e-6


def test_gyro_bias_gives_g_b_t_cubed_over_6():
    T, b = 60.0, 1e-4
    d = hover_drift(T, gyro_bias=[b, 0, 0])
    assert np.isclose(d[1], -G_MS2 * b * T**3 / 6, rtol=0.01) and abs(d[0]) < 1e-3


def test_accel_white_noise_gives_velocity_random_walk():
    T, N = 20.0, 0.01
    s = monte_carlo_sigma(T, 150, accel_noise=N)
    assert np.allclose(s, N * np.sqrt(T**3 / 3), rtol=0.2)


def test_gyro_white_noise_gives_angle_random_walk_drift():
    T, N = 20.0, 1e-3
    s = monte_carlo_sigma(T, 150, gyro_noise=N)
    assert np.allclose(s, G_MS2 * N * np.sqrt(T**5 / 20), rtol=0.2)
