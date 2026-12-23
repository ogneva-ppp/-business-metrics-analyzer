def build_ltv_report(ltv_values: list[float]) -> dict:
    return {
        "customers_count": len(ltv_values),
        "total_ltv": sum(ltv_values),
        "average_ltv": sum(ltv_values) / len(ltv_values),
        "max_ltv": max(ltv_values),
        "min_ltv": min(ltv_values),
    }