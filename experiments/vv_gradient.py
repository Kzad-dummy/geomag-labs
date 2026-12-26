import numpy as np
from experiments.monte_carlo import run_batch
from experiments.run_one import SimConfig, DEFAULT_GRADIENT_NT_PER_KM
from nav.ins import NavParams

if __name__ == "__main__":
    for k in (0.5, 0.25, 0.1):
        G = tuple(map(tuple, np.array(DEFAULT_GRADIENT_NT_PER_KM) * k))
        for gate in (300, 1000):
            cfg = SimConfig(imu_grade="tactical", calibration="perfect",
                            regional_gradient_nt_per_km=G,
                            nav=NavParams(map_mode="oracle", max_sigma_pos_m=gate))
            r = run_batch(cfg, range(200), n_workers=4)
            print(k, gate, round(np.median(r["err"]), 1),
                  round(np.percentile(r["err"], 95), 1), r["homing"].mean(), flush=True)