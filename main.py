
import logging
import os
from contextlib import asynccontextmanager

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, Update
from fastapi import FastAPI, HTTPException, Request

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

dp = Dispatcher()


@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "Assalomu alaykum! 👋\n\n"
        "ALFA_SAVED botiga xush kelibsiz!\n\n"
        "Video yuklash uchun havolani yuboring."
    )


@dp.message()
async def link_handler(message: Message):
    if message.text and message.text.startswith(
        ("http://", "https://")
    ):
        await message.answer(
            "Havolangiz qabul qilindi! 🔗\n"
            "Yuklash tizimi sozlanmoqda."
        )
    else:
        await message.answer(
            "Iltimos, video havolasini yuboring."
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not BOT_TOKEN or not WEBHOOK_URL or not WEBHOOK_SECRET:
        raise RuntimeError("Kerakli Environment Variables mavjud emas!")

    bot = Bot(token=BOT_TOKEN)
    app.state.bot = bot

    await bot.set_webhook(
        url=f"{WEBHOOK_URL.rstrip('/')}/webhook",
        secret_token=WEBHOOK_SECRET,
    )

    logger.info("ALFA_SAVED bot ishga tushdi!")

    yield

    await bot.delete_webhook()
    await bot.session.close()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def health():
    return {"status": "ALFA_SAVED ishlayapti"}


@app.post("/webhook")
async def webhook(request: Request):
    if request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    ) != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    bot = request.app.state.bot
    data = await request.json()
    update = Update.model_validate(data, context={"bot": bot})

    await dp.feed_update(bot, update)

    return {"ok": True}
