import math

def _validate_parameter(value: float, name: str) -> None:
    if not math.isfinite(value) or value < 0:
        raise ValueError(
            f"{name} must be finite and non-negative"
        )

def calculate_ltv(
    average_order_value: float,
    purchase_frequency: float,
    customer_lifetime: float
) -> float:
    """Calculate Customer Lifetime Value."""

    _validate_parameter(average_order_value, "average_order_value")
    _validate_parameter(purchase_frequency, "purchase_frequency")
    _validate_parameter(customer_lifetime, "customer_lifetime")

    return (
        average_order_value
        * purchase_frequency
        * customer_lifetime
    )