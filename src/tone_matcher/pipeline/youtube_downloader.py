"""Wrapper de yt-dlp — único ponto do sistema que fala com yt-dlp.

Isolado aqui para que dsp/matching/mapping nunca precisem conhecer a
biblioteca de download. Valida a URL contra uma allowlist de hosts do
YouTube antes de qualquer chamada externa (fronteira de entrada do sistema
com dados externos).

Suporta recorte de tempo opcional (--start/--end no CLI): analisar só um
trecho representativo em vez da música inteira melhora a precisão do
matching (evita misturar seções com timbres diferentes) e a velocidade
(Demucs processa menos áudio).
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

_ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com"}
_ALLOWED_SCHEMES = {"http", "https"}
_MAX_TIMESTAMP_PARTS = 3


def validate_youtube_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in _ALLOWED_SCHEMES:
        raise ValueError(f"URL inválida (esquema não permitido): {url}")
    if parsed.hostname not in _ALLOWED_HOSTS:
        raise ValueError(f"URL inválida (host não é do YouTube): {url}")
    return url


def _parse_timestamp(value: str | float) -> float:
    """Aceita segundos (int/float) ou 'MM:SS'/'HH:MM:SS'."""
    if isinstance(value, int | float):
        return float(value)

    parts = value.strip().split(":")
    if not 1 <= len(parts) <= _MAX_TIMESTAMP_PARTS:
        raise ValueError(f"Timestamp inválido: {value!r} — use segundos ou 'MM:SS'/'HH:MM:SS'")

    seconds = 0.0
    for part in parts:
        seconds = seconds * 60 + float(part)
    return seconds


def download_audio(
    url: str,
    dest_dir: Path,
    *,
    start: str | float | None = None,
    end: str | float | None = None,
) -> Path:
    validate_youtube_url(url)
    if (start is None) != (end is None):
        raise ValueError("Informe --start e --end juntos, ou nenhum dos dois")

    dest_dir.mkdir(parents=True, exist_ok=True)

    import yt_dlp

    ydl_opts: dict[str, object] = {
        "format": "bestaudio/best",
        "outtmpl": str(dest_dir / "%(id)s.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
    }

    if start is not None and end is not None:
        start_s = _parse_timestamp(start)
        end_s = _parse_timestamp(end)
        if end_s <= start_s:
            raise ValueError(f"--end ({end}) precisa ser maior que --start ({start})")

        from yt_dlp.utils import download_range_func

        ydl_opts["download_ranges"] = download_range_func(None, [(start_s, end_s)])
        ydl_opts["force_keyframes_at_cuts"] = True

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
    return Path(filename)
