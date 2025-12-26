# Nerkh Rooz (Telegram Bot + Mini App)

MVP for showing live rates:
- BTC/ETH (USD)
- USDT (Toman)
- 18K Gold (Toman)

## Run on VPS (Ubuntu)
1) Create venv and install deps
2) Run API (uvicorn)
3) Configure Nginx to serve:
   - /miniapp/ (static)
   - /api/ -> FastAPI upstream
4) Run Telegram bot with systemd

## Env
Copy `.env.example` to `.env` and set values:
- BOT_TOKEN
- BASE_URL
- BRS_API_KEY
