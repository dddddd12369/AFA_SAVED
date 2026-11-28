import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

dp = Dispatcher()


@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "Assalomu alaykum! 👋\n\n"
        "ALFA_SAVED botiga xush kelibsiz!\n\n"
        "Instagram, TikTok, YouTube va boshqa "
        "platformalardan video yuklash uchun "
        "havolani yuboring."
    )


@dp.message()
async def link_handler(message: Message):
    if message.text and message.text.startswith(("http://", "https://")):
        await message.answer(
            "Havolangiz qabul qilindi! 🔗\n"
            "Video yuklash tizimi sozlanmoqda."
        )
    else:
        await message.answer(
            "Iltimos, video havolasini yuboring."
        )


async def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN topilmadi!")

    bot = Bot(token=TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
