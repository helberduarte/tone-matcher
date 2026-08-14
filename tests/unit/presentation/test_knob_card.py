import pytest

from tone_matcher.models.schemas import PedalBlock, PedalPatch
from tone_matcher.presentation.knob_card import clock_position, generate_preset_card


# ---------- clock_position ----------
# Faixa validada contra o PDF de referência do usuário (Tank_B_Presets_Customizados):
# 33%->10h, 42%->11h, 50%->12h, 58%->1h, 67%->2h, 75%->3h.


@pytest.mark.parametrize(
    "percent,expected",
    [
        (0, "7h"),
        (33, "10h"),
        (42, "11h"),
        (50, "12h"),
        (58, "1h"),
        (67, "2h"),
        (75, "3h"),
        (100, "5h"),
    ],
)
def test_clock_position_matches_reference_pdf_convention(percent, expected):
    assert clock_position(percent) == expected


def test_clock_position_clamps_out_of_range_values():
    assert clock_position(-10) == "7h"
    assert clock_position(150) == "5h"


def test_clock_position_rounds_ties_up_matching_the_frontend_js_math_round():
    # 5% -> index 0.5 (empate). Python round() usaria banker's rounding
    # (round-half-to-even -> 0 -> "7h"), mas Math.round() do JS sempre
    # arredonda pra cima (-> 1 -> "8h"). As duas implementações têm que
    # bater — regressão de um bug real encontrado testando com EG 1.wav
    # (bass=5% virou "7h" no .md gerado pelo Python, mas "8h" no browser).
    assert clock_position(5) == "8h"


# ---------- generate_preset_card ----------


def _patch() -> PedalPatch:
    return PedalPatch(
        device="NUX MG-30",
        blocks=(
            PedalBlock(block_id="GATE", enabled=True, params={"threshold_db": -40, "decay": 50}),
            PedalBlock(
                block_id="AMP",
                enabled=True,
                params={"model": "Plexi 100W", "gain": 17, "bass": 5, "mid": 86},
            ),
            PedalBlock(block_id="WAH", enabled=False, params={}),
        ),
        confidence_score=0.86,
        warning=None,
    )


def test_card_includes_device_label_and_block_ids():
    card = generate_preset_card(_patch(), "NUX MG-30")

    assert "NUX MG-30" in card
    assert "GATE" in card
    assert "AMP" in card
    assert "WAH" in card


def test_card_shows_clock_position_for_percent_params_not_for_db_or_text():
    card = generate_preset_card(_patch(), "NUX MG-30")

    assert "12h" in card  # decay 50% -> 12h
    assert "Plexi 100W" in card  # model: texto puro, sem conversão
    assert "-40" in card  # threshold_db: valor bruto, sem hora de relógio


def test_card_marks_disabled_blocks_explicitly():
    card = generate_preset_card(_patch(), "NUX MG-30")

    assert "desligado" in card.lower()


def test_card_shows_confidence_and_warning_when_present():
    patch = _patch().model_copy(update={"warning": "Confiança baixa — ajuste manualmente."})

    card = generate_preset_card(patch, "NUX MG-30")

    assert "86%" in card
    assert "Confiança baixa — ajuste manualmente." in card
