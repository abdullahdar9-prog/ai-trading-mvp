# AI Trading MVP Backend

FastAPI backend for the autonomous AI paper-trading MVP.

This is paper-trading only:

- In-memory storage only
- No database
- No real-money trading
- No broker APIs
- Binance public API is used for read-only BTCUSDT market data only
- Strategy signals are rule-based and paper-trading only
- Risk checks approve or reject paper-trading signals only
- Auto execution opens in-memory paper trades only after risk approval
- Trade Journal Agent summarizes and closes in-memory paper trades only

## Setup

Run these commands from the `backend` folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run

Run this command from the `backend` folder:

```powershell
uvicorn main:app --reload
```

The API will be available at:

- `http://127.0.0.1:8000`
- `http://127.0.0.1:8000/docs`

## Frontend Dashboard

The frontend lives in the repository `frontend` folder and uses Next.js with
Tailwind CSS. It is a dark paper-trading dashboard that reads from the backend
APIs through a local Next.js proxy.

Start the backend first from the `backend` folder:

```powershell
uvicorn main:app --reload
```

Then start the frontend from the `frontend` folder:

```powershell
npm install
npm run dev
```

Open:

- `http://localhost:3000`

By default, the frontend proxies `/api/backend/*` to
`http://127.0.0.1:8000/*`, so no FastAPI CORS change is required for local
development. To point the frontend at another backend URL, set:

```powershell
$env:BACKEND_API_URL="http://127.0.0.1:8000"
npm run dev
```

The dashboard is paper-trading only. It displays live BTC market data, the
rule-based AI strategy signal, journal performance, and in-memory paper trades
from:

- `GET /market/btc`
- `GET /strategy/btc`
- `GET /journal/performance`
- `GET /trades`

Run frontend checks from the `frontend` folder:

```powershell
npm run lint
npm run build
```

## Endpoints

- `GET /` - health check
- `GET /account` - fake paper account balance
- `GET /market/btc` - live BTCUSDT price and 24h volume from Binance public API
- `GET /strategy/btc` - rule-based BTCUSDT paper-trading signal
- `POST /risk/evaluate` - paper-trading risk management approval check
- `POST /execute/btc` - run BTC strategy, risk, and automatic paper execution
- `GET /journal/performance` - paper trade performance summary and recent trades
- `POST /journal/close-all` - close all open paper trades with simulated exit prices
- `GET /trades` - trade history
- `POST /trades/open` - open a fake paper trade
- `POST /trades/close` - close a fake paper trade

## Example Requests

Fetch live BTCUSDT market data:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/market/btc
```

Example response:

```json
{
  "symbol": "BTCUSDT",
  "current_price": 69000.0,
  "price_change": 345.67,
  "price_change_percent": 0.50,
  "volume_24h": 12345.67,
  "timestamp": "2026-05-25T12:00:00+00:00"
}
```

Fetch a rule-based BTCUSDT strategy signal:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/strategy/btc
```

Example BUY/SELL response:

```json
{
  "symbol": "BTCUSDT",
  "decision": "BUY",
  "confidence": 0.55,
  "entry_price": 69000.0,
  "stop_loss": 67620.0,
  "take_profit": 71760.0,
  "reason": "Paper trading only: BTCUSDT 24h price movement is bullish at 0.50%.",
  "timestamp": "2026-05-25T12:00:00+00:00"
}
```

For unclear movement the endpoint returns `WAIT` with `entry_price`, `stop_loss`,
and `take_profit` set to `null`.

Evaluate a paper-trading risk decision:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/risk/evaluate -ContentType "application/json" -Body '{"symbol":"BTCUSDT","decision":"BUY","confidence":0.72,"entry_price":69000,"stop_loss":67620,"take_profit":71760}'
```

Example approved response:

```json
{
  "approved": true,
  "reason": "BTCUSDT risk checks passed for paper trading",
  "risk_reward_ratio": 2.0,
  "max_risk_percent": 1,
  "mode": "paper"
}
```

Example rejected response:

```json
{
  "approved": false,
  "reason": "Confidence too low",
  "risk_reward_ratio": 1.2,
  "max_risk_percent": 1,
  "mode": "paper"
}
```

The risk agent rejects `WAIT` decisions, confidence below `0.65`, missing
`stop_loss`, missing `take_profit`, and risk/reward ratios below `1.5`.
It does not place real orders and does not connect to a broker.

Run automatic BTC paper execution:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/execute/btc
```

If the Strategy Agent returns an approvable `BUY` or `SELL` signal, the Auto
Execution Agent opens one in-memory paper trade for `0.001` BTC and returns the
new trade ID:

```json
{
  "strategy_signal": {
    "symbol": "BTCUSDT",
    "decision": "BUY",
    "confidence": 0.72,
    "entry_price": 69000.0,
    "stop_loss": 67620.0,
    "take_profit": 71760.0,
    "reason": "Paper trading only: BTCUSDT 24h price movement is bullish at 2.20%.",
    "timestamp": "2026-05-25T12:00:00+00:00"
  },
  "risk_evaluation": {
    "approved": true,
    "reason": "BTCUSDT risk checks passed for paper trading",
    "risk_reward_ratio": 2.0,
    "max_risk_percent": 1,
    "mode": "paper"
  },
  "execution_result": {
    "status": "opened",
    "reason": "Paper trade opened after strategy and risk approval",
    "opened_trade": true,
    "trade": {
      "id": "generated-trade-id",
      "symbol": "BTCUSDT",
      "side": "buy",
      "quantity": 0.001,
      "entry_price": 69000.0,
      "exit_price": null,
      "status": "open",
      "opened_at": "2026-05-25T12:00:01+00:00",
      "closed_at": null,
      "pnl": null,
      "mode": "paper"
    },
    "mode": "paper"
  },
  "trade_id": "generated-trade-id",
  "timestamp": "2026-05-25T12:00:01+00:00",
  "mode": "paper"
}
```

