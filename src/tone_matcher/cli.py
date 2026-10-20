"""CLI unificado do Tone Matcher.

`match` processa um instrumento por invocação. `package` orquestra os 3
instrumentos + relatório de mixagem numa única sessão ("pacote completo")
— ver run_full_package().

LIMITAÇÃO CONHECIDA: o HTDemucs padrão (4 stems: vocals/drums/bass/other)
não separa guitarra de teclado — os dois caem juntos no stem "other"
quando a via é LOCAL (YouTube/upload). Para guitarra/teclado, a via
MANUAL (stem já isolado pelo Moises) dá resultado mais confiável; a via
LOCAL emite um aviso explícito nesse caso.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import typer
from pydantic import BaseModel, ConfigDict

from keyboard_engine.indexing.sf2_indexer import build_index, query_index
from keyboard_engine.mapping.audio_evolution_mapper import build_effects_guide
from keyboard_engine.matching.audio_tagger import derive_tags
from keyboard_engine.matching.semantic_matcher import rank_presets
from keyboard_engine.models.schemas import EffectsGuide, KeyboardPatchMatch

from mixing_engine.aux_send_estimator import suggest_aux_sends
from mixing_engine.channel_compression import suggest_compression
from mixing_engine.gain_staging import suggest_fader_db
from mixing_engine.models import ChannelMixSuggestion, MixingReport
from mixing_engine.report_generator import write_report

from keyboard_engine.presentation.preset_card import generate_keyboard_card

from tone_matcher.dsp.dynamics_analysis import rms_db
from tone_matcher.dsp.feature_extraction import extract_features, load_mono_audio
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
from tone_matcher.presentation.knob_card import generate_preset_card
from tone_matcher.validation import PatchIssue, Severity, validate_patch
from tone_matcher.validation.device_specs import load_device_specs
from tone_matcher.validation.parsing import parse_patch_json

PROJECT_ROOT = Path(__file__).resolve().parents[2]
INPUTS_DIR = PROJECT_ROOT / "inputs"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
DOCS_HARDWARE_SPECS = PROJECT_ROOT / "docs" / "hardware_specs"
DOCS_AMP_CURVES = PROJECT_ROOT / "docs" / "amp_reference_curves"

def _write_ficha(json_path: Path, content: str) -> Path:
    """Grava a ficha visual (.md) ao lado do patch .json — mesmo nome,
    sufixo '_ficha.md'. Nunca falha a escrita do JSON principal por causa
    da ficha (chamada sempre depois do write do .json)."""
    ficha_path = json_path.with_name(f"{json_path.stem}_ficha.md")
    ficha_path.write_text(content, encoding="utf-8")
    return ficha_path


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
    effects_catalog = load_hardware_spec(DOCS_HARDWARE_SPECS / "nux_mg30_effects_catalog.yaml")
    reference_curves = load_reference_curves(DOCS_AMP_CURVES)
    amp_match = match_amp(features, reference_curves)
    return map_to_mg30(features, amp_match, hardware_spec, effects_catalog)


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


_KEYBOARD_STRICT_NOTE = (
    "--strict não se aplica ao teclado (a recomendação não é um PedalPatch); nada foi validado."
)


def _strict_issues(patch: PedalPatch) -> list[PatchIssue]:
    spec, catalog = load_device_specs(patch.device, DOCS_HARDWARE_SPECS)
    return validate_patch(patch, spec, catalog)


def _strict_warnings(patch: PedalPatch) -> list[str]:
    """--strict no pacote: levanta ValueError se o patch tiver ERRO; devolve os AVISOS em texto."""
    issues = _strict_issues(patch)
    errors = [issue for issue in issues if issue.severity is Severity.ERROR]
    if errors:
        details = "; ".join(f"{issue.path} ({issue.rule}): {issue.message}" for issue in errors)
        raise ValueError(f"--strict: patch inválido ({len(errors)} erro(s)): {details}")
    return [f"{issue.path} ({issue.rule}): {issue.message}" for issue in issues]


def _enforce_strict(patch: PedalPatch) -> None:
    """--strict no match: imprime os problemas e, havendo ERRO, aborta antes de gravar."""
    issues = _strict_issues(patch)
    _print_issues(issues)
    if any(issue.severity is Severity.ERROR for issue in issues):
        typer.echo("[erro] --strict: patch inválido; nada foi gravado.")
        raise typer.Exit(code=1)


def _join_warnings(base: str | None, extra: list[str]) -> str | None:
    parts = [part for part in (base, *extra) if part]
    return " | ".join(parts) if parts else None


class InstrumentOutcome(BaseModel):
    """Resultado de um instrumento dentro de run_full_package() — nunca
    falha silenciosamente: sucesso e erro são sempre explícitos."""

    model_config = ConfigDict(frozen=True)

    instrument: Instrument
    warning: str | None = None
    error: str | None = None


class PackageResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    outcomes: tuple[InstrumentOutcome, ...]
    mixing_report: MixingReport | None = None


_INSTRUMENT_PT_LABELS: dict[Instrument, str] = {
    Instrument.GUITAR: "Guitarra",
    Instrument.BASS: "Baixo",
    Instrument.KEYBOARD: "Teclado",
}


def _pedal_model_label(patch: PedalPatch) -> str | None:
    for block in patch.blocks:
        model = block.params.get("model")
        if model is not None:
            return str(model)
    return None


def _channel_instrument_label(instrument: Instrument, detail: str | None) -> str:
    base = _INSTRUMENT_PT_LABELS[instrument]
    return f"{base} ({detail})" if detail else base


def run_full_package(
    *,
    youtube_url: str | None = None,
    upload_path: Path | None = None,
    start: str | None = None,
    end: str | None = None,
    session_id: str | None = None,
    strict: bool = False,
) -> PackageResult:
    """Orquestra os 3 instrumentos + relatório de mixagem numa única sessão.

    Nunca aborta a sessão por causa de um instrumento com falha — cada
    exceção é capturada e reportada explicitamente em
    InstrumentOutcome.error, e os demais instrumentos seguem normalmente
    (decisão confirmada com o usuário: falha parcial nunca descarta o
    trabalho dos instrumentos que deram certo). O relatório de mixagem só
    inclui os canais dos instrumentos processados com sucesso; referência
    de 0dB do fader é sempre o canal mais alto entre eles (mesma regra do
    Sprint 7 — sessão com 1 único instrumento produz fader 0dB).
    """
    session_id = session_id or datetime.now().strftime("sessao_%Y%m%d_%H%M%S")

    outcomes: list[InstrumentOutcome] = []
    loudness_by_channel: dict[str, float] = {}
    channel_features: dict[Instrument, AudioFeatures] = {}
    channel_labels: dict[Instrument, str] = {}

    for instrument in (Instrument.GUITAR, Instrument.BASS, Instrument.KEYBOARD):
        try:
            stem_path, warning = resolve_stem_path(
                instrument, youtube_url=youtube_url, upload_path=upload_path, start=start, end=end
            )
            features = extract_features(stem_path)
            y, _sr = load_mono_audio(stem_path)
            loudness_by_channel[instrument.value] = rms_db(y)

            extra_warnings: list[str] = []
            if instrument == Instrument.GUITAR:
                patch = run_guitar_pipeline(features)
                if strict:
                    extra_warnings = _strict_warnings(patch)
                out_path = OUTPUTS_DIR / "patches" / "guitar.json"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
                _write_ficha(out_path, generate_preset_card(patch, "NUX MG-30"))
                channel_labels[instrument] = _channel_instrument_label(
                    instrument, _pedal_model_label(patch)
                )
            elif instrument == Instrument.BASS:
                patch = run_bass_pipeline(features)
                if strict:
                    extra_warnings = _strict_warnings(patch)
                out_path = OUTPUTS_DIR / "patches" / "bass.json"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
                _write_ficha(out_path, generate_preset_card(patch, "M-VAVE Tank-B"))
                channel_labels[instrument] = _channel_instrument_label(
                    instrument, _pedal_model_label(patch)
                )
            else:
                if strict:
                    extra_warnings = [_KEYBOARD_STRICT_NOTE]
                best_match, guide = run_keyboard_pipeline(features)
                out_path = OUTPUTS_DIR / "patches" / "keyboard" / "recommendation.json"
                out_path.parent.mkdir(parents=True, exist_ok=True)
                payload = {"match": best_match.model_dump(), "effects_guide": guide.model_dump()}
                out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
                _write_ficha(out_path, generate_keyboard_card(best_match, guide))
                channel_labels[instrument] = _channel_instrument_label(
                    instrument, best_match.preset_name
                )

            channel_features[instrument] = features
            outcomes.append(
                InstrumentOutcome(
                    instrument=instrument, warning=_join_warnings(warning, extra_warnings)
                )
            )
        except Exception as exc:  # nunca aborta a sessão — instrumento seguinte continua
            outcomes.append(InstrumentOutcome(instrument=instrument, error=str(exc)))

    if not loudness_by_channel:
        return PackageResult(outcomes=tuple(outcomes), mixing_report=None)

    fader_by_channel = suggest_fader_db(loudness_by_channel)

    channels = []
    for index, instrument in enumerate(channel_features, start=1):
        features = channel_features[instrument]
        threshold_db, ratio = suggest_compression(features)
        aux = suggest_aux_sends(features)
        channels.append(
            ChannelMixSuggestion(
                channel_label=f"Canal {index}",
                instrument=channel_labels[instrument],
                fader_db=fader_by_channel[instrument.value],
                threshold_db=threshold_db,
                ratio=ratio,
                aux_reverb_pct=aux["reverb"],
                aux_delay_pct=aux["delay"],
            )
        )

    mixing_report = MixingReport(session_id=session_id, channels=tuple(channels))
    write_report(mixing_report, OUTPUTS_DIR / "mixing_reports")

    return PackageResult(outcomes=tuple(outcomes), mixing_report=mixing_report)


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
    strict: bool = typer.Option(
        False,
        "--strict",
        help="Valida o patch contra os YAMLs antes de gravar; com ERRO não grava e sai com 1.",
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
        if strict:
            _enforce_strict(patch)
        out_path = OUTPUTS_DIR / "patches" / "guitar.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
        ficha_path = _write_ficha(out_path, generate_preset_card(patch, "NUX MG-30"))
        typer.echo(f"Patch salvo em {out_path}")
        typer.echo(f"Ficha visual salva em {ficha_path}")
    elif instrument == Instrument.BASS:
        patch = run_bass_pipeline(features)
        if strict:
            _enforce_strict(patch)
        out_path = OUTPUTS_DIR / "patches" / "bass.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(patch.model_dump_json(indent=2), encoding="utf-8")
        ficha_path = _write_ficha(out_path, generate_preset_card(patch, "M-VAVE Tank-B"))
        typer.echo(f"Patch salvo em {out_path}")
        typer.echo(f"Ficha visual salva em {ficha_path}")
    else:
        if strict:
            typer.echo(f"[aviso] {_KEYBOARD_STRICT_NOTE}")
        best_match, guide = run_keyboard_pipeline(features)
        out_path = OUTPUTS_DIR / "patches" / "keyboard" / "recommendation.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"match": best_match.model_dump(), "effects_guide": guide.model_dump()}
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        ficha_path = _write_ficha(out_path, generate_keyboard_card(best_match, guide))
        typer.echo(f"Recomendação salva em {out_path}")
        typer.echo(f"Ficha visual salva em {ficha_path}")


@app.command()
def package(
    youtube: str | None = typer.Option(None, "--youtube", help="Link do YouTube"),
    input_path: Path | None = typer.Option(None, "--input", help="Arquivo de áudio completo"),
    start: str | None = typer.Option(
        None, "--start", help="Início do trecho a analisar, ex.: 01:15 (requer --end)"
    ),
    end: str | None = typer.Option(
        None, "--end", help="Fim do trecho a analisar, ex.: 02:33 (requer --start)"
    ),
    session_id: str | None = typer.Option(
        None, "--session-id", help="Identificador da sessão de mixagem (padrão: timestamp)"
    ),
    strict: bool = typer.Option(
        False,
        "--strict",
        help="Valida cada patch contra os YAMLs; um patch com ERRO vira falha desse instrumento.",
    ),
) -> None:
    """Pacote completo: guitarra + baixo + teclado + relatório de mixagem numa única sessão.

    Nunca aborta por causa de um instrumento com falha — segue com os
    outros e reporta o erro explicitamente no terminal.
    """
    result = run_full_package(
        youtube_url=youtube,
        upload_path=input_path,
        start=start,
        end=end,
        session_id=session_id,
        strict=strict,
    )

    for outcome in result.outcomes:
        if outcome.error:
            typer.echo(f"[erro] {outcome.instrument.value}: {outcome.error}")
        else:
            typer.echo(f"[ok] {outcome.instrument.value} — patch salvo")
            if outcome.warning:
                typer.echo(f"  [aviso] {outcome.warning}")

    if result.mixing_report is not None:
        report_path = OUTPUTS_DIR / "mixing_reports" / f"{result.mixing_report.session_id}.md"
        typer.echo(f"Relatório de mixagem salvo em {report_path}")
    else:
        typer.echo("Nenhum instrumento processado com sucesso — relatório de mixagem não gerado.")


def _print_issues(issues: list[PatchIssue]) -> None:
    for issue in issues:
        typer.echo(f"[{issue.severity.value.upper()}] {issue.path} ({issue.rule}): {issue.message}")

    errors = sum(1 for issue in issues if issue.severity is Severity.ERROR)
    if issues:
        typer.echo(f"{errors} erro(s), {len(issues) - errors} aviso(s).")
    else:
        typer.echo("Patch válido: nenhum problema encontrado.")


@app.command()
def validate(
    patch_file: Path = typer.Argument(..., help="JSON de patch, ex.: outputs/patches/guitar.json"),
) -> None:
    """Valida um patch JSON contra os YAMLs do equipamento (estrutura, não som).

    Saída: 0 sem ERRO (avisos não falham); 1 com ERRO; 2 se não for possível validar
    (arquivo ilegível ou equipamento desconhecido).
    """
    try:
        text = patch_file.read_text(encoding="utf-8")
    except OSError as exc:
        typer.echo(f"[erro] Não foi possível ler {patch_file}: {exc}")
        raise typer.Exit(code=2) from exc

    patch, issues = parse_patch_json(text)
    if patch is not None:
        try:
            spec, catalog = load_device_specs(patch.device, DOCS_HARDWARE_SPECS)
        except ValueError as exc:
            typer.echo(f"[erro] {exc}")
            raise typer.Exit(code=2) from exc
        issues = validate_patch(patch, spec, catalog)

    _print_issues(issues)
    if any(issue.severity is Severity.ERROR for issue in issues):
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
