"""Matching semântico — compara tags derivadas do áudio contra nomes de preset .sf2.

Nunca compara áudio contra áudio. Usa rapidfuzz (fuzzy matching de texto,
leve, sem binário externo) para ranquear os presets indexados por
similaridade textual com as tags de audio_tagger.py.
"""

from __future__ import annotations

from rapidfuzz import fuzz

from keyboard_engine.models.schemas import KeyboardPatchMatch, SoundfontPreset

DEFAULT_TOP_N = 3
DEFAULT_CONFIDENCE_THRESHOLD = 0.6


def rank_presets(
    tags: tuple[str, ...],
    presets: list[SoundfontPreset],
    *,
    top_n: int = DEFAULT_TOP_N,
    confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
) -> list[KeyboardPatchMatch]:
    if not presets:
        raise ValueError("Nenhum preset indexado fornecido para o matching")

    query = " ".join(tags).lower()
    scored: list[tuple[float, SoundfontPreset]] = [
        (fuzz.token_set_ratio(query, preset.preset_name.lower()) / 100.0, preset)
        for preset in presets
    ]
    scored.sort(key=lambda item: item[0], reverse=True)

    matches: list[KeyboardPatchMatch] = []
    for confidence, preset in scored[:top_n]:
        warning = None
        if confidence < confidence_threshold:
            warning = (
                f"Confiança baixa ({confidence:.0%}) para '{preset.preset_name}' — "
                "revisar manualmente antes de carregar no Audio Evolution."
            )
        matches.append(
            KeyboardPatchMatch(
                sf2_path=preset.sf2_path,
                bank=preset.bank,
                program=preset.program,
                preset_name=preset.preset_name,
                confidence_score=confidence,
                warning=warning,
            )
        )
    return matches
