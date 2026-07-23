"""CLI unificado do Tone Matcher — um instrumento por invocação.

Orquestração de "pacote completo" (3 presets + relatório de mixagem a
partir de um único link) fica como TODO explícito — exigiria coordenar
uma referência de loudness compartilhada entre instrumentos processados
juntos e não foi implementada nesta sessão.

LIMITAÇÃO CONHECIDA: o HTDemucs padrão (4 stems: vocals/drums/bass/other)
não separa guitarra de teclado — os dois caem juntos no stem "other"
quando a via é LOCAL (YouTube/upload). Para guitarra/teclado, a via
MANUAL (stem já isolado pelo Moises) dá resultado mais confiável; a via
LOCAL emite um aviso explícito nesse caso.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer

from keyboard_engine.indexing.sf2_indexer import build_index, query_index
from keyboard_engine.mapping.audio_evolution_mapper import build_effects_guide
from keyboard_engine.matching.audio_tagger import derive_tags
from keyboard_engine.matching.semantic_matcher import rank_presets
from keyboard_engine.models.schemas import EffectsGuide, KeyboardPatchMatch

from tone_matcher.dsp.feature_extraction import extract_features
from tone_matcher.mapping.base_mapper import load_hardware_spec
from tone_matcher.mapping.mvave_tankb_mapper import map_to_tankb
from tone_matcher.mapping.nux_mg30_mapper import map_to_mg30
from tone_matcher.matching.amp_matcher import match_amp
from tone_matcher.matching.reference_curves import load_reference_curves
from tone_matcher.matching.style_classifier import classify_style
from tone_matcher.models.schemas import AudioFeatures, InputRoute, Instrument, PedalPatch
from tone_matcher.pipeline.demucs_separator import separate_stems
from tone_matcher.pipeline.input_router import route_input
from tone_matcher.pipeline.youtube_downloader import download_audio

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUTS_DIR = PROJECT_ROOT / "inputs"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
DOCS_HARDWARE_SPECS = PROJECT_ROOT / "docs" / "hardware_specs"
DOCS_AMP_CURVES = PROJECT_ROOT / "docs" / "amp_reference_curves"

_LOCAL_STEM_FOR_INSTRUMENT: dict[Instrument, str] = {
    Instrument.GUITAR: "other",
    Instrument.BASS: "bass",
    Instrument.KEYBOARD: "other",
}
_IMPRECISE_LOCAL_STEM_INSTRUMENTS = {Instrument.GUITAR, Instrument.KEYBOARD}


def resolve_stem_path(
    instrument: Instrument,
    *,
    base_dir: Path = INPUTS_DIR,
    outputs_dir: Path = OUTPUTS_DIR,
    youtube_url: str | None = None,
    upload_path: Path | None = None,
    start: str | None = None,
    end: str | None = None,
) -> tuple[Path, str | None]:
    """Retorna (caminho_do_stem, aviso). Nunca falha silenciosamente.

    start/end (opcionais, formato 'MM:SS' ou segundos): recortam o trecho
    baixado do YouTube antes de qualquer processamento — analisar só uma
    seção representativa em vez da música inteira melhora precisão
    (evita misturar seções com timbres diferentes) e velocidade.
    """
    decision = route_input(instrument, base_dir, youtube_url=youtube_url, upload_path=upload_path)
    warning = decision.warning

    if decision.route == InputRoute.MANUAL:
        return Path(decision.source), warning

    audio_path = (
        download_audio(youtube_url, base_dir / "youtube_cache", start=start, end=end)
        if youtube_url
        else Path(decision.source)
    )
    separation = separate_stems(audio_path, outputs_dir / "stems_demucs")
    stem_path = separation.stems[_LOCAL_STEM_FOR_INSTRUMENT[instrument]]

    if instrument in _IMPRECISE_LOCAL_STEM_INSTRUMENTS:
        note = (
            f"Via LOCAL: o HTDemucs padrão não separa {instrument.value} de outros "
            "instrumentos — usando o stem 'other' (aproximado). Para um resultado "
            "mais confiável, isole a faixa manualmente (Moises) e use a via MANUAL."
        )
        warning = f"{warning} {note}" if warning else note

    return stem_path, warning


def run_guitar_pipeline(features: AudioFeatures) -> PedalPatch:
    hardware_spec = load_hardware_spec(DOCS_HARDWARE_SPECS / "nux_mg30_blocks.yaml")
    reference_curves = load_reference_curves(DOCS_AMP_CURVES)
    amp_match = match_amp(features, reference_curves)
    return map_to_mg30(features, amp_match, hardware_spec)


def run_bass_pipeline(features: AudioFeatures) -> PedalPatch:
    hardware_spec = load_hardware_spec(DOCS_HARDWARE_SPECS / "mvave_tankb_blocks.yaml")
    style_match = classify_style(features)
    return map_to_tankb(features, style_match, hardware_spec)


def run_keyboard_pipeline(
    features: AudioFeatures,
    *,
    library_dir: Path | None = None,
    db_path: Path | None = None,
) -> tuple[KeyboardPatchMatch, EffectsGuide]:
    library_dir = library_dir if library_dir is not None else INPUTS_DIR / "soundfonts_library"
    db_path = db_path if db_path is not None else OUTPUTS_DIR / "soundfont_index" / "index.sqlite3"

    build_index(library_dir, db_path)
    presets = query_index(db_path)
    if not presets:
        raise ValueError(
            f"Nenhum preset .sf2 indexado em {library_dir} — adicione arquivos .sf2 antes de rodar."
        )

    tags = derive_tags(features)
    best_match = rank_presets(tags, presets)[0]
    guide = build_effects_guide(features)
    return best_match, guide


app = typer.Typer(help="Tone Matcher — engenharia reversa de timbre multi-instrumento.")


@app.command()
def match(
    instrument: Instrument = typer.Option(..., "--instrument", help="guitar | bass | keyboard"),
    youtube: str | None = typer.Option(None, "--youtube", help="Link do YouTube"),
    input_path: Path | None = typer.Option(None, "--input", help="Arquivo de áudio completo"),
    start: str | None = typer.Option(
        None, "--start", help="Início do trecho a analisar, ex.: 01:15 (requer --end)"
    ),
    end: str | None = typer.Option(
        None, "--end", help="Fim do trecho a analisar, ex.: 02:33 (requer --start)"
    ),
) -> None:
    stem_path, warning = resolve_stem_path(
        instrument, youtube_url=youtube, upload_path=input_path, start=start, end=end
    )
    if warning:
        typer.echo(f"[aviso] {warning}")

    features = extract_features(stem_path)

    if instrument == Instrument.GUITAR:
        patch = run_guitar_pipeline(features)
        out_path = OUTPUTS_DIR / "patches" / "guitar.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
        typer.echo(f"Patch salvo em {out_path}")
    elif instrument == Instrument.BASS:
        patch = run_bass_pipeline(features)
        out_path = OUTPUTS_DIR / "patches" / "bass.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
        typer.echo(f"Patch salvo em {out_path}")
    else:
        best_match, guide = run_keyboard_pipeline(features)
        out_path = OUTPUTS_DIR / "patches" / "keyboard" / "recommendation.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"match": best_match.model_dump(), "effects_guide": guide.model_dump()}
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        typer.echo(f"Recomendação salva em {out_path}")


if __name__ == "__main__":
    app()
