import asyncio
import time
from decimal import Decimal

import httpx
import respx

from src.infrastructure.external.async_rates import (
    fetch_rate,
    fetch_rates_concurrently,
)


PAIRS = [
    ("USD", "EUR"),
    ("USD", "GBP"),
    ("USD", "JPY"),
    ("USD", "CHF"),
    ("USD", "CAD"),
]


async def mock_response(request):
    # Имитируем задержку внешнего API в 0,5 секунды.
    await asyncio.sleep(0.5)

    target = request.url.params["to"]

    return httpx.Response(
        200,
        json={"rates": {target: 1.25}},
    )


async def fetch_rates_sequentially(
    pairs: list[tuple[str, str]],
) -> dict[str, Decimal]:

    results = {}

    async with httpx.AsyncClient(timeout=5.0) as client:
        for base, target in pairs:
            results[f"{base}/{target}"] = await fetch_rate(
                client, base, target
            )

    return results


async def main():
    with respx.mock:
        respx.get(
            "https://api.frankfurter.app/latest"
        ).mock(side_effect=mock_response)

        start = time.perf_counter()

        sequential_result = await fetch_rates_sequentially(
            PAIRS
        )

        sequential_time = time.perf_counter() - start

        start = time.perf_counter()

        concurrent_result = await fetch_rates_concurrently(
            PAIRS
        )

        concurrent_time = time.perf_counter() - start

        assert sequential_result == concurrent_result

        speedup = sequential_time / concurrent_time

        print("Number of requests:", len(PAIRS))
        print(f"Sequential time: {sequential_time:.4f} s")
        print(f"Concurrent time: {concurrent_time:.4f} s")
        print(f"Speedup: {speedup:.2f}x")
        print("Results are identical:", True)


if __name__ == "__main__":
    asyncio.run(main())