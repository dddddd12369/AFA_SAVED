

import asyncio
import logging
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import yt_dlp
import imageio_ffmpeg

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


def save_temp_file(source: Path, suffix: str) -> str:
    with tempfile.NamedTemporaryFile(
        suffix=suffix, delete=False
    ) as temp_file:
        destination = Path(temp_file.name)

    shutil.copy2(source, destination)
    return str(destination)


def _download_video(url: str) -> str:
    if not validate_url(url):
        raise ValueError("Noto'g'ri video havolasi.")

    with tempfile.TemporaryDirectory() as temp_dir:
        options = {
            "format": "best[ext=mp4]/best",
            "outtmpl": str(Path(temp_dir) / "video.%(ext)s"),
            "max_filesize": MAX_FILE_SIZE,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 30,
            "retries": 2,
        }

        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            source = Path(ydl.prepare_filename(info))

        if not source.exists():
            raise RuntimeError("Video fayli topilmadi.")

        if source.stat().st_size > MAX_FILE_SIZE:
            raise ValueError("Video hajmi juda katta.")

        return save_temp_file(source, source.suffix)


def _download_audio(url: str) -> str:
    if not validate_url(url):
        raise ValueError("Noto'g'ri video havolasi.")

    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()

    with tempfile.TemporaryDirectory() as temp_dir:
        options = {
            "format": "bestaudio/best",
            "outtmpl": str(Path(temp_dir) / "audio.%(ext)s"),
            "max_filesize": MAX_FILE_SIZE,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 30,
            "retries": 2,
            "ffmpeg_location": ffmpeg_path,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
        }

        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.extract_info(url, download=True)

        audio_files = list(Path(temp_dir).glob("*.mp3"))

        if not audio_files:
            raise RuntimeError("MP3 audio fayli yaratilmadi.")

        source = audio_files[0]

        if source.stat().st_size > MAX_FILE_SIZE:
            raise ValueError("Audio hajmi juda katta.")

        return save_temp_file(source, ".mp3")


async def download_video(url: str) -> str:
    return await asyncio.to_thread(_download_video, url)


async def download_audio(url: str) -> str:
    return await asyncio.to_thread(_download_audio, url)
