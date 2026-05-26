from datetime import datetime, timezone

from services.paper_trading import close_paper_trade, list_paper_trades


TRADING_MODE = "paper"
RECENT_TRADE_LIMIT = 10


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _closed_trades(trades: list[dict]) -> list[dict]:
    return [trade for trade in trades if trade["status"] == "closed"]


def _calculate_summary(trades: list[dict]) -> dict:
    closed = _closed_trades(trades)
    pnl_values = [float(trade["pnl"]) for trade in closed if trade["pnl"] is not None]
    wins = len([pnl for pnl in pnl_values if pnl > 0])
    losses = len([pnl for pnl in pnl_values if pnl < 0])
    total_pnl = round(float(sum(pnl_values)), 2)
    closed_count = len(closed)

    return {
        "total_trades": len(trades),
        "open_trades": len([trade for trade in trades if trade["status"] == "open"]),
        "closed_trades": closed_count,
        "wins": wins,
        "losses": losses,
        "win_rate": round((wins / closed_count) * 100, 2) if closed_count else 0.0,
        "total_pnl": total_pnl,
        "average_pnl": round(total_pnl / closed_count, 2) if closed_count else 0.0,
    }


def get_paper_performance() -> dict:
    """Return Trade Journal Agent performance for in-memory paper trades only."""
    trades = list_paper_trades()

    return {
        "performance_summary": _calculate_summary(trades),
        "recent_trades": trades[-RECENT_TRADE_LIMIT:],
        "timestamp": _utc_timestamp(),
        "mode": TRADING_MODE,
        "source": "live",
        "warning": None,
    }


def _simulate_exit_price(trade: dict) -> float:
    seed = sum(ord(character) for character in trade["id"])
    movement_percent = ((seed % 7) - 3) / 100
    if movement_percent == 0:
        movement_percent = 0.01

    exit_price = trade["entry_price"] * (1 + movement_percent)
    return round(exit_price, 2)


def close_all_open_paper_trades() -> dict:
    """Close every open paper trade using simulated exit prices."""
    open_trades = [
        trade
        for trade in list_paper_trades()
        if trade["status"] == "open" and trade["mode"] == TRADING_MODE
    ]
    closed_trades = []

    for trade in open_trades:
        exit_price = _simulate_exit_price(trade)
        closed_trade = close_paper_trade(trade["id"], exit_price)
        if closed_trade is not None:
            closed_trades.append(closed_trade)

    return {
        "closed_count": len(closed_trades),
        "closed_trades": closed_trades,
        "performance_summary": _calculate_summary(list_paper_trades()),
        "timestamp": _utc_timestamp(),
        "mode": TRADING_MODE,
        "source": "live",
        "warning": None,
    }
