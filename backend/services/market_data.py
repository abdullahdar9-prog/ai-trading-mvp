from datetime import datetime, timezone
from typing import Any

import requests


BINANCE_24HR_TICKER_URL = "https://api.binance.com/api/v3/ticker/24hr"
BTCUSDT_SYMBOL = "BTCUSDT"
REQUEST_TIMEOUT_SECONDS = 10


class MarketDataError(Exception):
    """Raised when live market data cannot be fetched or parsed."""


def fetch_btc_market_data() -> dict[str, str | float]:
    """Fetch live BTCUSDT market data from Binance's public 24h ticker API."""
    params = {"symbol": BTCUSDT_SYMBOL}

    try:
        # Binance's public ticker endpoint returns the current last price and
        # rolling 24h volume. This reads public market data only.
        response = requests.get(
            BINANCE_24HR_TICKER_URL,
            params=params,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise MarketDataError("Unable to fetch BTCUSDT market data") from exc

    try:
        payload: dict[str, Any] = response.json()

        # Convert numeric strings from Binance into floats so API clients get
        # typed market values instead of exchange-specific string fields.
        return {
            "symbol": payload["symbol"],
            "current_price": float(payload["lastPrice"]),
            "price_change": float(payload["priceChange"]),
            "price_change_percent": float(payload["priceChangePercent"]),
            "volume_24h": float(payload["volume"]),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except (KeyError, TypeError, ValueError) as exc:
        raise MarketDataError("Invalid BTCUSDT market data response") from exc
