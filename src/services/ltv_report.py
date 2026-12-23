import csv
import json
from pathlib import Path

from src.domain.metrics import calculate_ltv


def build_ltv_report(csv_path: Path, report_path: Path) -> dict:
    customers = []

    with open(csv_path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            ltv = calculate_ltv(
                average_order_value=float(row["average_order_value"]),
                purchase_frequency=float(row["purchase_frequency"]),
                customer_lifetime=float(row["customer_lifetime"])
            )

            customers.append({
                "customer_id": row["customer_id"],
                "ltv": ltv
            })

    total_ltv = sum(customer["ltv"] for customer in customers)

    report = {
        "customer_count": len(customers),
        "total_ltv": total_ltv,
        "average_ltv": total_ltv / len(customers) if customers else 0,
        "customers": customers
    }

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    return report