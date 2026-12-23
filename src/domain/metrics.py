import math


def calculate_ltv(
    average_order_value: float,
    purchase_frequency: float,
    customer_lifetime: float
) -> float:

    if not math.isfinite(average_order_value) or average_order_value < 0:
        raise ValueError("average_order_value must be finite and non-negative")

    if not math.isfinite(purchase_frequency) or purchase_frequency < 0:
        raise ValueError("purchase_frequency must be finite and non-negative")

    if not math.isfinite(customer_lifetime) or customer_lifetime < 0:
        raise ValueError("customer_lifetime must be finite and non-negative")

    return (
        average_order_value
        * purchase_frequency
        * customer_lifetime
    )