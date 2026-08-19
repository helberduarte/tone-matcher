"""Traduz AudioFeatures + AmpMatch para um PedalPatch da NUX MG-30.

Consome docs/hardware_specs/nux_mg30_blocks.yaml (modelos de AMP) e
docs/hardware_specs/nux_mg30_effects_catalog.yaml (efeitos reais dos
demais blocos, ver tone_matcher.matching.nux_effect_classifier) — nunca
hardcoded. Blocos sem sinal de DSP correspondente ou sem detector de
áudio disponível (WAH, EQ corretivo separado, MOD, DLY) ficam desligados
por padrão em vez de receber valores inventados.
"""

from __future__ import annotations

from typing import Any

from tone_matcher.mapping.base_mapper import clamp_percent
from tone_matcher.matching.nux_effect_classifier import select_compressor, select_drive, select_reverb
from tone_matcher.models.schemas import AmpMatch, AudioFeatures, PedalBlock, PedalPatch

_MIN_CREST_DB = 0.0
_MAX_CREST_DB = 20.0
_REVERB_TAIL_CAP_S = 1.5


def _find_amp_name(amp_id: str, hardware_spec: dict[str, Any]) -> str:
    for models in hardware_spec.get("amp_models", {}).values():
        for model in models:
            if model.get("id") == amp_id:
                return str(model.get("name", amp_id))
    return amp_id


def _find_effect(effect_id: str, catalog_block: list[dict[str, Any]]) -> dict[str, Any]:
    for entry in catalog_block:
        if entry.get("id") == effect_id:
            return entry
    return {"name": effect_id, "knobs": []}


def _effect_params(
    effect_id: str, catalog_block: list[dict[str, Any]], signal_pool: dict[str, float | int | str]
) -> dict[str, float | int | str]:
    """Só preenche os knobs que o efeito REALMENTE tem (do catálogo) — nunca
    inventa um knob que o efeito escolhido não possui."""
    entry = _find_effect(effect_id, catalog_block)
    return {
        "model": entry.get("name", effect_id),
        **{knob: signal_pool[knob] for knob in entry.get("knobs", []) if knob in signal_pool},
    }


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


def map_to_mg30(
    features: AudioFeatures,
    amp_match: AmpMatch,
    hardware_spec: dict[str, Any],
    effects_catalog: dict[str, Any] | None = None,
) -> PedalPatch:
    catalog = effects_catalog or {}
    drive_gain = _drive_gain_percent(features)
    eq = _eq_percent(features)
    reverb_mix = clamp_percent(min(features.reverb_tail_s, _REVERB_TAIL_CAP_S) / _REVERB_TAIL_CAP_S * 100)

    cmp_signal_pool: dict[str, float | int | str] = {
        "sustain": drive_gain,
        "level": 50,
        "clipping": 30,
        "attack": 50,
        "threshold": clamp_percent(100 - drive_gain),
        "ratio": clamp_percent(30 + drive_gain * 0.4),
        "release": 50,
    }
    rvb_signal_pool: dict[str, float | int | str] = {
        "decay": reverb_mix,
        "mix": reverb_mix,
        "pre_delay": 20,
        "hi_cut": 50,
        "shimmer_vol": 40,
        "damp_amount": 50,
    }
    efx_signal_pool: dict[str, float | int | str] = {
        "gain": drive_gain,
        "drive": drive_gain,
        "dist": drive_gain,
        "distortion": drive_gain,
        "fuzz": drive_gain,
        "sustain": drive_gain,
        "tone": eq["presence"],
        "color": eq["presence"],
        "filter": eq["presence"],
        "level": 50,
        "volume": 50,
        "bass": eq["bass"],
        "treble": eq["presence"],
        "hi_cut": 50,
    }

    compressor_id = select_compressor(features)
    reverb_id = select_reverb(features)
    drive_id = select_drive(features)

    blocks = [
        PedalBlock(block_id="GATE", enabled=True, params={"threshold_db": -40, "decay": 50}),
        PedalBlock(
            block_id="CMP",
            enabled=True,
            params=_effect_params(compressor_id, catalog.get("cmp", []), cmp_signal_pool),
        ),
    ]

    if drive_id is not None:
        blocks.append(
            PedalBlock(
                block_id="EFX",
                enabled=True,
                params=_effect_params(drive_id, catalog.get("efx", []), efx_signal_pool),
            )
        )
    else:
        blocks.append(PedalBlock(block_id="EFX", enabled=False, params={}))

    blocks.extend(
        [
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
        ]
    )

    if reverb_id is not None:
        blocks.append(
            PedalBlock(
                block_id="RVB",
                enabled=True,
                params=_effect_params(reverb_id, catalog.get("rvb", []), rvb_signal_pool),
            )
        )
    else:
        blocks.append(PedalBlock(block_id="RVB", enabled=False, params={}))

    return PedalPatch(
        device="NUX MG-30",
        blocks=tuple(blocks),
        confidence_score=amp_match.confidence_score,
        warning=amp_match.warning,
    )