If risk rejects the signal, the endpoint returns the rejection reason and does
not open a trade:

```json
{
  "strategy_signal": {
    "symbol": "BTCUSDT",
    "decision": "WAIT",
    "confidence": 0.51,
    "entry_price": null,
    "stop_loss": null,
    "take_profit": null,
    "reason": "Paper trading only: BTCUSDT 24h price movement is unclear at 0.10%.",
    "timestamp": "2026-05-25T12:00:00+00:00"
  },
  "risk_evaluation": {
    "approved": false,
    "reason": "WAIT decisions are not tradeable",
    "risk_reward_ratio": null,
    "max_risk_percent": 1,
    "mode": "paper"
  },
  "execution_result": {
    "status": "rejected",
    "reason": "WAIT decisions are not tradeable",
    "opened_trade": false,
    "mode": "paper"
  },
  "trade_id": null,
  "timestamp": "2026-05-25T12:00:01+00:00",
  "mode": "paper"
}
```

## Test The Strategy Endpoint

Run a syntax check from the repository root:

```powershell
python -m compileall backend\main.py backend\services
```

Start the API from the `backend` folder:

```powershell
uvicorn main:app --reload
```

In a second terminal, call the strategy endpoint:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/strategy/btc
```

Expected result:

- `decision` is one of `BUY`, `SELL`, or `WAIT`
- `symbol` is `BTCUSDT`
- `confidence`, `reason`, and `timestamp` are present
- `BUY` and `SELL` include `entry_price`, `stop_loss`, and `take_profit`
- `WAIT` returns `null` for `entry_price`, `stop_loss`, and `take_profit`
- The response is paper-trading only and does not place orders

## Test The Risk Endpoint

Start the API from the `backend` folder:

```powershell
uvicorn main:app --reload
```

In a second terminal, call the risk endpoint with an approvable signal:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/risk/evaluate -ContentType "application/json" -Body '{"symbol":"BTCUSDT","decision":"BUY","confidence":0.72,"entry_price":69000,"stop_loss":67620,"take_profit":71760}'
```

Expected result:

- `approved` is `true`
- `risk_reward_ratio` is `2.0`
- `max_risk_percent` is `1`
- `mode` is `paper`

Call it with a low-confidence signal:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/risk/evaluate -ContentType "application/json" -Body '{"symbol":"BTCUSDT","decision":"BUY","confidence":0.50,"entry_price":100,"stop_loss":90,"take_profit":112}'
```

Expected result:

- `approved` is `false`
- `reason` is `Confidence too low`
- `risk_reward_ratio` is `1.2`
- `mode` is `paper`

Open a paper trade:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/trades/open -ContentType "application/json" -Body '{"symbol":"AAPL","side":"buy","quantity":1,"entry_price":185.25}'
```

Close a paper trade:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/trades/close -ContentType "application/json" -Body '{"trade_id":"PASTE_TRADE_ID_HERE","exit_price":190.00}'
```

## Test The Auto Execution Endpoint

Run a syntax check from the repository root:

```powershell
python -m compileall backend\main.py backend\services
```

Start the API from the `backend` folder:

```powershell
uvicorn main:app --reload
```

In a second terminal, call the auto execution endpoint:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/execute/btc
```

Expected result:

- `strategy_signal` contains the live BTCUSDT Strategy Agent output
- `risk_evaluation` contains the Risk Agent approval or rejection
- `execution_result.status` is either `opened` or `rejected`
- `trade_id` is populated only when `risk_evaluation.approved` is `true`
- `mode` is always `paper`

Confirm opened trades:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/trades
```

## Test The Trade Journal Agent

Run a syntax check from the repository root:

```powershell
python -m compileall backend\main.py backend\services
```

Start the API from the `backend` folder:

```powershell
uvicorn main:app --reload
```

Open a few paper trades:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/trades/open -ContentType "application/json" -Body '{"symbol":"BTCUSDT","side":"buy","quantity":0.001,"entry_price":69000}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/trades/open -ContentType "application/json" -Body '{"symbol":"ETHUSDT","side":"sell","quantity":0.01,"entry_price":3800}'
```

Fetch journal performance:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/journal/performance
```

Expected result:

- `performance_summary.total_trades` includes all in-memory paper trades
- `open_trades`, `closed_trades`, `wins`, and `losses` are calculated from stored trades
- `win_rate`, `total_pnl`, and `average_pnl` are calculated from closed trades
- `recent_trades` contains the latest paper trades
- `mode` is always `paper`

Close all open paper trades with simulated exit prices:

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/journal/close-all
```

Expected result:

- `closed_count` is the number of open paper trades closed by the request
- each returned trade has `status` set to `closed`
- each returned trade has `exit_price`, `closed_at`, and `pnl`
- `performance_summary` reflects the updated journal totals
- no broker or real-money trading API is used
