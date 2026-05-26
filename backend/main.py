import logging
import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from services.execution import execute_btc_paper_trade
from services.journal import close_all_open_paper_trades, get_paper_performance
from services.market_data import demo_btc_market_data, fetch_btc_market_data
from services.paper_trading import close_paper_trade, list_paper_trades, open_paper_trade
from services.risk import evaluate_trade_risk
from services.strategy import generate_btc_strategy_signal


logger = logging.getLogger("ai_trading_mvp.backend")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))

FAKE_STARTING_BALANCE = 10000.0
TRADING_MODE = "paper"
SERVICE_STATUS: dict[str, object] = {
    "initialized": False,
    "mode": TRADING_MODE,
    "dependencies": {},
}


def validate_service_dependencies() -> dict[str, object]:
    dependencies = {
        "market_data.fetch_btc_market_data": fetch_btc_market_data,
        "market_data.demo_btc_market_data": demo_btc_market_data,
        "strategy.generate_btc_strategy_signal": generate_btc_strategy_signal,
        "risk.evaluate_trade_risk": evaluate_trade_risk,
        "journal.get_paper_performance": get_paper_performance,
        "journal.close_all_open_paper_trades": close_all_open_paper_trades,
        "paper_trading.list_paper_trades": list_paper_trades,
        "paper_trading.open_paper_trade": open_paper_trade,
        "paper_trading.close_paper_trade": close_paper_trade,
        "execution.execute_btc_paper_trade": execute_btc_paper_trade,
    }
    missing = [name for name, dependency in dependencies.items() if not callable(dependency)]

    if missing:
        raise RuntimeError(f"Backend service dependency validation failed: {', '.join(missing)}")

    return {
        "initialized": True,
        "mode": TRADING_MODE,
        "dependencies": {name: "ok" for name in sorted(dependencies)},
    }


SERVICE_STATUS.update(validate_service_dependencies())


@asynccontextmanager
async def lifespan(_: FastAPI):
    SERVICE_STATUS.update(validate_service_dependencies())
    logger.info("Backend services initialized: %s", SERVICE_STATUS["dependencies"])
    yield


app = FastAPI(
    title="AI Trading MVP Backend",
    description="Paper-trading only MVP API. No real-money trading or broker integrations.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ALLOW_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001",
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    source: Literal["live", "fallback"] = "live"
    warning: str | None = None


class StrategySignal(BaseModel):
    symbol: str
    decision: Literal["BUY", "SELL", "WAIT"]
    confidence: float
    entry_price: float | None
    stop_loss: float | None
    take_profit: float | None
    reason: str
    timestamp: str
    source: Literal["live", "fallback"] = "live"
    warning: str | None = None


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
    source: Literal["live", "fallback"] = "live"
    warning: str | None = None


class ExecutionResult(BaseModel):
    status: Literal["opened", "rejected"]
    reason: str
    opened_trade: bool
    mode: Literal["paper"]
    trade: Trade | None = None


class AutoExecutionResponse(BaseModel):
    strategy_signal: StrategySignal
    risk_evaluation: RiskEvaluation
    execution_result: ExecutionResult
    trade_id: str | None
    timestamp: str
    mode: Literal["paper"]


class PerformanceSummary(BaseModel):
    total_trades: int
    open_trades: int
    closed_trades: int
    wins: int
    losses: int
    win_rate: float
    total_pnl: float
    average_pnl: float


class JournalPerformance(BaseModel):
    performance_summary: PerformanceSummary
    recent_trades: list[Trade]
    timestamp: str
    mode: Literal["paper"]
    source: Literal["live", "fallback"] = "live"
    warning: str | None = None


class JournalCloseAllResponse(BaseModel):
    closed_count: int
    closed_trades: list[Trade]
    performance_summary: PerformanceSummary
    timestamp: str
    mode: Literal["paper"]
    source: Literal["live", "fallback"] = "live"
    warning: str | None = None


class ApiError(BaseModel):
    error: str
    message: str
    mode: Literal["paper"]
    path: str | None = None


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    logger.warning("Request validation failed on %s: %s", request.url.path, exc.errors())
    return JSONResponse(
        status_code=422,
        content=ApiError(
            error="validation_error",
            message="Request payload failed validation.",
            mode=TRADING_MODE,
            path=request.url.path,
        ).model_dump(),
    )


@app.exception_handler(ResponseValidationError)
async def response_validation_exception_handler(request: Request, exc: ResponseValidationError) -> JSONResponse:
    logger.exception("Response validation failed on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content=ApiError(
            error="response_validation_error",
            message="Backend response failed schema validation.",
            mode=TRADING_MODE,
            path=request.url.path,
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled backend error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content=ApiError(
            error="internal_error",
            message="Backend service unavailable.",
            mode=TRADING_MODE,
            path=request.url.path,
        ).model_dump(),
    )


@app.get("/")
def health_check() -> dict[str, object]:
    return {"status": "ok", "mode": TRADING_MODE, "services": SERVICE_STATUS}


@app.get("/account", response_model=Account)
def get_account() -> Account:
    return Account(balance=FAKE_STARTING_BALANCE, currency="USD", mode="paper")


@app.get("/trades", response_model=list[Trade])
def get_trades() -> list[dict]:
    return list_paper_trades()


@app.get("/market/btc", response_model=MarketData)
def get_btc_market_data() -> dict[str, str | float]:
    # The market data agent only reads public Binance data and never places
    # orders, keeping this backend strictly paper-trading only.
    return fetch_btc_market_data()


@app.get("/strategy/btc", response_model=StrategySignal)
def get_btc_strategy_signal() -> dict[str, str | float | None]:
    return generate_btc_strategy_signal()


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


@app.post("/execute/btc", response_model=AutoExecutionResponse)
def execute_btc() -> dict:
    return execute_btc_paper_trade()


@app.get("/journal/performance", response_model=JournalPerformance)
def get_journal_performance() -> dict:
    return get_paper_performance()


@app.post("/journal/close-all", response_model=JournalCloseAllResponse)
def close_all_journal_trades() -> dict:
    return close_all_open_paper_trades()


@app.post("/trades/open", response_model=Trade)
def open_trade(request: OpenTradeRequest) -> dict:
    return open_paper_trade(
        symbol=request.symbol,
        side=request.side,
        quantity=request.quantity,
        entry_price=request.entry_price,
    )


@app.post("/trades/close", response_model=Trade)
def close_trade(request: CloseTradeRequest) -> dict:
    trade = next(
        (
            item
            for item in list_paper_trades()
            if item["id"] == request.trade_id
        ),
        None,
    )

    if trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")

    if trade["status"] == "closed":
        raise HTTPException(status_code=400, detail="Trade is already closed")

    closed_trade = close_paper_trade(request.trade_id, request.exit_price)
    if closed_trade is None:
        raise HTTPException(status_code=404, detail="Trade not found")

    return closed_trade
