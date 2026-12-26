import numpy as np
from experiments.monte_carlo import run_batch
from experiments.run_one import SimConfig
from nav.ins import NavParams

if __name__ == "__main__":
    for imu in ("consumer", "tactical"):
        for method in ("imu_only", "heading_aided", "geomag_a"):
            cfg = SimConfig(method=method, imu_grade=imu, calibration="perfect",
                            nav=NavParams(map_mode="oracle"))
            r = run_batch(cfg, range(200))
            print(imu, method, round(np.median(r["err"]), 1),
                  round(np.percentile(r["err"], 95), 1))

        