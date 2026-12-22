# GeoMag Labs - Assumptions Log

Every modelling choice, with its justification and status. This becomes the limitations section of the report.
Status: OK = justified/validated, TUNE = placeholder to calibrate against data, VERIFY = check a source.

## Phase 1 - Magnetic environment

| # | Assumption | Value | Justification | Status |
|---|-----------|-------|---------------|--------|
| A1 | Nominal test site | Puchong, 3.0 N, 101.6 E, 50 m | Home location | OK |
| A2 | Background field model | WMM2025, evaluated 2026-12-13 (decimal year 2026.95) | Standard navigation model | OK |
| A3 | Background values | F ~ 41,934 nT, I ~ -9.2 deg, D ~ 0.04 deg E | pygeomag matches NOAA calculator (D checked; confirm F, I) | OK |
| A4 | Background uniform over test area | Constant vector | Smooth model gradient is tiny over ~1 km; local structure added explicitly | OK |
| A5 | Frame and units | Local ENU, metres; nT; gradients nT/m | Convention | OK |
| A6 | Regional gradient | 3 nT/km (symmetric, traceless matrix) | P4 literature range for main field is about 1-5 nT/km; matrix constrained to a physical (curl-free, divergence-free) field | TUNE |
| A7 | Anomaly sources | Point dipoles, K = 100 nT m^3 per A m^2 | Standard far-field model of ferrous objects | OK |
| A8 | Dipole moment scale | Median 200 A m^2, log-normal (sigma = 1), random direction | Placeholder for cars, rebar, structures | TUNE (use EMAG2 / phone data) |
| A9 | Correlation length control | Dipole burial depth (5-60 m) | A dipole field varies over about its distance from the observer | OK |
| A10 | Power-line interference | Infinite straight wire, 50 Hz sinusoid, K = 200 nT m / A | Malaysian mains is 50 Hz; static Jacobian excludes the AC term | TUNE (peak currents) |
| A11 | No time variation of the main field | Static during flight | Diurnal variation is larger near the magnetic equator; see P4 limitations | VERIFY (add storm/diurnal case in Phase 6) |
| A12 | Flight plane | z = 0 in the ENU frame; sources buried below | Simplification; altitude effects not yet modelled | OK |

## Validation completed
- WMM reference test against NOAA (intensity, inclination, declination).
- Dipole 1/r^3 falloff, on-axis and equatorial analytic values.
- Analytic Jacobian equals numerical central-difference Jacobian; symmetric and traceless.
- Wire field 1/d falloff and orientation; AC term has zero mean.
- Contrasting latitudes (Puchong, Ottawa-area, Tromso-area) give different inclination and intensity.