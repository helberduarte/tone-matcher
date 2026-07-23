"""Via MANUAL: monitora inputs/stems_manuais/{guitarra,baixo,teclado}/.

Quando o usuário arrasta um stem já isolado (ex.: exportado do Moises) para
uma dessas pastas, o pipeline pula o demixing e vai direto para dsp/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer
from watchdog.observers.api import BaseObserver

from tone_matcher.models.schemas import Instrument

MANUAL_STEM_ROOT = "stems_manuais"
MANUAL_STEM_FOLDERS: dict[Instrument, str] = {
    Instrument.GUITAR: "guitarra",
    Instrument.BASS: "baixo",
    Instrument.KEYBOARD: "teclado",
}
_FOLDER_TO_INSTRUMENT: dict[str, Instrument] = {v: k for k, v in MANUAL_STEM_FOLDERS.items()}

StemCallback = Callable[[Instrument, Path], None]


def resolve_instrument_from_path(path: Path) -> Instrument:
    folder_name = path.parent.name
    try:
        return _FOLDER_TO_INSTRUMENT[folder_name]
    except KeyError as exc:
        raise ValueError(f"Pasta '{folder_name}' não corresponde a nenhum instrumento conhecido") from exc


def find_manual_stem(base_dir: Path, instrument: Instrument) -> Path | None:
    folder = base_dir / MANUAL_STEM_ROOT / MANUAL_STEM_FOLDERS[instrument]
    if not folder.is_dir():
        return None

    candidates = sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))
    return candidates[0] if candidates else None


class _ManualStemHandler(FileSystemEventHandler):
    def __init__(self, callback: StemCallback) -> None:
        self._callback = callback

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        path = Path(str(event.src_path))
        if path.name.startswith("."):
            return
        try:
            instrument = resolve_instrument_from_path(path)
        except ValueError:
            return
        self._callback(instrument, path)


def start_watching(base_dir: Path, callback: StemCallback) -> BaseObserver:
    observer = Observer()
    handler = _ManualStemHandler(callback)
    for folder_name in MANUAL_STEM_FOLDERS.values():
        folder = base_dir / MANUAL_STEM_ROOT / folder_name
        if folder.is_dir():
            observer.schedule(handler, str(folder), recursive=False)
    observer.start()
    return observer
