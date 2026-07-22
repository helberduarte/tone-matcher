"""Wrapper de yt-dlp — único ponto do sistema que fala com yt-dlp.

Isolado aqui para que dsp/matching/mapping nunca precisem conhecer a
biblioteca de download. Valida a URL contra uma allowlist de hosts do
YouTube antes de qualquer chamada externa (fronteira de entrada do sistema
com dados externos).
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

_ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com"}
_ALLOWED_SCHEMES = {"http", "https"}


def validate_youtube_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in _ALLOWED_SCHEMES:
        raise ValueError(f"URL inválida (esquema não permitido): {url}")
    if parsed.hostname not in _ALLOWED_HOSTS:
        raise ValueError(f"URL inválida (host não é do YouTube): {url}")
    return url


def download_audio(url: str, dest_dir: Path) -> Path:
    validate_youtube_url(url)
    dest_dir.mkdir(parents=True, exist_ok=True)

    import yt_dlp

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(dest_dir / "%(id)s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
    return Path(filename)
