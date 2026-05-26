from typing import Literal


Decision = Literal["BUY", "SELL", "WAIT"]

MIN_CONFIDENCE = 0.65
MIN_RISK_REWARD_RATIO = 1.5
MAX_RISK_PERCENT = 1
TRADING_MODE = "paper"


def _result(
    approved: bool,
    reason: str,
    risk_reward_ratio: float | None,
) -> dict[str, bool | str | float | int | None]:
    return {
        "approved": approved,
        "reason": reason,
        "risk_reward_ratio": risk_reward_ratio,
        "max_risk_percent": MAX_RISK_PERCENT,
        "mode": TRADING_MODE,
        "source": "live",
        "warning": None,
    }


def _calculate_risk_reward_ratio(
    decision: Decision,
    entry_price: float,
    stop_loss: float,
    take_profit: float,
) -> float:
    if decision == "BUY":
        risk = entry_price - stop_loss
        reward = take_profit - entry_price
    else:
        risk = stop_loss - entry_price
        reward = entry_price - take_profit

    if risk <= 0 or reward <= 0:
        return 0.0

    return round(reward / risk, 2)


def evaluate_trade_risk(
    symbol: str,
    decision: Decision,
    confidence: float,
    entry_price: float | None,
    stop_loss: float | None,
    take_profit: float | None,
) -> dict[str, bool | str | float | int | None]:
    """Evaluate a paper-trading signal before any fake trade is opened."""
    risk_reward_ratio: float | None = None

    if decision == "WAIT":
        return _result(False, "WAIT decisions are not tradeable", risk_reward_ratio)

    if entry_price is None:
        return _result(False, "Entry price is required", risk_reward_ratio)

    if stop_loss is not None and take_profit is not None:
        risk_reward_ratio = _calculate_risk_reward_ratio(
            decision,
            entry_price,
            stop_loss,
            take_profit,
        )

    if confidence < MIN_CONFIDENCE:
        return _result(False, "Confidence too low", risk_reward_ratio)

    if stop_loss is None:
        return _result(False, "Stop loss is required", risk_reward_ratio)

    if take_profit is None:
        return _result(False, "Take profit is required", risk_reward_ratio)

    if risk_reward_ratio < MIN_RISK_REWARD_RATIO:
        return _result(False, "Risk/reward ratio too low", risk_reward_ratio)

    return _result(True, f"{symbol.upper()} risk checks passed for paper trading", risk_reward_ratio)
