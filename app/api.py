import asyncio
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.fetcher import update_prices, get_state  # باید وجود داشته باشند

app = FastAPI()

@app.on_event("startup")
async def startup_event():
    # یک بار فوری آپدیت کن
    try:
        update_prices()
    except Exception as e:
        print("initial update_prices failed:", e)

    # سپس هر ۱۵ دقیقه تکرار کن (در پس‌زمینه)
    async def _loop():
        while True:
            try:
                update_prices()
            except Exception as e:
                print("periodic update_prices failed:", e)
            await asyncio.sleep(900)  # 15 min

    asyncio.create_task(_loop())


@app.get("/prices")
def prices():
    return JSONResponse(get_state())
