import re
from decimal import Decimal

from src.domain.exceptions import ValidationError
from src.models.kpi import Kpi
from src.uow import UnitOfWork


MONTH_PATTERN = r"[0-9]{4}-(0[1-9]|1[0-2])"

FORMULAS = {
    "revenue": "SUM(revenue)",
    "cost": "SUM(cost)",
    "profitability": "(revenue - cost) / revenue * 100",
    "avg_check": "revenue / SUM(orders_count)",
}


class KpiService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def calculate_for_month(self, month: str) -> dict[str, Decimal]:
        if not re.fullmatch(MONTH_PATTERN, month):
            raise ValidationError(
                "Укажи месяц в формате YYYY-MM",
                field="month",
            )

        zero = Decimal("0.00")
        cents = Decimal("0.01")

        with self.uow:
            revenue = self.uow.sales.total_revenue(month)
            cost = self.uow.sales.total_cost(month)
            orders = self.uow.sales.total_orders(month)

            profitability = (
                ((revenue - cost) / revenue * 100).quantize(cents)
                if revenue > 0 else zero
            )
            avg_check = (
                (revenue / orders).quantize(cents)
                if orders > 0 else zero
            )

            metrics = {
                "revenue": revenue,
                "cost": cost,
                "profitability": profitability,
                "avg_check": avg_check,
            }

            self.uow.kpi.ensure_settings(FORMULAS)
            for name, value in metrics.items():
                self.uow.kpi.upsert(
                    Kpi(period=month, metric_name=name, value=value)
                )

        return metrics
