from keyboard_engine.models.schemas import EffectsGuide, KeyboardPatchMatch
from keyboard_engine.presentation.preset_card import generate_keyboard_card


def _match(**overrides) -> KeyboardPatchMatch:
    defaults = dict(
        sf2_path="pianos/bright_epiano.sf2",
        bank=0,
        program=4,
        preset_name="Bright EPiano Fast",
        confidence_score=0.55,
        warning=None,
    )
    defaults.update(overrides)
    return KeyboardPatchMatch(**defaults)


def _guide(**overrides) -> EffectsGuide:
    defaults = dict(
        reverb_type="Hall",
        reverb_decay_s=1.2,
        reverb_mix_pct=50,
        low_cut_hz=80,
        high_cut_hz=12000,
        comp_threshold_db=-18.0,
        comp_ratio=3.0,
        comp_attack_ms=15,
        comp_release_ms=100,
        comp_character="Complex",
        notes="Aplique manualmente no Audio Evolution Mobile.",
    )
    defaults.update(overrides)
    return EffectsGuide(**defaults)


def test_card_shows_menu_selection_without_clock_position():
    card = generate_keyboard_card(_match(), _guide())

    assert "Bright EPiano Fast" in card
    assert "Banco 0" in card
    assert "Programa 4" in card
    assert "pianos/bright_epiano.sf2" in card
    # seleção de preset é por menu no XPS-10 — nunca converte banco/programa em hora
    assert "12h" not in card.split("Audio Evolution")[0]


def test_card_shows_clock_position_for_reverb_mix_in_audio_evolution_section():
    card = generate_keyboard_card(_match(), _guide(reverb_mix_pct=50))

    assert "12h" in card  # 50% -> 12h, mesma convenção do knob_card


def test_card_shows_raw_hz_and_seconds_without_clock_conversion():
    card = generate_keyboard_card(_match(), _guide())

    assert "80" in card
    assert "12000" in card
    assert "1.2" in card


def test_card_shows_reverb_type_and_compressor_character():
    card = generate_keyboard_card(_match(), _guide(reverb_type="Cathedral", comp_character="Punch"))

    assert "Cathedral" in card
    assert "Punch" in card
    assert "TB Reverb v4" in card
    assert "TB Compressor v4" in card


def test_card_shows_notes_and_warning_when_present():
    card = generate_keyboard_card(
        _match(warning="Confiança baixa — trate como ponto de partida."), _guide()
    )

    assert "Aplique manualmente no Audio Evolution Mobile." in card
    assert "Confiança baixa — trate como ponto de partida." in card
