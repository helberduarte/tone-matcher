"""Traduz AudioFeatures + AmpMatch para um PedalPatch da NUX MG-30.

Consome docs/hardware_specs/nux_mg30_blocks.yaml como fonte de verdade dos
modelos de amp disponíveis — nunca hardcoded. Blocos sem sinal de DSP
correspondente (WAH, GATE fino, MOD, DLY, S/R) ficam desligados por padrão
em vez de receber valores inventados.
"""

from __future__ import annotations

from typing import Any

from tone_matcher.mapping.base_mapper import clamp_percent
from tone_matcher.models.schemas import AmpMatch, AudioFeatures, PedalBlock, PedalPatch

_MIN_CREST_DB = 0.0
_MAX_CREST_DB = 20.0
_REVERB_TAIL_CAP_S = 1.5

_REVERB_TIERS: tuple[tuple[float, str], ...] = (
    (0.15, "spring"),
    (0.4, "room"),
    (0.8, "plate"),
    (1.5, "hall"),
)
_REVERB_FALLBACK = "shimmer"


def _find_amp_name(amp_id: str, hardware_spec: dict[str, Any]) -> str:
    for models in hardware_spec.get("amp_models", {}).values():
        for model in models:
            if model.get("id") == amp_id:
                return str(model.get("name", amp_id))
    return amp_id


def _drive_gain_percent(features: AudioFeatures) -> int:
    crest = max(_MIN_CREST_DB, min(_MAX_CREST_DB, features.crest_factor_db))
    # Crest factor baixo (sinal mais denso) -> mais ganho já presente no timbre-alvo.
    inverted = _MAX_CREST_DB - crest
    return clamp_percent(inverted / _MAX_CREST_DB * 100)


def _eq_percent(features: AudioFeatures) -> dict[str, int]:
    ratios = features.band_energy_ratio
    total = sum(ratios.get(k, 0.0) for k in ("bass", "mid", "presence", "brilliance")) or 1.0
    return {
        "bass": clamp_percent(ratios.get("bass", 0.0) / total * 100),
        "mid": clamp_percent(ratios.get("mid", 0.0) / total * 100),
        "presence": clamp_percent(ratios.get("presence", 0.0) / total * 100),
    }


def _reverb_type(tail_s: float) -> str:
    for max_tail, name in _REVERB_TIERS:
        if tail_s <= max_tail:
            return name
    return _REVERB_FALLBACK


def map_to_mg30(
    features: AudioFeatures,
    amp_match: AmpMatch,
    hardware_spec: dict[str, Any],
) -> PedalPatch:
    drive_gain = _drive_gain_percent(features)
    eq = _eq_percent(features)
    reverb_mix = clamp_percent(min(features.reverb_tail_s, _REVERB_TAIL_CAP_S) / _REVERB_TAIL_CAP_S * 100)

    blocks = (
        PedalBlock(block_id="GATE", enabled=True, params={"threshold_db": -40, "decay": 50}),
        PedalBlock(block_id="CMP", enabled=True, params={"sustain": drive_gain, "level": 50}),
        PedalBlock(
            block_id="AMP",
            enabled=True,
            params={
                "model": _find_amp_name(amp_match.amp_id, hardware_spec),
                "gain": drive_gain,
                "bass": eq["bass"],
                "mid": eq["mid"],
                "treble": eq["presence"],
            },
        ),
        PedalBlock(block_id="EQ", enabled=False, params={}),
        PedalBlock(block_id="MOD", enabled=False, params={}),
        PedalBlock(block_id="DLY", enabled=False, params={}),
        PedalBlock(
            block_id="RVB",
            enabled=reverb_mix > 0,
            params={"type": _reverb_type(features.reverb_tail_s), "mix": reverb_mix},
        ),
    )

    return PedalPatch(
        device="NUX MG-30",
        blocks=blocks,
        confidence_score=amp_match.confidence_score,
        warning=amp_match.warning,
    )
