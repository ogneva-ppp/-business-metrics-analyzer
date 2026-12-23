import pytest

from src.domain.metrics import calculate_ltv


def test_calculate_ltv_positive():
    assert calculate_ltv(1000, 2, 3) == pytest.approx(6000)


def test_calculate_ltv_fractional():
    assert calculate_ltv(125.5, 2.5, 1.2) == pytest.approx(376.5)


@pytest.mark.parametrize("aov, frequency, lifetime", [
    (1000, 2, 0),
    (0, 2, 3),
    (1000, 0, 3),
])
def test_calculate_ltv_zero(aov, frequency, lifetime):
    assert calculate_ltv(aov, frequency, lifetime) == 0


@pytest.mark.parametrize("aov, frequency, lifetime", [
    (-1000, 2, 3),
    (1000, -2, 3),
    (1000, 2, -3),
])
def test_calculate_ltv_negative(aov, frequency, lifetime):
    with pytest.raises(ValueError):
        calculate_ltv(aov, frequency, lifetime)


@pytest.mark.parametrize("aov, frequency, lifetime", [
    (float("nan"), 2, 3),
    (1000, float("inf"), 3),
    (1000, 2, float("-inf")),
])
def test_calculate_ltv_non_finite(aov, frequency, lifetime):
    with pytest.raises(ValueError):
        calculate_ltv(aov, frequency, lifetime)