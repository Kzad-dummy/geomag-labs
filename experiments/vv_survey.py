import numpy as np
from experiments.monte_carlo import run_batch
from experiments.run_one import SimConfig, DEFAULT_GRADIENT_NT_PER_KM
from nav.ins import NavParams

if __name__ == "__main__":
    for k in (3, 1):
        G = tuple(map(tuple, np.array(DEFAULT_GRADIENT_NT_PER_KM) * k))
        for half in (20, 50, 100):
            cfg = SimConfig(imu_grade="tactical", calibration="perfect",
                            regional_gradient_nt_per_km=G,
                            survey_half_side_m=half,
                            nav=NavParams(map_mode="survey"))
            r = run_batch(cfg, range(200), n_workers=4)
            print(k, half * 2, round(np.median(r["err"]), 1),
                  round(np.percentile(r["err"], 95), 1), r["homing"].mean(), flush=True)