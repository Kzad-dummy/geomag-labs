from experiments.phase6_breadcrumbs import run, report

if __name__ == "__main__":
    for dist in (1000.0, 2000.0):
        report(f"{dist:.0f} m  INS only", run("mixed", 30, "ideal", use_mag=False, dist=dist))
        for mode in ("mag", "vec"):
            report(f"{dist:.0f} m  {mode}", run("mixed", 30, "ideal", mode, dist=dist))