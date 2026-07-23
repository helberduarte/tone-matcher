import pytest

from mixing_engine.gain_staging import suggest_fader_db


def test_single_channel_gets_zero_db_reference():
    result = suggest_fader_db({"guitarra": -18.0})

    assert result == {"guitarra": 0.0}


def test_loudest_channel_is_always_zero_db():
    result = suggest_fader_db({"guitarra": -18.0, "baixo": -22.0, "teclado": -12.0})

    assert result["teclado"] == 0.0
    assert result["guitarra"] < 0.0
    assert result["baixo"] < result["guitarra"]


def test_fader_db_is_clamped_to_range():
    result = suggest_fader_db({"a": -80.0, "b": 0.0}, min_db=-60.0, max_db=10.0)

    assert result["a"] >= -60.0
    assert result["b"] <= 10.0


def test_raises_on_empty_input():
    with pytest.raises(ValueError):
        suggest_fader_db({})
