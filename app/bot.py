import os
import httpx
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

load_dotenv("/opt/nerkh-rooz/.env")

BOT_TOKEN = os.getenv("BOT_TOKEN")
BASE_URL = os.getenv("BASE_URL")  # https://...trycloudflare.com
API_PRICES = "http://127.0.0.1:8000/prices"


def fmt_int_fa(x):
    if x is None:
        return "—"
    try:
        return f"{int(round(float(x))):,}".replace(",", "٬")
    except Exception:
        return "—"


def fmt_float_fa(x, digits=2):
    if x is None:
        return "—"
    try:
        s = f"{float(x):,.{digits}f}"
        return s.replace(",", "٬").replace(".", "٫")
    except Exception:
        return "—"


def fmt_pct(p):
    if p is None:
        return "—"
    try:
        p = float(p)
    except Exception:
        return "—"
    if p > 0:
        return f"🟢 +{p:.2f}%"
    if p < 0:
        return f"🔴 {p:.2f}%"
    return "🟡 0.00%"


def fmt_time(ts: str | None) -> str:
    if not ts:
        return "—"
    # ts مثل: 2025-12-25T10:39:59.953393+00:00
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M (UTC)")
    except Exception:
        return ts


def format_message(data: dict) -> str:
    p = data.get("prices", {})
    updated = fmt_time(data.get("updated_at"))

    btc = p.get("btc_usd")
    eth = p.get("eth_usd")

    usdt = p.get("usdt_tmn")
    usdt_pct = p.get("usdt_change_pct")
    usdt_unit = p.get("usdt_unit") or "تومان"

    g18 = p.get("gold18_tmn")
    g18_pct = p.get("gold18_change_pct")
    g18_unit = p.get("gold18_unit") or "تومان"

    lines = []
    lines.append("📌 **نرخ روز**")
    lines.append("━━━━━━━━━━━━━━")
    lines.append(f"🟠 **BTC**: `{fmt_int_fa(btc)}` $")
    lines.append(f"🔵 **ETH**: `{fmt_float_fa(eth, 2)}` $")
    lines.append("━━━━━━━━━━━━━━")
    lines.append(f"💵 **تتر (USDT)**: `{fmt_int_fa(usdt)}` {usdt_unit}   {fmt_pct(usdt_pct)}")
    lines.append(f"🥇 **طلای ۱۸ عیار**: `{fmt_int_fa(g18)}` {g18_unit}   {fmt_pct(g18_pct)}")
    lines.append("━━━━━━━━━━━━━━")
    lines.append(f"🕒 بروزرسانی: `{updated}`")

    return "\n".join(lines)


async def fetch_prices():
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(API_PRICES)
        r.raise_for_status()
        return r.json()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    miniapp_btn = KeyboardButton(
        text="🚀 باز کردن مینی‌اپ",
        web_app=WebAppInfo(url=f"{BASE_URL}/miniapp/")
    )
    kb = ReplyKeyboardMarkup([[miniapp_btn], ["📌 نرخ‌ها"]], resize_keyboard=True)
    await update.message.reply_text("سلام! گزینه‌ها رو بزن 👇", reply_markup=kb)


async def price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        data = await fetch_prices()
        await update.message.reply_text(format_message(data), parse_mode="Markdown")
    except Exception:
        await update.message.reply_text("⛔️ خطا در دریافت نرخ‌ها. چند ثانیه بعد دوباره امتحان کن.")


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text.strip() == "📌 نرخ‌ها":
        return await price(update, context)
    await update.message.reply_text("«📌 نرخ‌ها» رو بزن.")


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", price))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.run_polling()


if __name__ == "__main__":
    main()
