import numpy as np
from experiments.monte_carlo import run_batch
from experiments.run_one import SimConfig
from nav.ins import NavParams

if __name__ == "__main__":
    for perfect in (True, False):
        cfg = SimConfig(calibration="perfect", nav=NavParams(map_mode="oracle"),
                        perfect_attitude=perfect)
        r = run_batch(cfg, range(20))
        print(perfect, round(np.median(r["err"]), 1),
              "homing:", r["homing"].mean(), "timed out:", r["timed_out"].mean())