import numpy as np
import pytest
from env import fields as F
from env import p4_bound as p4

B0 = F.ned_from_fid(41934.0, -9.17, 0.04)

def test_fid_to_enu_preserves_magnitude_and_inclination():
    b = F.ned_from_fid(41934.0, -9.17, 0.04)
    assert np.linalg.norm(b) == pytest.approx(41934.0)
    assert b[2] == pytest.approx(41934.0 * np.sin(np.radians(9.17)))  # negative inclination -> up
    assert b[1] > 0 and abs(b[0]) < 100                               # mostly north

def test_background_only_is_uniform_with_zero_gradient():
    env = F.MagneticEnvironment(B0)
    assert np.allclose(env.field([100, 200, 5]), B0)
    assert np.allclose(env.jacobian([100, 200, 5]), 0)

def test_dipole_on_axis_is_2km_over_r3():
    m = np.array([0.0, 0.0, 1000.0])
    for r in (10.0, 20.0, 40.0):
        b = F.dipole_field([0, 0, r], m)
        assert b[2] == pytest.approx(2 * F.K_DIPOLE * 1000.0 / r**3)

def test_dipole_falls_off_as_inverse_cube():
    m = np.array([300.0, 100.0, -200.0])
    d = np.array([1.0, 2.0, 2.0]) / 3.0
    b1 = np.linalg.norm(F.dipole_field(10 * d, m))
    b2 = np.linalg.norm(F.dipole_field(20 * d, m))
    assert b1 / b2 == pytest.approx(8.0)

def test_dipole_equatorial_is_minus_km_over_r3():
    m = np.array([0.0, 0.0, 1000.0])
    b = F.dipole_field([20.0, 0, 0], m)
    assert b[2] == pytest.approx(-F.K_DIPOLE * 1000.0 / 20.0**3)

def test_analytic_gradient_matches_numerical():
    rng = np.random.default_rng(1)
    p, m = F.random_dipole_anomalies(rng, 5, 300.0, 500.0)
    G = np.array([[0.002, 0.001, 0.0], [0.001, -0.001, 0.0005], [0.0, 0.0005, -0.001]]) * 1000
    env = F.MagneticEnvironment(B0, G, p, m)
    for pos in ([0, 0, 0], [50, -80, 10], [-120, 90, 30]):
        assert np.allclose(env.jacobian(pos), env.numerical_jacobian(pos), rtol=1e-4, atol=1e-7)

def test_jacobian_symmetric_and_traceless():
    rng = np.random.default_rng(2)
    p, m = F.random_dipole_anomalies(rng, 8, 300.0, 500.0)
    J = F.MagneticEnvironment(B0, None, p, m).jacobian([10, 20, 3])
    assert np.allclose(J, J.T, atol=1e-10)
    assert abs(np.trace(J)) < 1e-10

def test_regional_gradient_linear_field():
    G = np.array([[0, 2.0, 0], [2.0, 0, 0], [0, 0, 0]])  # nT/km, symmetric traceless
    env = F.MagneticEnvironment(B0, G)
    d = env.field([1000, 0, 0]) - env.field([0, 0, 0])
    assert np.allclose(d, [0.0, 2.0, 0.0])               # 2 nT per km

def test_nonphysical_gradient_rejected():
    with pytest.raises(ValueError):
        F.MagneticEnvironment(B0, np.diag([1.0, 1.0, 1.0]))   # nonzero trace

def test_superposition():
    m = np.array([0.0, 0.0, 500.0]); p = np.array([[100.0, 0.0, 0.0]])
    env = F.MagneticEnvironment(B0, None, p, [m])
    pos = np.array([0.0, 0.0, 0.0])
    assert np.allclose(env.field(pos), B0 + F.dipole_field(pos - p[0], m))

def test_feeds_p4_bound():
    G_nt_per_km = np.array([[0, 5.0, 0], [5.0, 0, 0], [0, 0, 0]])
    env = F.MagneticEnvironment(B0, G_nt_per_km)
    g_eff = p4.effective_gradient(env.horizontal_jacobian([0, 0, 0]))
    assert g_eff == pytest.approx(0.005)     # nT/m

def test_matches_wmm_when_available():
    pytest.importorskip("pygeomag")
    b = F.wmm_background(3.0, 101.6, 0.05, 2026.95)
    assert np.linalg.norm(b) == pytest.approx(41934.0, abs=50)


# ---- Phase 1 additions: power lines, buried dipoles, time, contrasting sites ----
def test_wire_field_magnitude_and_direction():
    b = F.wire_field([10.0, 0, 0], [0, 0, 0], [0, 1, 0], 1.0)   # wire along +N, 10 m east
    assert np.linalg.norm(b) == pytest.approx(F.K_WIRE * 1.0 / 10.0)   # 20 nT
    assert np.dot(b, [0, 1, 0]) == pytest.approx(0.0, abs=1e-9)         # perpendicular to wire
    assert np.dot(b, [1, 0, 0]) == pytest.approx(0.0, abs=1e-9)         # perpendicular to radius

def test_wire_field_falls_as_inverse_distance():
    b1 = np.linalg.norm(F.wire_field([10, 0, 0], [0, 0, 0], [0, 1, 0], 5.0))
    b2 = np.linalg.norm(F.wire_field([20, 0, 0], [0, 0, 0], [0, 1, 0], 5.0))
    assert b1 / b2 == pytest.approx(2.0)

def test_power_line_is_ac_and_zero_mean():
    env = F.MagneticEnvironment(B0, power_lines=[([30, 0, 0], [0, 1, 0], 100.0)])
    ts = np.arange(0, 0.02, 0.0001)                      # one 50 Hz cycle
    d = np.array([env.field([0, 0, 0], t) - B0 for t in ts])
    assert np.allclose(d.mean(axis=0), 0, atol=0.5)
    assert np.linalg.norm(d, axis=1).max() == pytest.approx(F.K_WIRE * 100.0 / 30.0, rel=0.01)

def test_static_jacobian_ignores_ac_term():
    env = F.MagneticEnvironment(B0, power_lines=[([30, 0, 0], [0, 1, 0], 100.0)])
    assert np.allclose(env.jacobian([0, 0, 0]), 0)

def test_deeper_dipoles_give_smoother_field():
    rng = np.random.default_rng(3)
    xs = np.linspace(-200, 200, 81)
    roughness = {}
    for depth in (5.0, 60.0):
        p, m = F.random_buried_dipoles(np.random.default_rng(3), 6, 300.0, depth, 500.0)
        env = F.MagneticEnvironment(B0, None, p, m)
        prof = np.array([np.linalg.norm(env.field([x, 0, 0]) - B0) for x in xs])
        roughness[depth] = np.std(np.diff(prof)) / (np.std(prof) + 1e-12)
    assert roughness[5.0] > roughness[60.0]

def test_contrasting_latitudes_have_different_field_geometry():
    pytest.importorskip("pygeomag")
    from pygeomag import GeoMag
    gm = GeoMag()
    eq = gm.calculate(glat=3.0, glon=101.6, alt=0.05, time=2026.95)
    mid = gm.calculate(glat=45.4, glon=-75.7, alt=0.05, time=2026.95)
    hi = gm.calculate(glat=69.6, glon=18.9, alt=0.05, time=2026.95)
    assert abs(eq.i) < 20 and abs(mid.i) > 60 and abs(hi.i) > 75
    assert eq.f < mid.f < hi.f