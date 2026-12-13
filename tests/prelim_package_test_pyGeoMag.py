import pytest
from pygeomag import GeoMag

# Reference values from the NOAA WMM calculator, 2026-12-13
# Puchong: 3.0 N, 101.6 E, 0.05 km
NOAA_F = 41934.0      # nT   <- replace with the NOAA value
NOAA_I = -9.17        # deg  <- replace with the NOAA value
NOAA_D = 0.04         # deg E

def test_wmm_puchong():
    r = GeoMag().calculate(glat=3.0, glon=101.6, alt=0.05, time=2026.95)
    assert r.f == pytest.approx(NOAA_F, abs=50)    # nT
    assert r.i == pytest.approx(NOAA_I, abs=0.1)   # deg
    assert r.d == pytest.approx(NOAA_D, abs=0.1)   # deg