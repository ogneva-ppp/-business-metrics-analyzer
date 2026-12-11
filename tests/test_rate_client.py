from decimal import Decimal

import httpx
import pytest
import respx
from httpx import Response

from src.domain.exceptions import ExternalServiceError
from src.infrastructure.external.rate_client import RateClient


@respx.mock
def test_get_rate_success():
    route = respx.get(
        "https://api.frankfurter.app/latest"
    ).mock(
        return_value=Response(
            200,
            json={"rates": {"RUB": 92.5}},
        )
    )

    client = RateClient()

    assert client.get_rate("USD", "RUB") == Decimal("92.5")
    assert route.call_count == 1


@respx.mock
def test_get_rate_retry_then_fail():
    route = respx.get(
        "https://api.frankfurter.app/latest"
    ).mock(
        side_effect=httpx.ConnectError("network")
    )

    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "RUB")

    assert route.call_count == 3


@respx.mock
def test_get_rate_http_error():
    route = respx.get(
        "https://api.frankfurter.app/latest"
    ).mock(
        return_value=Response(400)
    )

    with pytest.raises(ExternalServiceError):
        RateClient().get_rate("USD", "RUB")

    assert route.call_count == 1