from datetime import datetime, timezone
from typing import Literal

from services.paper_trading import open_paper_trade
from services.risk import evaluate_trade_risk
from services.strategy import generate_btc_strategy_signal


PAPER_BTC_QUANTITY = 0.001
TRADING_MODE = "paper"


def _side_from_decision(decision: str) -> Literal["buy", "sell"]:
    if decision == "SELL":
        return "sell"
    return "buy"


def execute_btc_paper_trade() -> dict:
    """Run strategy, risk, and paper execution for BTCUSDT only."""
    strategy_signal = generate_btc_strategy_signal()
    risk_evaluation = evaluate_trade_risk(
        symbol=strategy_signal["symbol"],
        decision=strategy_signal["decision"],
        confidence=strategy_signal["confidence"],
        entry_price=strategy_signal["entry_price"],
        stop_loss=strategy_signal["stop_loss"],
        take_profit=strategy_signal["take_profit"],
    )

    trade_id = None
    execution_result = {
        "status": "rejected",
        "reason": risk_evaluation["reason"],
        "opened_trade": False,
        "mode": TRADING_MODE,
    }

    if risk_evaluation["approved"]:
        trade = open_paper_trade(
            symbol=strategy_signal["symbol"],
            side=_side_from_decision(str(strategy_signal["decision"])),
            quantity=PAPER_BTC_QUANTITY,
            entry_price=float(strategy_signal["entry_price"]),
        )
        trade_id = trade["id"]
        execution_result = {
            "status": "opened",
            "reason": "Paper trade opened after strategy and risk approval",
            "opened_trade": True,
            "trade": trade,
            "mode": TRADING_MODE,
        }

    return {
        "strategy_signal": strategy_signal,
        "risk_evaluation": risk_evaluation,
        "execution_result": execution_result,
        "trade_id": trade_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": TRADING_MODE,
    }
