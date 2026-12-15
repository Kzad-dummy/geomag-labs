"""Scripted velocity-command profiles (the 'pilot'): launch survey and outbound legs."""
import numpy as np


def hover(duration_s, dt):
    return np.zeros((int(round(duration_s / dt)), 2))


def survey_square(half_side_m, speed, dt):
    """Square survey around home: (0,0)->(L,0)->(L,L)->(-L,L)->(-L,-L)->(L,-L)->(L,0)->(0,0)."""
    L = half_side_m
    wp = np.array([[0, 0], [L, 0], [L, L], [-L, L], [-L, -L], [L, -L], [L, 0], [0, 0]], float)
    return _through_waypoints(wp, speed, dt)


def _through_waypoints(wp, speed, dt):
    cmds = []
    for a, b in zip(wp[:-1], wp[1:]):
        d = b - a
        n = max(1, int(round(np.linalg.norm(d) / speed / dt)))
        cmds.append(np.tile(d / (n * dt), (n, 1)))
    return np.vstack(cmds)


def out_and_back_outbound(distance_m, speed, heading_deg, dt):
    """Straight outbound leg along a compass heading (deg clockwise from North)."""
    h = np.radians(heading_deg)
    u = np.array([np.sin(h), np.cos(h)])
    n = int(round(distance_m / speed / dt))
    return np.tile(speed * u, (n, 1))


def random_walk_outbound(distance_m, speed, heading_deg, dt, rng, turn_sigma_deg_per_sqrt_s=3.0):
    """Winding outbound path: heading performs a random walk. Total path length distance_m."""
    n = int(round(distance_m / speed / dt))
    h = np.radians(heading_deg) + np.cumsum(
        np.radians(turn_sigma_deg_per_sqrt_s) * np.sqrt(dt) * rng.normal(size=n))
    return speed * np.column_stack([np.sin(h), np.cos(h)])
