import pandas as pd


def load_customers_csv(file_path):
    df = pd.read_csv(file_path)

    required_columns = [
        "customer_id",
        "average_order_value",
        "purchase_frequency",
        "customer_lifetime",
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(f"Missing column: {column}")

    return df