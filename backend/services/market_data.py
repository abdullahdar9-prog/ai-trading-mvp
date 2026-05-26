from datetime import datetime, timezone
from typing import Any

import requests


BINANCE_24HR_TICKER_URL = "https://api.binance.com/api/v3/ticker/24hr"
BTCUSDT_SYMBOL = "BTCUSDT"
REQUEST_TIMEOUT_SECONDS = 10
DEMO_BTC_MARKET_DATA = {
    "symbol": BTCUSDT_SYMBOL,
    "current_price": 69000.0,
    "price_change": 345.0,
    "price_change_percent": 0.5,
    "volume_24h": 12345.0,
}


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
    except requests.RequestException:
        return demo_btc_market_data("Market data provider request failed")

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
            "source": "live",
            "warning": None,
        }
    except (KeyError, TypeError, ValueError):
        return demo_btc_market_data("Market payload could not be parsed")


def demo_btc_market_data(reason: str = "Live market data unavailable") -> dict[str, str | float | None]:
    return {
        **DEMO_BTC_MARKET_DATA,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "fallback",
        "warning": reason,
    }
