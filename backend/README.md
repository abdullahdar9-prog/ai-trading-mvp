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

## Endpoints

- `GET /` - health check
- `GET /account` - fake paper account balance
- `GET /market/btc` - live BTCUSDT price and 24h volume from Binance public API
- `GET /strategy/btc` - rule-based BTCUSDT paper-trading signal
- `POST /risk/evaluate` - paper-trading risk management approval check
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
