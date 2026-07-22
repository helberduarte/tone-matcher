"""Traduz AudioFeatures + StyleMatch para um PedalPatch da M-VAVE Tank-B.

Consome docs/hardware_specs/mvave_tankb_blocks.yaml — nunca hardcoded.
Nunca escreve automaticamente no slot 9 (custom_user), mesmo que algo
upstream sugira isso por engano — é reservado para perfil carregado
manualmente pelo usuário.
"""

from __future__ import annotations

from typing import Any

from tone_matcher.mapping.base_mapper import clamp_percent
from tone_matcher.models.schemas import AudioFeatures, PedalBlock, PedalPatch, StyleMatch

_MIN_CREST_DB = 0.0
_MAX_CREST_DB = 20.0
_REVERB_TAIL_CAP_S = 1.5
_CUSTOM_USER_SLOT = 9
_FALLBACK_SLOT = 1


def _find_preamp_name(slot: int, hardware_spec: dict[str, Any]) -> str:
    for entry in hardware_spec.get("preamp_slots", []):
        if entry.get("slot") == slot:
            return str(entry.get("name", f"AMP {slot}"))
    return f"AMP {slot}"


def _compressor_sustain_percent(features: AudioFeatures) -> int:
    crest = max(_MIN_CREST_DB, min(_MAX_CREST_DB, features.crest_factor_db))
    return clamp_percent((_MAX_CREST_DB - crest) / _MAX_CREST_DB * 100)


def map_to_tankb(
    features: AudioFeatures,
    style_match: StyleMatch,
    hardware_spec: dict[str, Any],
) -> PedalPatch:
    slot = _FALLBACK_SLOT if style_match.slot == _CUSTOM_USER_SLOT else style_match.slot
    sustain = _compressor_sustain_percent(features)
    reverb_ratio = min(features.reverb_tail_s, _REVERB_TAIL_CAP_S) / _REVERB_TAIL_CAP_S

    blocks = (
        PedalBlock(block_id="TUNER_MUTE", enabled=False, params={}),
        PedalBlock(block_id="COMPRESSOR", enabled=True, params={"sustain": sustain, "attack": 50}),
        PedalBlock(block_id="BOOST_ATT", enabled=False, params={"level": 50}),
        PedalBlock(
            block_id="PREAMP_EQ",
            enabled=True,
            params={
                "slot": slot,
                "model": _find_preamp_name(slot, hardware_spec),
                "gain": sustain,
                "bass": style_match.eq_percent.get("bass", 50),
                "middle": style_match.eq_percent.get("middle", 50),
                "treble": style_match.eq_percent.get("treble", 50),
            },
        ),
        PedalBlock(block_id="MODULATION", enabled=False, params={}),
        PedalBlock(
            block_id="SPACE",
            enabled=reverb_ratio > 0,
            params={
                "mode": "reverb",
                "decay": clamp_percent(reverb_ratio * 100),
                "level": clamp_percent(reverb_ratio * 60),
            },
        ),
        PedalBlock(block_id="IR_CAB", enabled=True, params={"slot": _FALLBACK_SLOT}),
    )

    return PedalPatch(
        device="M-VAVE Tank-B",
        blocks=blocks,
        confidence_score=style_match.confidence_score,
        warning=style_match.warning,
    )
