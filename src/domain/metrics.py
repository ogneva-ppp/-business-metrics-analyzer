def calculate_ltv(
    average_order_value: float,
    purchase_frequency: float,
    customer_lifetime: float
) -> float:
    return (
        average_order_value
        * purchase_frequency
        * customer_lifetime
    )