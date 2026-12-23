import json
import pytest

from src.services.ltv_report import build_ltv_report


@pytest.fixture
def customers_csv(tmp_path):
    csv_file = tmp_path / "customers.csv"

    csv_file.write_text(
        "customer_id,average_order_value,"
        "purchase_frequency,customer_lifetime\n"
        "C001,1000,2,3\n"
        "C002,1500,4,2\n"
        "C003,800,1,0\n",
        encoding="utf-8"
    )

    return csv_file


@pytest.mark.integration
def test_ltv_report_pipeline(customers_csv, tmp_path):
    report_path = tmp_path / "ltv_report.json"

    result = build_ltv_report(customers_csv, report_path)

    assert report_path.exists()

    report = json.loads(
        report_path.read_text(encoding="utf-8")
    )

    assert report == result
    assert report["customer_count"] == 3
    assert report["total_ltv"] == pytest.approx(18000)
    assert report["average_ltv"] == pytest.approx(6000)

    assert report["customers"][0]["ltv"] == 6000
    assert report["customers"][1]["ltv"] == 12000
    assert report["customers"][2]["ltv"] == 0


@pytest.mark.integration
def test_invalid_customer_data(tmp_path):
    csv_file = tmp_path / "invalid_customers.csv"

    csv_file.write_text(
        "customer_id,average_order_value,"
        "purchase_frequency,customer_lifetime\n"
        "C004,1000,-2,3\n",
        encoding="utf-8"
    )

    report_path = tmp_path / "report.json"

    with pytest.raises(ValueError):
        build_ltv_report(csv_file, report_path)

    assert not report_path.exists()