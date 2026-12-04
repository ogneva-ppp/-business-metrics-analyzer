from decimal import Decimal

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from src.domain.exceptions import ExternalServiceError


class RateClient:
    BASE_URL = "https://api.frankfurter.app"

    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, max=4),
        retry=retry_if_exception_type(httpx.TransportError),
        reraise=True,
    )
    def _fetch_rate(
        self, from_currency: str, to_currency: str
    ) -> Decimal:
        response = httpx.get(
            f"{self.BASE_URL}/latest",
            params={
                "from": from_currency,
                "to": to_currency,
            },
            timeout=self.timeout,
        )

        response.raise_for_status()
        data = response.json()

        return Decimal(str(data["rates"][to_currency]))

    def get_rate(
        self, from_currency: str, to_currency: str
    ) -> Decimal:
        try:
            return self._fetch_rate(
                from_currency, to_currency
            )
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise ExternalServiceError(
                f"Ошибка получения курса: {exc}"
            ) from exc