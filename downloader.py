
import asyncio
import logging
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import yt_dlp

logger = logging.getLogger(__name__)

ALLOWED_DOMAINS = {
    "youtube.com",
    "youtu.be",
    "instagram.com",
    "tiktok.com",
    "vm.tiktok.com",
    "facebook.com",
    "fb.watch",
    "pinterest.com",
    "pin.it",
    "x.com",
    "twitter.com",
}

MAX_FILE_SIZE = 49 * 1024 * 1024


def validate_url(url: str) -> bool:
    try:
        parsed = urlparse(url)

        if parsed.scheme != "https":
            return False

        hostname = (parsed.hostname or "").lower()

        return any(
            hostname == domain or hostname.endswith("." + domain)
            for domain in ALLOWED_DOMAINS
        )
    except ValueError:
        return False


def _download_video(url: str) -> str:
    if not validate_url(url):
        raise ValueError("Bu platforma havolasi qo'llab-quvvatlanmaydi.")

    with tempfile.TemporaryDirectory() as temp_dir:
        output = str(Path(temp_dir) / "video.%(ext)s")

        options = {
            "format": "best[ext=mp4]/best",
            "outtmpl": output,
            "max_filesize": MAX_FILE_SIZE,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 30,
            "retries": 2,
        }

        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            file_path = Path(ydl.prepare_filename(info))

            if not file_path.exists():
                raise RuntimeError("Video fayli topilmadi.")

            if file_path.stat().st_size > MAX_FILE_SIZE:
                raise ValueError("Video hajmi Telegram limitidan katta.")

            # Fayl vaqtinchalik papkadan tashqariga ko'chiriladi.
            import shutil
            saved_path = Path(tempfile.mkstemp(suffix=file_path.suffix)[1])
            shutil.copy2(file_path, saved_path)

            return str(saved_path)


async def download_video(url: str) -> str:
    return await asyncio.to_thread(_download_video, url)

