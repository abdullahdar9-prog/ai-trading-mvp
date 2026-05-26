from datetime import datetime, timezone
from typing import Literal

from services.market_data import fetch_btc_market_data


Decision = Literal["BUY", "SELL", "WAIT"]

BULLISH_THRESHOLD_PERCENT = 0.25
BEARISH_THRESHOLD_PERCENT = -0.25
STOP_LOSS_PERCENT = 0.02
TAKE_PROFIT_PERCENT = 0.04


def _confidence_from_move(price_change_percent: float) -> float:
    """Convert a 24h percentage move into a bounded paper-trading confidence."""
    confidence = 0.5 + min(abs(price_change_percent), 5.0) / 10
    return round(min(confidence, 0.95), 2)


def generate_btc_strategy_signal() -> dict[str, str | float | None]:
    """Generate a rule-based BTCUSDT paper-trading signal from market data."""
    market_data = fetch_btc_market_data()
    symbol = str(market_data["symbol"])
    current_price = float(market_data["current_price"])
    price_change_percent = float(market_data.get("price_change_percent", 0.0))
    source = str(market_data.get("source", "live"))
    warning = market_data.get("warning")

    decision: Decision
    entry_price: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None

    if price_change_percent >= BULLISH_THRESHOLD_PERCENT:
        decision = "BUY"
        entry_price = current_price
        stop_loss = round(current_price * (1 - STOP_LOSS_PERCENT), 2)
        take_profit = round(current_price * (1 + TAKE_PROFIT_PERCENT), 2)
        reason = (
            f"Paper trading only: BTCUSDT 24h price movement is bullish "
            f"at {price_change_percent:.2f}%."
        )
    elif price_change_percent <= BEARISH_THRESHOLD_PERCENT:
        decision = "SELL"
        entry_price = current_price
        stop_loss = round(current_price * (1 + STOP_LOSS_PERCENT), 2)
        take_profit = round(current_price * (1 - TAKE_PROFIT_PERCENT), 2)
        reason = (
            f"Paper trading only: BTCUSDT 24h price movement is bearish "
            f"at {price_change_percent:.2f}%."
        )
    else:
        decision = "WAIT"
        reason = (
            f"Paper trading only: BTCUSDT 24h price movement is unclear "
            f"at {price_change_percent:.2f}%."
        )

    return {
        "symbol": symbol,
        "decision": decision,
        "confidence": _confidence_from_move(price_change_percent),
        "entry_price": round(entry_price, 2) if entry_price is not None else None,
        "stop_loss": stop_loss,
        "take_profit": take_profit,
        "reason": reason,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "warning": warning,
    }
