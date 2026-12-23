import pytest
from src.services.metrics import calculate_ltv


# Позитивные и граничные сценарии
@pytest.mark.parametrize(
    "average_order_value, purchase_frequency, customer_lifetime, expected",
    [
        (1000.0, 4, 3, 12000.0),
        (1500.0, 2, 5, 15000.0),
        (150.5, 2.5, 2, 752.5),
        (1000.0, 4, 0, 0.0),
        (1000.0, 0, 3, 0.0),
        (0.0, 4, 3, 0.0),
    ],
)
def test_calculate_ltv(
    average_order_value,
    purchase_frequency,
    customer_lifetime,
    expected,
):
    result = calculate_ltv(
        average_order_value,
        purchase_frequency,
        customer_lifetime,
    )

    assert result == pytest.approx(expected)


# Негативные сценарии
@pytest.mark.parametrize(
    "average_order_value, purchase_frequency, customer_lifetime",
    [
        (-1000.0, 4, 3),
        (1000.0, -4, 3),
        (1000.0, 4, -3),
    ],
)
def test_calculate_ltv_negative_values(
    average_order_value,
    purchase_frequency,
    customer_lifetime,
):
    with pytest.raises(ValueError):
        calculate_ltv(
            average_order_value,
            purchase_frequency,
            customer_lifetime,
        )