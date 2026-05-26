from datetime import datetime, timezone
from threading import RLock
from typing import Literal
from uuid import uuid4


Side = Literal["buy", "sell"]

TRADING_MODE = "paper"
trades: list[dict] = []
_trades_lock = RLock()


def list_paper_trades() -> list[dict]:
    """Return in-memory paper trades. No broker or real-money APIs are used."""
    with _trades_lock:
        return [trade.copy() for trade in trades]


def open_paper_trade(
    symbol: str,
    side: Side,
    quantity: float,
    entry_price: float,
) -> dict:
    """Open an in-memory paper trade only."""
    trade = {
        "id": str(uuid4()),
        "symbol": symbol.upper(),
        "side": side,
        "quantity": float(quantity),
        "entry_price": float(entry_price),
        "exit_price": None,
        "status": "open",
        "opened_at": datetime.now(timezone.utc).isoformat(),
        "closed_at": None,
        "pnl": None,
        "mode": TRADING_MODE,
    }
    with _trades_lock:
        trades.append(trade)
        return trade.copy()


def close_paper_trade(trade_id: str, exit_price: float) -> dict | None:
    """Close an in-memory paper trade and calculate fake PnL."""
    with _trades_lock:
        trade = next((item for item in trades if item["id"] == trade_id), None)

        if trade is None:
            return None

        exit_value = float(exit_price)
        if trade["side"] == "buy":
            pnl = (exit_value - trade["entry_price"]) * trade["quantity"]
        else:
            pnl = (trade["entry_price"] - exit_value) * trade["quantity"]

        trade["exit_price"] = exit_value
        trade["status"] = "closed"
        trade["closed_at"] = datetime.now(timezone.utc).isoformat()
        trade["pnl"] = round(pnl, 2)

        return trade.copy()
