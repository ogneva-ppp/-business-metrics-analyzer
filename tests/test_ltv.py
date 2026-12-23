import pytest

from src.domain.metrics import calculate_ltv

def test_calculate_ltv_positive():
    result = calculate_ltv(
        average_order_value=1000,
        purchase_frequency=2,
        customer_lifetime=3
    )

    assert result == pytest.approx(6000)