"""Wiring do POST /match ao pipeline real (Sprint 11).

Reaproveita resolve_stem_path()/run_guitar_pipeline()/run_bass_pipeline()/
run_keyboard_pipeline() de tone_matcher.cli via `import tone_matcher.cli as
cli` (chamadas por atributo do módulo, nunca duplicando a orquestração que
cli.py já faz e já testa). Este módulo só grava o resultado em outputs_dir
no mesmo formato que o CLI já escreve e devolve o payload JSON.
"""

from __future__ import annotations

import json
from pathlib import Path

import tone_matcher.cli as cli
from tone_matcher.models.schemas import Instrument


def run_match(
    *,
    instrument: str,
    outputs_dir: Path,
    base_dir: Path,
    youtube_url: str | None = None,
    input_path: Path | None = None,
    start: str | None = None,
    end: str | None = None,
) -> tuple[dict[str, object], str | None]:
    instrument_enum = Instrument(instrument)

    stem_path, warning = cli.resolve_stem_path(
        instrument_enum,
        base_dir=base_dir,
        outputs_dir=outputs_dir,
        youtube_url=youtube_url,
        upload_path=input_path,
        start=start,
        end=end,
    )
    features = cli.extract_features(stem_path)  # type: ignore[attr-defined]

    if instrument_enum == Instrument.GUITAR:
        patch = cli.run_guitar_pipeline(features)
        out_path = outputs_dir / "patches" / "guitar.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
        result: dict[str, object] = json.loads(patch.model_dump_json())
    elif instrument_enum == Instrument.BASS:
        patch = cli.run_bass_pipeline(features)
        out_path = outputs_dir / "patches" / "bass.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
        result = json.loads(patch.model_dump_json())
    else:
        best_match, guide = cli.run_keyboard_pipeline(
            features,
            library_dir=base_dir / "soundfonts_library",
            db_path=outputs_dir / "soundfont_index" / "index.sqlite3",
        )
        out_path = outputs_dir / "patches" / "keyboard" / "recommendation.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        result = {
            "match": json.loads(best_match.model_dump_json()),
            "effects_guide": json.loads(guide.model_dump_json()),
        }
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    return result, warning
