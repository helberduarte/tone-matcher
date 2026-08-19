from tone_matcher.mapping.nux_mg30_mapper import map_to_mg30
from tone_matcher.models.schemas import AmpMatch, AudioFeatures

HARDWARE_SPEC = {
    "amp_models": {
        "guitar_high_gain_vintage_rock": [
            {"id": "plexi_100w", "name": "Plexi 100W", "based_on": "Marshall JTM45/100"},
        ]
    }
}

EFFECTS_CATALOG = {
    "cmp": [
        {"id": "rose", "name": "Rose", "knobs": ["sustain", "level", "clipping"]},
        {"id": "k_comp", "name": "K Comp", "knobs": ["sustain", "level", "attack"]},
        {
            "id": "studio_comp",
            "name": "Studio Comp",
            "knobs": ["threshold", "ratio", "attack", "release", "level"],
        },
    ],
    "efx": [
        {"id": "katana_boost", "name": "Katana Boost", "knobs": ["volume", "hi_cut"]},
        {"id": "muff_fuzz", "name": "Muff Fuzz", "knobs": ["sustain", "tone", "volume"]},
    ],
    "rvb": [
        {"id": "room", "name": "Room", "knobs": ["decay", "pre_delay", "mix", "hi_cut"]},
        {"id": "hall", "name": "Hall", "knobs": ["decay", "pre_delay", "mix", "hi_cut"]},
        {"id": "shimmer", "name": "Shimmer", "knobs": ["decay", "mix", "shimmer_vol"]},
    ],
}


def _features(**overrides):
    defaults = dict(
        sample_rate=22050,
        duration_s=1.0,
        spectral_centroid_hz=1500.0,
        crest_factor_db=6.0,
        band_energy_ratio={"bass": 0.2, "mid": 0.45, "presence": 0.25, "brilliance": 0.10},
        attack_ms=5.0,
        sustain_decay_s=0.3,
        reverb_tail_s=0.3,
    )
    defaults.update(overrides)
    return AudioFeatures(**defaults)


def test_map_to_mg30_names_the_amp_block_from_hardware_spec():
    features = _features()
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    assert patch.device == "NUX MG-30"
    amp_block = next(b for b in patch.blocks if b.block_id == "AMP")
    assert amp_block.params["model"] == "Plexi 100W"
    assert amp_block.enabled is True


def test_map_to_mg30_eq_block_reflects_band_energy_ratio():
    features = _features(band_energy_ratio={"bass": 0.6, "mid": 0.2, "presence": 0.15, "brilliance": 0.05})
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    amp_block = next(b for b in patch.blocks if b.block_id == "AMP")
    assert amp_block.params["bass"] > amp_block.params["mid"]


def test_map_to_mg30_propagates_confidence_and_warning():
    features = _features()
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.4, warning="Confiança baixa")

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    assert patch.confidence_score == 0.4
    assert patch.warning == "Confiança baixa"


def test_map_to_mg30_enables_reverb_only_when_tail_detected():
    dry_features = _features(reverb_tail_s=0.0)
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(dry_features, amp_match, HARDWARE_SPEC)

    rvb_block = next(b for b in patch.blocks if b.block_id == "RVB")
    assert rvb_block.enabled is False


def test_map_to_mg30_falls_back_to_amp_id_when_not_found_in_spec():
    features = _features()
    amp_match = AmpMatch(amp_id="unknown_amp", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    amp_block = next(b for b in patch.blocks if b.block_id == "AMP")
    assert amp_block.params["model"] == "unknown_amp"


# ---------- catálogo de efeitos (CMP/EFX/RVB específicos) ----------


def test_map_to_mg30_cmp_block_uses_real_effect_name_and_only_its_own_knobs():
    features = _features(crest_factor_db=10.0, attack_ms=20.0)  # -> k_comp
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC, EFFECTS_CATALOG)

    cmp_block = next(b for b in patch.blocks if b.block_id == "CMP")
    assert cmp_block.params["model"] == "K Comp"
    assert set(cmp_block.params) == {"model", "sustain", "level", "attack"}


def test_map_to_mg30_efx_block_enabled_with_real_pedal_for_heavy_drive():
    features = _features(crest_factor_db=0.5)  # muito comprimido -> drive alto
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC, EFFECTS_CATALOG)

    efx_block = next(b for b in patch.blocks if b.block_id == "EFX")
    assert efx_block.enabled is True
    assert efx_block.params["model"] == "Muff Fuzz"
    assert set(efx_block.params) == {"model", "sustain", "tone", "volume"}


def test_map_to_mg30_efx_block_disabled_for_clean_signal():
    features = _features(crest_factor_db=18.5)  # abaixo do threshold de drive
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC, EFFECTS_CATALOG)

    efx_block = next(b for b in patch.blocks if b.block_id == "EFX")
    assert efx_block.enabled is False
    assert efx_block.params == {}


def test_map_to_mg30_rvb_block_uses_real_effect_name_from_catalog():
    features = _features(reverb_tail_s=0.3, crest_factor_db=5.0)  # -> room
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC, EFFECTS_CATALOG)

    rvb_block = next(b for b in patch.blocks if b.block_id == "RVB")
    assert rvb_block.enabled is True
    assert rvb_block.params["model"] == "Room"


def test_map_to_mg30_degrades_gracefully_without_effects_catalog():
    """Sem catálogo (compatibilidade retroativa) — nunca quebra, só usa o
    próprio id do efeito como nome e nenhum knob extra."""
    features = _features()
    amp_match = AmpMatch(amp_id="plexi_100w", confidence_score=0.9)

    patch = map_to_mg30(features, amp_match, HARDWARE_SPEC)

    cmp_block = next(b for b in patch.blocks if b.block_id == "CMP")
    assert cmp_block.params["model"] in {"rose", "k_comp", "studio_comp"}
