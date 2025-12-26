# /opt/nerkh-rooz/app/fetcher.py
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


# -----------------------------
# In-memory state (served by API)
# -----------------------------
state: Dict[str, Any] = {
    "updated_at": None,
    "prev_updated_at": None,
    "prices": {
        "btc_usd": None,
        "eth_usd": None,

        "usdt_tmn": None,
        "usdt_change_pct": None,
        "usdt_unit": "تومان",

        "gold18_tmn": None,
        "gold18_change_pct": None,
        "gold18_unit": "تومان",
    },
    "source_status": {
        "coingecko_ok": False,
        "brs_ok": False,
        "brs_error": None,
    },
}


# -----------------------------
# Helpers
# -----------------------------
def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _http_get_json(url: str, timeout: int = 20, tries: int = 2) -> Any:
    """
    GET JSON with small retry and browser-like headers.
    """
    last_err = None
    for i in range(tries):
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (NerkhRooz/1.0)",
                "Accept": "application/json,text/plain,*/*",
                "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.6,en;q=0.5",
                "Connection": "close",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
            }
            req = Request(url, headers=headers, method="GET")
            with urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw)
        except (URLError, HTTPError, json.JSONDecodeError, ValueError) as e:
            last_err = e
            time.sleep(0.7 * (i + 1))
    raise last_err  # type: ignore


def _find_item(items: Any, symbol: str) -> Optional[dict]:
    if not isinstance(items, list):
        return None
    for it in items:
        if isinstance(it, dict) and it.get("symbol") == symbol:
            return it
    return None


# -----------------------------
# Data Sources
# -----------------------------
COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=bitcoin,ethereum&vs_currencies=usd"
)

BRS_BASE = "https://BrsApi.ir/Api/Market/Gold_Currency.php"

# کلید از EnvironmentFile شما می‌آید:
# /opt/nerkh-rooz/.env  =>  BRS_API_KEY=xxxxx
BRS_KEY = os.getenv("BRS_API_KEY", "").strip()


def _brs_url() -> str:
    return f"{BRS_BASE}?{urlencode({'key': BRS_KEY})}"


# -----------------------------
# Main updater
# -----------------------------
def update_prices() -> Dict[str, Any]:
    """
    Updates `state` safely. Never crashes the server.
    """
    state["prev_updated_at"] = state.get("updated_at")

    prices = dict(state.get("prices", {}))
    state["source_status"]["coingecko_ok"] = False
    state["source_status"]["brs_ok"] = False
    state["source_status"]["brs_error"] = None

    # ---- 1) BTC/ETH from Coingecko
    try:
        cg = _http_get_json(COINGECKO_URL, timeout=15, tries=2)
        btc = cg.get("bitcoin", {}).get("usd")
        eth = cg.get("ethereum", {}).get("usd")

        if btc is not None:
            prices["btc_usd"] = float(btc)
        if eth is not None:
            prices["eth_usd"] = float(eth)

        state["source_status"]["coingecko_ok"] = True
    except Exception as e:
        print("update_prices: coingecko failed:", repr(e))

    # ---- 2) USDT + Gold18 from BrsApi (requires key)
    try:
        if not BRS_KEY:
            raise ValueError("BRS_API_KEY is missing (set it in /opt/nerkh-rooz/.env)")

        brs = _http_get_json(_brs_url(), timeout=20, tries=2)

        # اگر خود API خطا برگشت داد
        if isinstance(brs, dict) and brs.get("successful") is False:
            raise ValueError(
                f"BRS error: {brs.get('message_error')} (code_http={brs.get('code_http')})"
            )

        if not isinstance(brs, dict):
            raise ValueError("BRS response is not a JSON object")

        gold_list = brs.get("gold", [])
        currency_list = brs.get("currency", [])
        crypto_list = brs.get("cryptocurrency", [])

        # Gold 18K
        gold18 = _find_item(gold_list, "IR_GOLD_18K")
        if gold18:
            if gold18.get("price") is not None:
                prices["gold18_tmn"] = float(gold18["price"])
            if gold18.get("change_percent") is not None:
                prices["gold18_change_pct"] = float(gold18["change_percent"])
            if gold18.get("unit"):
                prices["gold18_unit"] = str(gold18["unit"])

        # USDT (try currency first, then cryptocurrency)
        usdt = _find_item(currency_list, "USDT_IRT") or _find_item(crypto_list, "USDT_IRT")
        if usdt:
            if usdt.get("price") is not None:
                prices["usdt_tmn"] = float(usdt["price"])
            if usdt.get("change_percent") is not None:
                prices["usdt_change_pct"] = float(usdt["change_percent"])
            if usdt.get("unit"):
                prices["usdt_unit"] = str(usdt["unit"])

        state["source_status"]["brs_ok"] = True

    except Exception as e:
        state["source_status"]["brs_ok"] = False
        state["source_status"]["brs_error"] = repr(e)
        print("update_prices: brsapi failed:", repr(e))

    # commit state
    state["prices"] = prices
    state["updated_at"] = _utc_now_iso()
    return get_state()


def get_state() -> Dict[str, Any]:
    return {
        "updated_at": state.get("updated_at"),
        "prices": state.get("prices", {}),
        "prev_updated_at": state.get("prev_updated_at"),
        "source_status": state.get("source_status", {}),
    }


if __name__ == "__main__":
    print(update_prices())
