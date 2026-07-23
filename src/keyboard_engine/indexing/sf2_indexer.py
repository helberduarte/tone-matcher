"""Indexação SEMÂNTICA de SoundFonts .sf2 — só metadados, sem sintetizar áudio.

Renderizar cada preset via FluidSynth (abordagem original, abandonada em
2026-07-22) é um gargalo de processamento/armazenamento em bibliotecas
grandes. Este módulo só lê o header do .sf2 via sf2utils (banco, programa,
nome do preset) e persiste num SQLite local, incremental por hash de
arquivo — nunca reprocessa um .sf2 inalterado.
"""

from __future__ import annotations

import hashlib
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from keyboard_engine.models.schemas import SoundfontPreset

_EOP_SENTINEL = "EOP"


def _sha1_of_file(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def index_soundfont_file(path: Path) -> list[SoundfontPreset]:
    if not path.is_file():
        raise FileNotFoundError(f"Arquivo .sf2 não encontrado: {path}")

    import sf2utils.sf2parse as sf2parse

    with open(str(path), "rb") as fileobj:
        sf2 = sf2parse.Sf2File(fileobj)

    presets: list[SoundfontPreset] = []
    for preset in sf2.presets:
        name = getattr(preset, "name", None)
        if not name or name == _EOP_SENTINEL:
            continue
        presets.append(
            SoundfontPreset(
                sf2_path=str(path),
                bank=preset.bank,
                program=preset.preset,
                preset_name=name.strip(),
            )
        )
    return presets


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS presets (
            sf2_path TEXT NOT NULL,
            file_hash TEXT NOT NULL,
            bank INTEGER NOT NULL,
            program INTEGER NOT NULL,
            preset_name TEXT NOT NULL,
            indexed_at TEXT NOT NULL
        )
        """
    )


def build_index(library_dir: Path, db_path: Path) -> int:
    if not library_dir.is_dir():
        raise FileNotFoundError(f"Biblioteca de SoundFonts não encontrada: {library_dir}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        _ensure_schema(conn)
        indexed_count = 0
        for sf2_path in sorted(library_dir.glob("*.sf2")):
            file_hash = _sha1_of_file(sf2_path)
            existing = conn.execute(
                "SELECT file_hash FROM presets WHERE sf2_path = ? LIMIT 1",
                (str(sf2_path),),
            ).fetchone()
            if existing is not None and existing[0] == file_hash:
                continue

            conn.execute("DELETE FROM presets WHERE sf2_path = ?", (str(sf2_path),))
            now = datetime.now(UTC).isoformat()
            for preset in index_soundfont_file(sf2_path):
                conn.execute(
                    "INSERT INTO presets (sf2_path, file_hash, bank, program, preset_name, indexed_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (preset.sf2_path, file_hash, preset.bank, preset.program, preset.preset_name, now),
                )
                indexed_count += 1
        conn.commit()
        return indexed_count
    finally:
        conn.close()


def query_index(db_path: Path) -> list[SoundfontPreset]:
    if not db_path.is_file():
        return []

    conn = sqlite3.connect(str(db_path))
    try:
        _ensure_schema(conn)
        rows = conn.execute("SELECT sf2_path, bank, program, preset_name FROM presets").fetchall()
        return [
            SoundfontPreset(sf2_path=row[0], bank=row[1], program=row[2], preset_name=row[3])
            for row in rows
        ]
    finally:
        conn.close()
