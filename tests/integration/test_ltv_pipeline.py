import pytest

from src.services.loader import load_customers_csv
from src.services.metrics import calculate_ltv
from src.services.report import build_ltv_report


@pytest.mark.integration
def test_full_ltv_pipeline(tmp_path):

    # Arrange — подготовка временного CSV-файла
    csv_content = """customer_id,average_order_value,purchase_frequency,customer_lifetime
1,1000,4,3
2,1500,2,5
3,2000,3,2
"""

    csv_file = tmp_path / "customers.csv"
    csv_file.write_text(csv_content, encoding="utf-8")

    # Act — загрузка данных и расчёт метрик
    df = load_customers_csv(csv_file)

    ltv_values = [
        calculate_ltv(
            row.average_order_value,
            row.purchase_frequency,
            row.customer_lifetime,
        )
        for row in df.itertuples()
    ]

    report = build_ltv_report(ltv_values)

    # Assert — проверка итогового отчёта
    assert report["customers_count"] == 3
    assert report["total_ltv"] == pytest.approx(39000.0)
    assert report["average_ltv"] == pytest.approx(13000.0)
    assert report["max_ltv"] == pytest.approx(15000.0)
    assert report["min_ltv"] == pytest.approx(12000.0)