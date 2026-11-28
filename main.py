


import logging
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import quote_plus
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    Update,
    FSInputFile,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
)
from aiogram.exceptions import TelegramBadRequest
from fastapi import FastAPI, HTTPException, Request

from downloader import download_video, download_audio, recognize_song, validate_url

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL")
AUDD_API_TOKEN = os.getenv("AUDD_API_TOKEN")

dp = Dispatcher()

# Audio tugmalari uchun vaqtinchalik havolalar
audio_links = {}


@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "Assalomu alaykum! 👋\n\n"
        "ALFA_SAVED botiga xush kelibsiz!\n\n"
        "Video yuklash uchun Instagram, TikTok, "
        "YouTube yoki boshqa qo'llab-quvvatlanadigan "
        "platformadan havola yuboring."
    )


@dp.message(F.text)
async def link_handler(message: Message):
    url = message.text.strip()

    if not validate_url(url):
        await message.answer(
            "Iltimos, to'g'ri HTTPS video havolasini yuboring."
        )
        return

    status = await message.answer(
        "⏳ Video yuklanmoqda. Iltimos, kuting..."
    )

    file_path = None

    try:
        file_path = await download_video(url)

        link_id = uuid.uuid4().hex[:16]
        audio_links[link_id] = url

        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🎵 Audioni MP3 yuklash",
                        callback_data=f"audio:{link_id}",
                    )
                ]
            ]
        )

        await message.answer_video(
            FSInputFile(file_path),
            caption="✅ ALFA_SAVED orqali yuklandi",
            reply_markup=keyboard,
        )

        await status.delete()
        if AUDD_API_TOKEN:
                recognition_status = await message.answer(
                    "🎧 Videodagi musiqa aniqlanmoqda..."
                )
    
                try:
                    song = await recognize_song(
                        file_path,
                        AUDD_API_TOKEN
                    )
    
                    if song:
                        title = song.get("title", "Noma'lum")
                        artist = song.get("artist", "Noma'lum")
    
                        youtube_query = quote_plus(
                            f"{artist} {title}"
                        )
    
                        youtube_url = (
                            "https://www.youtube.com/results?search_query="
                            + youtube_query
                        )
    
                        await message.answer(
                            f"🎵 Qo'shiq: {title}\n"
                            f"👤 Ijrochi: {artist}\n\n"
                            f"▶️ YouTube: {youtube_url}"
                        )
                    else:
                        await message.answer(
                            "Musiqani aniqlay olmadim. "
                            "Boshqa video yuborib ko'ring."
                        )
    
                except Exception:
                    logger.exception("AudD musiqa aniqlash xatosi")
                    await message.answer(
                        "Musiqani aniqlashda xatolik yuz berdi."
                    )
    
                finally:
                    await recognition_status.delete()
        except Exception:
        logger.exception("Video yuklashda xatolik")
        await status.edit_text(
            "❌ Videoni yuklab bo'lmadi. "
            "Boshqa ochiq video havolasini sinab ko'ring."
        )
        finally:
        if file_path:
            Path(file_path).unlink(missing_ok=True)


@dp.callback_query(F.data.startswith("audio:"))
async def audio_handler(callback: CallbackQuery):
    link_id = callback.data.split(":", 1)[1]
    url = audio_links.get(link_id)

    if not url:
        await callback.answer(
            "Havola muddati tugagan. Videoni qayta yuboring.",
            show_alert=True,
        )
        return

    await callback.answer("Audio tayyorlanmoqda...")

    status = await callback.message.answer(
        "🎵 Audio MP3 tayyorlanmoqda. Kuting..."
    )

    audio_path = None

    try:
        audio_path = await download_audio(url)

        await callback.message.answer_audio(
            FSInputFile(audio_path),
            title="ALFA_SAVED audio",
            caption="🎵 Audio MP3 tayyor!",
        )

        await status.delete()

    except Exception:
        logger.exception("Audio yuklashda xatolik")
        await status.edit_text(
            "❌ Audioni ajratib bo'lmadi. "
            "Boshqa videoni sinab ko'ring."
        )

    finally:
        if audio_path:
            Path(audio_path).unlink(missing_ok=True)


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

    # Render qayta ishga tushganda webhookni o'chirmaymiz.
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
        context={"bot": bot},
    )

    await dp.feed_update(bot, update)

    return {"ok": True}
