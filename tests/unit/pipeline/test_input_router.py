import pytest

from tone_matcher.models.schemas import InputRoute, Instrument
from tone_matcher.pipeline.input_router import route_input
from tone_matcher.pipeline.stem_watcher import MANUAL_STEM_FOLDERS, MANUAL_STEM_ROOT


def test_manual_stem_present_wins_and_never_checks_gpu(tmp_path, monkeypatch):
    def _boom():
        raise AssertionError("hardware_check não deveria ser chamado na via MANUAL")

    monkeypatch.setattr("tone_matcher.pipeline.input_router.check_gpu_availability", _boom)

    folder = tmp_path / MANUAL_STEM_ROOT / MANUAL_STEM_FOLDERS[Instrument.BASS]
    folder.mkdir(parents=True)
    stem_file = folder / "faixa.wav"
    stem_file.write_bytes(b"fake-audio")

    decision = route_input(Instrument.BASS, tmp_path, youtube_url="https://youtu.be/abc123")

    assert decision.route == InputRoute.MANUAL
    assert decision.source == str(stem_file)
    assert decision.warning is None


def test_youtube_url_routes_local_with_no_warning_when_gpu_available(tmp_path, monkeypatch):
    from tone_matcher.models.schemas import HardwareStatus

    monkeypatch.setattr(
        "tone_matcher.pipeline.input_router.check_gpu_availability",
        lambda: HardwareStatus(cuda_available=True, message="GPU ok"),
    )

    decision = route_input(Instrument.GUITAR, tmp_path, youtube_url="https://youtu.be/abc123")

    assert decision.route == InputRoute.LOCAL
    assert decision.source == "https://youtu.be/abc123"
    assert decision.warning is None


def test_youtube_url_routes_local_with_warning_when_gpu_missing(tmp_path, monkeypatch):
    from tone_matcher.models.schemas import HardwareStatus

    monkeypatch.setattr(
        "tone_matcher.pipeline.input_router.check_gpu_availability",
        lambda: HardwareStatus(cuda_available=False, message="sem GPU, use a via MANUAL"),
    )

    decision = route_input(Instrument.KEYBOARD, tmp_path, youtube_url="https://youtu.be/abc123")

    assert decision.route == InputRoute.LOCAL
    assert decision.warning == "sem GPU, use a via MANUAL"


def test_raises_when_no_input_source_given(tmp_path):
    with pytest.raises(ValueError):
        route_input(Instrument.GUITAR, tmp_path)
