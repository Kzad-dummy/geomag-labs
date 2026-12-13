"""True magnetic environment for the GeoMag simulator (Phase 1).

Frame: local ENU (East, North, Up) in metres, origin at the home point.
Field in nT. Gradients in nT/m internally (nT/km only at the API edge).

Field = uniform background (from WMM)
      + uniform regional gradient (linear term)
      + sum of point-dipole anomalies (ferrous objects).

Every source here is curl-free and divergence-free, so the Jacobian dB/dx must
be symmetric and traceless; the regional gradient is validated against that.
"""
import numpy as np

K_DIPOLE = 100.0  # (mu0 / 4 pi) = 1e-7 T m/A  ->  100 nT m^3 per (A m^2)
K_WIRE = 200.0    # (mu0 / 2 pi) = 2e-7 T m/A  ->  200 nT m per A
MAINS_HZ = 50.0   # Malaysian mains frequency


def ned_from_fid(f, inc_deg, dec_deg):
    """Total intensity F (nT), inclination I (deg, +down), declination D (deg, +east of
    true north) -> field vector in ENU (nT)."""
    i, d = np.radians(inc_deg), np.radians(dec_deg)
    h = f * np.cos(i)
    north, east, down = h * np.cos(d), h * np.sin(d), f * np.sin(i)
    return np.array([east, north, -down])


def wmm_background(glat, glon, alt_km, decimal_year):
    """Background ENU vector from WMM via pygeomag (imported lazily)."""
    from pygeomag import GeoMag
    r = GeoMag().calculate(glat=glat, glon=glon, alt=alt_km, time=decimal_year)
    return ned_from_fid(r.f, r.i, r.d)


def dipole_field(r_vec, m_vec):
    """Field (nT) at displacement r_vec (m) from a dipole of moment m_vec (A m^2)."""
    r_vec, m_vec = np.asarray(r_vec, float), np.asarray(m_vec, float)
    r = np.linalg.norm(r_vec)
    return K_DIPOLE * (3.0 * np.dot(m_vec, r_vec) * r_vec / r**5 - m_vec / r**3)


def dipole_jacobian(r_vec, m_vec):
    """Analytic 3x3 Jacobian dB_i/dx_j (nT/m) of a dipole field."""
    r_vec, m_vec = np.asarray(r_vec, float), np.asarray(m_vec, float)
    r = np.linalg.norm(r_vec)
    mr = np.dot(m_vec, r_vec)
    J = (3.0 * (np.outer(r_vec, m_vec) + np.outer(m_vec, r_vec) + mr * np.eye(3)) / r**5
         - 15.0 * mr * np.outer(r_vec, r_vec) / r**7)
    return K_DIPOLE * J


def wire_field(pos, point, direction, current_a):
    """Field (nT) of an infinite straight wire carrying current_a (A) along `direction`
    through `point`. |B| = K_WIRE * I / d, circulating around the wire."""
    pos, point = np.asarray(pos, float), np.asarray(point, float)
    u = np.asarray(direction, float); u = u / np.linalg.norm(u)
    rho = (pos - point) - np.dot(pos - point, u) * u      # perpendicular offset
    d2 = np.dot(rho, rho)
    return K_WIRE * current_a * np.cross(u, rho) / d2


