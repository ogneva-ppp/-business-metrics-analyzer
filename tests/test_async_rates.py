from decimal import Decimal

import httpx
import pytest
import respx
from httpx import Response

from src.infrastructure.external.async_rates import (
    fetch_rates_concurrently,
)


@pytest.mark.asyncio
@respx.mock
async def test_fetch_rates_concurrently():
    respx.get(
        "https://api.frankfurter.app/latest"
    ).mock(
        return_value=Response(
            200,
            json={
                "rates": {
                    "RUB": 92.5,
                    "EUR": 0.92,
                }
            },
        )
    )

    result = await fetch_rates_concurrently(
        [("USD", "RUB"), ("USD", "EUR")]
    )

    assert result["USD/RUB"] == Decimal("92.5")
    assert result["USD/EUR"] == Decimal("0.92")


@pytest.mark.asyncio
@respx.mock
async def test_fetch_rates_partial_failure():
    respx.get(
        "https://api.frankfurter.app/latest",
        params={"from": "USD", "to": "EUR"},
    ).mock(
        return_value=Response(
            200,
            json={"rates": {"EUR": 0.92}},
        )
    )

    respx.get(
        "https://api.frankfurter.app/latest",
        params={"from": "USD", "to": "RUB"},
    ).mock(
        side_effect=httpx.ConnectError("network")
    )

    result = await fetch_rates_concurrently(
        [("USD", "EUR"), ("USD", "RUB")]
    )

    assert result["USD/EUR"] == Decimal("0.92")
    assert result["USD/RUB"] == Decimal("0.00")


@pytest.mark.asyncio
async def test_fetch_rates_empty():
    result = await fetch_rates_concurrently([])

    assert result == {}