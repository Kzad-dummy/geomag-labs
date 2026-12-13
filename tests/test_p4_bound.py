import numpy as np
import pytest
from env import p4_bound as p4

def test_rayleigh_factors():
    assert p4.CEP50_FACTOR == pytest.approx(1.1774, abs=1e-3)
    assert p4.R95_FACTOR == pytest.approx(2.4477, abs=1e-3)

def test_worked_example_step1():
    assert p4.sigma_position(5.0, 0.05) == pytest.approx(100.0)

def test_neff_averaging():
    assert p4.sigma_position(5.0, 0.05, n_eff=4) == pytest.approx(50.0)

# Results table in the P4 doc, in nT/km
@pytest.mark.parametrize("sb, expected", [(1, 3.9), (5, 19.6), (10, 39.2)])
def test_table_cep_goal(sb, expected):
    g = p4.nt_per_m_to_nt_per_km(p4.required_gradient_cep(sb))
    assert g == pytest.approx(expected, abs=0.1)

@pytest.mark.parametrize("sb, rc, expected", [
    (1, 50, 49), (5, 50, 245), (10, 50, 490),
    (1, 100, 24), (5, 100, 122), (10, 100, 245),
    (1, 200, 12), (5, 200, 61), (10, 200, 122)])
def test_table_capture_goal(sb, rc, expected):
    g = p4.nt_per_m_to_nt_per_km(p4.required_gradient_capture(sb, rc))
    assert g == pytest.approx(expected, abs=0.5)  # doc table is rounded

def test_round_trip():
    g = p4.required_gradient_capture(5.0, 100.0)
    assert p4.r95(p4.sigma_position(5.0, g)) == pytest.approx(100.0)

def test_zero_gradient_fails_loudly():
    assert p4.sigma_position(5.0, 0.0) == np.inf

def test_effective_gradient_is_weaker_axis():
    G = np.array([[0.1, 0.0], [0.0, 0.02], [0.0, 0.0]])  # nT/m
    assert p4.effective_gradient(G) == pytest.approx(0.02)

def test_crlb_matches_scalar_formula_for_isotropic_case():
    G = np.array([[0.05, 0.0], [0.0, 0.05], [0.0, 0.0]])
    cov = p4.fisher_position_cov(G, 5.0)
    assert np.sqrt(cov[0, 0]) == pytest.approx(100.0)

def test_crlb_singular_gradient():
    G = np.array([[0.05, 0.0], [0.0, 0.0], [0.0, 0.0]])
    assert np.isinf(p4.fisher_position_cov(G, 5.0)).all()