from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from services.market_data import MarketDataError, fetch_btc_market_data
from services.risk import evaluate_trade_risk
from services.strategy import generate_btc_strategy_signal


app = FastAPI(
    title="AI Trading MVP Backend",
    description="Paper-trading only MVP API. No real-money trading or broker integrations.",
    version="0.1.0",
)

FAKE_STARTING_BALANCE = 10000.0

trades: list[dict] = []


class Account(BaseModel):
    balance: float
    currency: str
    mode: Literal["paper"]


class OpenTradeRequest(BaseModel):
    symbol: str = Field(..., min_length=1, examples=["AAPL"])
    side: Literal["buy", "sell"]
    quantity: float = Field(..., gt=0, examples=[1])
    entry_price: float = Field(..., gt=0, examples=[185.25])


class CloseTradeRequest(BaseModel):
    trade_id: str = Field(..., examples=["trade-id"])
    exit_price: float = Field(..., gt=0, examples=[190.0])


class Trade(BaseModel):
    id: str
    symbol: str
    side: Literal["buy", "sell"]
    quantity: float
    entry_price: float
    exit_price: float | None
    status: Literal["open", "closed"]
    opened_at: str
    closed_at: str | None
    pnl: float | None
    mode: Literal["paper"]


class MarketData(BaseModel):
    symbol: str
    current_price: float
    price_change: float
    price_change_percent: float
    volume_24h: float
    timestamp: str


class StrategySignal(BaseModel):
    symbol: str
    decision: Literal["BUY", "SELL", "WAIT"]
    confidence: float
    entry_price: float | None
    stop_loss: float | None
    take_profit: float | None
    reason: str
    timestamp: str


class RiskEvaluationRequest(BaseModel):
    symbol: str = Field(..., min_length=1, examples=["BTCUSDT"])
    decision: Literal["BUY", "SELL", "WAIT"]
    confidence: float = Field(..., ge=0, le=1, examples=[0.72])
    entry_price: float = Field(..., gt=0, examples=[69000.0])
    stop_loss: float | None = Field(None, gt=0, examples=[67620.0])
    take_profit: float | None = Field(None, gt=0, examples=[71760.0])


class RiskEvaluation(BaseModel):
    approved: bool
    reason: str
    risk_reward_ratio: float | None
    max_risk_percent: int
    mode: Literal["paper"]


@app.get("/")
def health_check() -> dict[str, str]:
    return {"status": "ok", "mode": "paper"}


@app.get("/account", response_model=Account)
def get_account() -> Account:
    return Account(balance=FAKE_STARTING_BALANCE, currency="USD", mode="paper")


@app.get("/trades", response_model=list[Trade])
def get_trades() -> list[dict]:
    return trades


@app.get("/market/btc", response_model=MarketData)
def get_btc_market_data() -> dict[str, str | float]:
    try:
        # The market data agent only reads public Binance data and never places
        # orders, keeping this backend strictly paper-trading only.
        return fetch_btc_market_data()
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/strategy/btc", response_model=StrategySignal)
def get_btc_strategy_signal() -> dict[str, str | float | None]:
    try:
        return generate_btc_strategy_signal()
    except MarketDataError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/risk/evaluate", response_model=RiskEvaluation)
def evaluate_risk(request: RiskEvaluationRequest) -> dict:
    return evaluate_trade_risk(
        symbol=request.symbol,
        decision=request.decision,
        confidence=request.confidence,
        entry_price=request.entry_price,
        stop_loss=request.stop_loss,
        take_profit=request.take_profit,
    )


@app.post("/trades/open", response_model=Trade)
def open_trade(request: OpenTradeRequest) -> dict:
    trade = {
        "id": str(uuid4()),
        "symbol": request.symbol.upper(),
        "side": request.side,
        "quantity": request.quantity,
        "entry_price": request.entry_price,
        "exit_price": None,
        "status": "open",
        "opened_at": datetime.now(timezone.utc).isoformat(),
        "closed_at": None,
        "pnl": None,
        "mode": "paper",
    }
    trades.append(trade)
    return trade


@app.post("/trades/close", response_model=Trade)
def close_trade(request: CloseTradeRequest) -> dict:
    trade = next((item for item in trades if item["id"] == request.trade_id), None)

    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")

    if trade["status"] == "closed":
        raise HTTPException(status_code=400, detail="Trade is already closed")

    if trade["side"] == "buy":
        pnl = (request.exit_price - trade["entry_price"]) * trade["quantity"]
    else:
        pnl = (trade["entry_price"] - request.exit_price) * trade["quantity"]

    trade["exit_price"] = request.exit_price
    trade["status"] = "closed"
    trade["closed_at"] = datetime.now(timezone.utc).isoformat()
    trade["pnl"] = round(pnl, 2)

    return trade
