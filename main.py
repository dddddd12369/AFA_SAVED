

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, Update, FSInputFile
from aiogram.exceptions import TelegramBadRequest
from fastapi import FastAPI, HTTPException, Request

from downloader import download_video, validate_url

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
        "Instagram, TikTok, YouTube va boshqa "
        "qo'llab-quvvatlanadigan platformalardan "
        "video yuklash uchun havolani yuboring."
    )


@dp.message()
async def link_handler(message: Message):
    url = (message.text or "").strip()

    if not validate_url(url):
        await message.answer(
            "Iltimos, qo'llab-quvvatlanadigan platformadan "
            "to'g'ri HTTPS video havolasini yuboring."
        )
        return

    status = await message.answer(
        "⏳ Video yuklanmoqda. Iltimos, kuting..."
    )

    file_path = None

    try:
        file_path = await download_video(url)

        video = FSInputFile(file_path)

        try:
            await message.answer_video(
                video,
                caption="✅ ALFA_SAVED orqali yuklandi"
            )
        except TelegramBadRequest:
            await message.answer_document(
                FSInputFile(file_path),
                caption="✅ Video fayli"
            )

        await status.delete()

    except Exception:
        logger.exception("Video yuklashda xatolik")
        await status.edit_text(
            "❌ Videoni yuklab bo'lmadi.\n\n"
            "Havola noto'g'ri, platforma vaqtincha "
            "qo'llab-quvvatlanmayotgan yoki video "
            "yopiq bo'lishi mumkin."
        )

    finally:
        if file_path:
            try:
                Path(file_path).unlink(missing_ok=True)
            except OSError:
                logger.exception("Vaqtinchalik faylni o'chirishda xatolik")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not BOT_TOKEN or not WEBHOOK_URL or not WEBHOOK_SECRET:
        raise RuntimeError(
            "BOT_TOKEN, WEBHOOK_URL yoki WEBHOOK_SECRET mavjud emas!"
        )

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

    update = Update.model_validate(
        data,
        context={"bot": bot}
    )

    await dp.feed_update(bot, update)

    return {"ok": True}
