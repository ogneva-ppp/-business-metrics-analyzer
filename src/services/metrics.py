def _validate_non_negative(value: float, name: str) -> None:
    if value < 0:
        raise ValueError(f"{name} cannot be negative")


def calculate_ltv(
    average_order_value: float,
    purchase_frequency: float,
    customer_lifetime: float,
) -> float:

    _validate_non_negative(average_order_value, "average_order_value")
    _validate_non_negative(purchase_frequency, "purchase_frequency")
    _validate_non_negative(customer_lifetime, "customer_lifetime")

    return average_order_value * purchase_frequency * customer_lifetime