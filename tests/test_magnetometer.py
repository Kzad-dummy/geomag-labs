import numpy as np
from sensors.magnetometer import GRADES, Magnetometer, ideal_version

ZERO = dict(sigma_nT=0.0, sigma_z_nT=None, scale_err=0.0, misalign_deg=0.0,
            hard_iron_nT=0.0, soft_iron=0.0, temp_drift_nT_per_C=0.0, lsb_nT=1e-9)
B = np.array([[20000.0, 5000.0, -30000.0]])


def sensor(**kw):
    return Magnetometer(ideal_version(GRADES["good"], **{**ZERO, **kw}), seed=1)


def test_perfect_sensor_returns_input():
    assert np.allclose(sensor().measure(B), B, atol=1e-3)


def test_noise_std_matches_sigma():
    m = sensor(sigma_nT=100.0)
    x = m.measure(np.tile(B, (20000, 1)))
    assert abs(x.std(axis=0).mean() - 100.0) < 3.0


def test_hard_iron_is_a_constant_offset():
    m = sensor(hard_iron_nT=1000.0)
    d = m.measure(B) - B
    assert np.allclose(d, m.b_hard, atol=1e-3)


def test_quantization_step():
    m = sensor(lsb_nT=10.0)
    x = m.measure(B + 3.3)
    assert np.allclose(x / 10.0, np.round(x / 10.0))

def test_temperature_drift_linear():
    m = sensor(temp_drift_nT_per_C=10.0)
    d = m.measure(B, T_C=35.0) - m.measure(B, T_C=25.0)
    assert np.allclose(d, 10.0 * m.b_temp, atol=1e-3)


def test_z_noise_can_differ():
    m = sensor(sigma_nT=100.0, sigma_z_nT=450.0)
    x = m.measure(np.tile(B, (20000, 1)))
    s = x.std(axis=0)
    assert abs(s[0] - 100.0) < 4.0 and abs(s[2] - 450.0) < 15.0


def test_matrix_is_near_identity_for_good_grade():
    m = Magnetometer(GRADES["good"], seed=3)
    assert np.abs(m.M - np.eye(3)).max() < 0.2


def test_grades_are_ordered_by_noise():
    s = [GRADES[k].sigma_nT for k in ("consumer", "good", "ideal")]
    assert s[0] > s[1] > s[2]