import asyncio
from decimal import Decimal

import httpx


BASE_URL = "https://api.frankfurter.app/latest"


async def fetch_rate(
    client: httpx.AsyncClient,
    base: str,
    target: str,
) -> Decimal:
    response = await client.get(
        BASE_URL,
        params={"from": base, "to": target},
    )

    response.raise_for_status()

    return Decimal(str(response.json()["rates"][target]))


async def fetch_rates_concurrently(
    pairs: list[tuple[str, str]],
) -> dict[str, Decimal]:

    async with httpx.AsyncClient(timeout=5.0) as client:

        # return_exceptions=True позволяет сохранить
        # результаты успешных запросов, даже если
        # один из запросов завершился ошибкой.
        results = await asyncio.gather(
            *(
                fetch_rate(client, base, target)
                for base, target in pairs
            ),
            return_exceptions=True,
        )

    output = {}

    for (base, target), result in zip(pairs, results):
        if isinstance(result, Exception):
            output[f"{base}/{target}"] = Decimal("0.00")
        else:
            output[f"{base}/{target}"] = result

    return output