class MagneticEnvironment:
    def __init__(self, background_enu, regional_gradient_nt_per_km=None,
                 dipole_positions=None, dipole_moments=None, strict=True,
                 power_lines=None, mains_hz=MAINS_HZ):
        self.b0 = np.asarray(background_enu, float)
        g = np.zeros((3, 3)) if regional_gradient_nt_per_km is None \
            else np.asarray(regional_gradient_nt_per_km, float) / 1000.0
        if strict and (not np.allclose(g, g.T, atol=1e-12) or abs(np.trace(g)) > 1e-12):
            raise ValueError("Regional gradient must be symmetric and traceless "
                             "(curl-free, divergence-free field).")
        self.g = g
        self.dp = np.zeros((0, 3)) if dipole_positions is None else np.atleast_2d(dipole_positions).astype(float)
        self.dm = np.zeros((0, 3)) if dipole_moments is None else np.atleast_2d(dipole_moments).astype(float)
        # power_lines: list of (point[3], direction[3], peak_current_A)
        self.lines = [] if power_lines is None else list(power_lines)
        self.mains_hz = mains_hz
        if len(self.dp) != len(self.dm):
            raise ValueError("dipole_positions and dipole_moments must have equal length")

    def field(self, pos, t=0.0):
        """True field vector (nT, ENU) at pos (m, ENU) and time t (s).
        Only the power lines vary with time (AC at mains_hz)."""
        pos = np.asarray(pos, float)
        b = self.b0 + self.g @ pos
        for p, m in zip(self.dp, self.dm):
            b = b + dipole_field(pos - p, m)
        ac = np.sin(2.0 * np.pi * self.mains_hz * t)
        for pt, u, i_peak in self.lines:
            b = b + wire_field(pos, pt, u, i_peak * ac)
        return b

    def jacobian(self, pos):
        """3x3 Jacobian dB/dx (nT/m) at pos. Static sources only: the AC power-line term
        oscillates at mains frequency and is treated as interference, not as signal."""
        pos = np.asarray(pos, float)
        J = self.g.copy()
        for p, m in zip(self.dp, self.dm):
            J = J + dipole_jacobian(pos - p, m)
        return J

    def horizontal_jacobian(self, pos):
        """3x2 Jacobian w.r.t. (East, North): the G matrix used in p4_bound."""
        return self.jacobian(pos)[:, :2]

    def numerical_jacobian(self, pos, h=0.01):
        """Central-difference Jacobian, for validation only."""
        pos = np.asarray(pos, float)
        J = np.zeros((3, 3))
        for j in range(3):
            e = np.zeros(3); e[j] = h
            J[:, j] = (self.field(pos + e, t=0.0) - self.field(pos - e, t=0.0)) / (2 * h)
        return J


def random_dipole_anomalies(rng, n, half_width_m, moment_scale, min_dist_from_origin=20.0,
                            z_range=(-5.0, 5.0)):
    """n random dipoles in a square of half-width half_width_m around home. Moments
    (A m^2) are random-direction with log-normal magnitude (median moment_scale).
    Returns (positions, moments). Keep dipoles away from home so 1/r^3 stays sane."""
    pos = []
    while len(pos) < n:
        p = np.array([rng.uniform(-half_width_m, half_width_m),
                      rng.uniform(-half_width_m, half_width_m),
                      rng.uniform(*z_range)])
        if np.hypot(p[0], p[1]) >= min_dist_from_origin:
            pos.append(p)
    direction = rng.normal(size=(n, 3))
    direction /= np.linalg.norm(direction, axis=1, keepdims=True)
    mag = moment_scale * rng.lognormal(mean=0.0, sigma=1.0, size=(n, 1))
    return np.array(pos).reshape(n, 3), direction * mag


def random_buried_dipoles(rng, n, half_width_m, depth_m, moment_scale):
    """Dipoles buried depth_m below the flight plane (z = -depth_m). A dipole's field
    varies over a length ~ its distance from the observer, so depth_m sets the
    anomaly correlation length: deep -> smooth, shallow -> rough. Moments in A m^2."""
    pos = np.column_stack([rng.uniform(-half_width_m, half_width_m, n),
                           rng.uniform(-half_width_m, half_width_m, n),
                           -depth_m * np.ones(n)])
    direction = rng.normal(size=(n, 3))
    direction /= np.linalg.norm(direction, axis=1, keepdims=True)
    mag = moment_scale * rng.lognormal(0.0, 1.0, size=(n, 1))
    return pos, direction * mag