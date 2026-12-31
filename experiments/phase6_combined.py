"""Combined test: every modelled problem at once, at 1 km.

Flow error: body-fixed bias (0.2 m/s spread) plus a north/east bias of varying size,
which turning round cannot cancel. Magnetometer: 200 nT offset that follows motor
current, corrected by a spin and a current sensor. Return: turn round, retrace.
All error sizes are assumptions. Not modelled: wind, soft iron, dropouts, delay.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.spatial import cKDTree

from env.fields import wmm_background, wire_field
from sensors.calibration import Calibration
from sensors.imu import IMU, IMU_GRADES
from sensors.magnetometer import GRADES, Magnetometer
from vehicle import trajectories as traj
from vehicle.dynamics import G_UP, Vehicle, VehicleSpec, Wind, WindSpec
from vehicle.rotation import exp_so3

DT, BLOCK = 0.05, 20          # 20 Hz sensors, one breadcrumb / filter update per second
N_PART = 600
SUCCESS_M = 50.0

# median dipole moment (A m^2); 0 = produces no static field
MATERIALS = {
    "steel_structure": 3000.0, "reinforced_concrete": 1000.0, "steel_vehicle": 300.0,
    "iron_rich_rock": 500.0, "permanent_magnet": 5.0,
    "aluminium": 0.0, "copper": 0.0, "wood": 0.0, "plastic": 0.0, "plain_concrete": 0.0,
}
SCENES = {
    "mixed": list(MATERIALS) + ["dc_cable"],
    "ferrous": ["steel_structure", "reinforced_concrete", "steel_vehicle"],
    "rock_magnet": ["iron_rich_rock", "permanent_magnet"],
    "cables": ["dc_cable"],
    "non_magnetic": ["aluminium", "copper", "wood", "plastic", "plain_concrete"],
}


class Scene:
    def __init__(self, kind, b0, rng, n_objects=300, half=500.0, max_cables=6):
        pos, mom, self.cables = [], [], []
        e = b0 / np.linalg.norm(b0)
        for name in rng.choice(SCENES[kind], n_objects):
            xy = rng.uniform(-half, half, 2)
            if name == "dc_cable":
                if len(self.cables) < max_cables:
                    a = rng.uniform(0, np.pi)
                    self.cables.append((np.r_[xy, 0.0], np.r_[np.cos(a), np.sin(a), 0.0],
                                        rng.uniform(10, 80)))
                continue
            m = MATERIALS[name] * rng.lognormal(0, 0.7)
            if m > 0:
                d = rng.normal(size=3)
                d = 0.6 * e + 0.4 * d / np.linalg.norm(d)     # induced + remanent
                pos.append(np.r_[xy, 0.0])
                mom.append(m * d / np.linalg.norm(d))
        self.pos = np.array(pos).reshape(-1, 3)
        self.mom = np.array(mom).reshape(-1, 3)
        self.b0 = b0

    def field(self, p):
        r = p - self.pos
        d = np.linalg.norm(r, axis=1)[:, None]
        mr = np.sum(self.mom * r, axis=1)[:, None]
        b = self.b0 + 100.0 * np.sum(3 * mr * r / d**5 - self.mom / d**3, axis=0)
        for point, u, current in self.cables:
            b = b + wire_field(p, point, u, current)
        return b


def run_trial(job):
    scene_kind, alt, grade, imu_grade, mode, use_mag, seed, dist, q_mult, conf, density, every, seq, beta, frame, turn, offset, comp = job
    s_scene, s_mag, s_imu, s_path, s_pf, s_off = np.random.SeedSequence(seed).spawn(6)
    b0 = wmm_background(3.0, 101.6, 0.05, 2026.96)
    scene = Scene(scene_kind, b0, np.random.default_rng(s_scene),
                  n_objects=int(300 * density * (dist / 500)**2), half=dist,
                  max_cables=int(6 * density))
    mag = Magnetometer(GRADES[grade], seed=s_mag)
    imu = IMU(IMU_GRADES[imu_grade], DT, seed=s_imu)
    cal = Calibration.perfect(mag)
    veh = Vehicle(np.array([0.0, 0.0, alt]), DT, VehicleSpec(),
                  Wind(WindSpec(), DT, np.random.default_rng(0)))
    rng = np.random.default_rng(s_pf)

    o = np.random.default_rng(s_off).normal(size=3)
    o = offset * o / np.linalg.norm(o)                     # leftover offset, body frame (nT)
    o_hat, last = np.zeros(3), {}
    noise = np.random.default_rng(np.random.SeedSequence([seed, 77]))
    gain, gust = 1 + noise.normal(0, 0.03), [0.0]

    def current(speed):                                    # (true, measured), hover = 1
        k = np.exp(-DT / 2.0)
        gust[0] = k * gust[0] + 0.1 * np.sqrt(1 - k * k) * noise.normal()
        c = 1 + 0.3 * (speed / 8.0)**2 + gust[0]
        return c, c * gain + noise.normal(0, 0.02)

    def signal(m, Rm, cm):
        m = m - o_hat * (cm if comp == "current" else 1.0)
        z = [np.linalg.norm(m) - np.linalg.norm(b0)] if mode == "mag" else Rm @ m - b0
        return np.asarray(z, float)

    R, p, v, bg = veh.R.copy(), veh.p[:2].copy(), np.zeros(2), np.zeros(3)

    scale = 1 + rng.normal(0, 0.05)
    bias = np.r_[rng.normal(0, 0.2, 2), 0.0]
    bias_w = np.r_[rng.normal(0, 1.0, 2), 0.0]

    def step(cmd, hold_yaw=False):
        nonlocal R, p, v
        tr = veh.step(cmd, hold_yaw=hold_yaw)
        gyro, accel = imu.measure(tr["omega_b"], tr["f_b"])
        c, cm = current(np.linalg.norm(cmd))
        m = cal.apply(mag.measure(scene.field(tr["p"]), tr["R"])[0]) + o * c
        R = R @ exp_so3((gyro - bg) * DT)
        a = (R @ accel - G_UP)[:2]
        true_v = np.r_[(tr["p"] - step.last)[:2] / DT, 0.0]
        step.last = tr["p"].copy()
        err = bias + tr["R"].T @ (frame * bias_w)         # frame = north/east spread, m/s
        v = (R @ (scale * (tr["R"].T @ true_v) + rng.normal(0, 0.5, 3) + err))[:2]
        p = p + v * DT
        last["m"], last["R"], last["cm"] = m, R.copy(), cm
        return signal(m, R, cm)

    step.last = veh.p.copy()
    # ground alignment (30 s): estimate gyro bias
    gyros = [imu.measure(np.zeros(3), R.T @ G_UP)[0] for _ in range(600)]
    bg = np.mean(gyros, axis=0)

    # outbound: record breadcrumbs
    cmds = traj.random_walk_outbound(dist, 8.0, 45.0, DT, np.random.default_rng(s_path))
    raw, ps = [], []
    for c in cmds:
        step(c)
        raw.append((last["m"], last["R"], last["cm"]))
        ps.append(p.copy())

    if comp != "none":                                     # 360 degrees on the spot
        rate, ms, Rs, cs = 2 * np.pi / 10.0, [], [], []
        for _ in range(int(10.0 / DT)):
            veh.R = exp_so3(np.array([0.0, 0.0, rate * DT])) @ veh.R
            gyro, _a = imu.measure(veh.R.T @ np.array([0.0, 0.0, rate]), veh.R.T @ G_UP)
            R = R @ exp_so3((gyro - bg) * DT)
            c, cm = current(0.0)
            ms.append(cal.apply(mag.measure(scene.field(veh.p), veh.R)[0]) + o * c)
            cs.append(cm if comp == "current" else 1.0)
            Rs.append(R.copy())
        # vertical offset left out: it cannot be separated from the field by a level spin
        A = np.vstack([np.hstack([Ri.T, ci * np.eye(3)[:, :2]]) for Ri, ci in zip(Rs, cs)])
        sol = np.linalg.lstsq(A, np.concatenate(ms), rcond=None)[0]
        o_hat = np.r_[sol[3:5], 0.0]

    # breadcrumbs, built after the spin so they are corrected too
    zs_all = [signal(*r) for r in raw]
    crumbs_p, crumbs_z = [np.zeros(2)], [zs_all[0]]
    for n in range(BLOCK, len(raw) + 1, every):
        crumbs_p.append(np.mean(ps[n - BLOCK:n], axis=0))
        crumbs_z.append(np.mean(zs_all[n - BLOCK:n], axis=0))
    P, Z = np.array(crumbs_p), np.array(crumbs_z)

    sz = GRADES[grade].sigma_z_nT or GRADES[grade].sigma_nT
    sigma = sz / np.sqrt(BLOCK) * np.sqrt(2)               # trail and live readings
    k_c = max(BLOCK // every, 1)                           # crumbs per second of flight
    tree = cKDTree(P)
    informative = use_mag and np.max(np.std(Z, axis=0)) > 2 * sigma
    slope = np.median(np.linalg.norm(np.diff(Z[::k_c], axis=0), axis=1)
                      / np.maximum(np.linalg.norm(np.diff(P[::k_c], axis=0), axis=1), 1.0))
    window = []                                            # last `seq` (reading, INS position)

    # return: particle filter over [position, velocity, acceleration bias]
    q = 1.0 if imu_grade == "tactical" else 8.0          # filter noise matched to IMU grade
    X = np.zeros((N_PART, 6))
    X[:, :2] = p + rng.normal(0, 5 * q, (N_PART, 2))
    X[:, 2:4] = v + rng.normal(0, 0.2 * q, (N_PART, 2))
    X[:, 4:] = rng.normal(0, 0.005 * q, (N_PART, 2))
    est, progress = p.copy(), len(P) - 1
    zs, v_prev, p_prev = [], v.copy(), p.copy()
    W = np.full(N_PART, 1.0 / N_PART)                      # weights carry over until resampling

    for k in range(int((dist / 4 + 75) / DT)):
        # follow the trail backwards from the estimated position
        lo = max(progress - 6 * k_c, 0)
        progress = lo + int(np.argmin(np.linalg.norm(P[lo:progress + 1] - est, axis=1)))
        d = P[max(progress - 3 * k_c, 0)] - est
        r = np.linalg.norm(d)
        if progress <= 3 * k_c and np.linalg.norm(est) < 5.0:
            break
        zs.append(step(min(8.0, 0.5 * r) * d / max(r, 1e-6), hold_yaw=not turn))
        if len(zs) < BLOCK:
            est = est + (X[:, 2:4].mean(axis=0)) * DT
            continue

        T = BLOCK * DT
        dv = v - v_prev                                    # INS increments this block
        dp = p - p_prev - v_prev * T
        X[:, :2] += p - p_prev + rng.normal(0, 0.5, (N_PART, 2))
        X[:, 2:4] = v
        X[:, 4:] = 0
        v_prev, p_prev = v.copy(), p.copy()
        z = np.mean(zs, axis=0)
        zs = []
        w = W
        if informative:
            window.append((z, p.copy(), v.copy()))
            del window[:-seq]
            # score each particle on the whole recent track, not just the latest reading
            total = 0.0
            for age, (zt, pt, _) in enumerate(reversed(window)):
                tau = age * T
                past = X[:, :2] - (p - pt) - (X[:, 2:4] - v) * tau
                dn, near = tree.query(past, k=3)
                wt = 1.0 / (dn + 1.0)
                pred = np.sum(Z[near] * wt[..., None], axis=1) / wt.sum(axis=1)[:, None]
                s2 = sigma**2 + (slope * dn[:, 0])**2      # trust the map less away from it
                total = total - 0.5 * np.sum((zt - pred)**2, axis=1) / s2 - 0.5 * len(zt) * np.log(s2)
            ll = total * beta / len(window)**0.5
            lik = np.exp(ll - ll.max())                    # tempered: errors are correlated
            # use the match only if it singles out few enough particles (conf=1: always)
            if lik.sum()**2 / np.sum(lik**2) < conf * N_PART:
                w = W * (lik + 1e-12)
                w = w / w.sum()
        W = w
        est = w @ X[:, :2]
        if 1.0 / np.sum(w**2) < N_PART / 2:                # systematic resampling
            u = (rng.random() + np.arange(N_PART)) / N_PART
            X = X[np.minimum(np.searchsorted(np.cumsum(w), u), N_PART - 1)]
            W = np.full(N_PART, 1.0 / N_PART)

    return float(np.hypot(*veh.p[:2]))


def run(scene, alt, grade, mode="mag", use_mag=True, imu="tactical", n=100, workers=4, dist=500.0,
        q_mult=1.0, conf=1.0, first_seed=0, density=1.0, every=20, seq=1, beta=0.5,
        frame=0.0, turn=True, offset=0.0, comp="none"):
    jobs = [(scene, alt, grade, imu, mode, use_mag, s, dist, q_mult, conf, density, every, seq, beta, frame, turn, offset, comp)
            for s in range(first_seed, first_seed + n)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return np.array(list(ex.map(run_trial, jobs, chunksize=2)))


def report(label, e):
    print(f"{label:38s} median {np.median(e):7.1f} m   95th {np.percentile(e, 95):7.1f} m   "
          f"within {SUCCESS_M:.0f} m {100 * np.mean(e <= SUCCESS_M):3.0f}%", flush=True)


if __name__ == "__main__":
    base = dict(scene="mixed", alt=30, mode="vec", dist=1000.0, n=200, first_seed=7000,
                conf=0.4, turn=True, offset=200.0, comp="current")
    log = open("phase6_combined_results.txt", "a", encoding="utf-8")

    def case(label, **kw):
        e = run(**base, **kw)
        report(label, e)
        log.write(f"{label} | {np.median(e):.1f} | {np.percentile(e, 95):.1f} | "
                  f"{100 * np.mean(e <= SUCCESS_M):.0f}\n")
        log.flush()

    for world in (0.0, 0.05, 0.1, 0.2):
        case(f"NE {world:.2f}  flow only", grade="ideal", use_mag=False, frame=world)
        for grade in ("good", "ideal"):
            case(f"NE {world:.2f}  + crumbs, {grade}", grade=grade, frame=world)