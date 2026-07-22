import sys
import types

import pytest

from tone_matcher.models.schemas import HardwareStatus, SeparationMode
from tone_matcher.pipeline.demucs_separator import build_demucs_args, separate_stems

STEM_NAMES = ("vocals", "drums", "bass", "other")


def _install_fake_demucs(monkeypatch, dest_dir, *, create_stems=True):
    captured = {}

    def fake_main(args):
        captured["args"] = args
        if not create_stems:
            return
        stem_dir = dest_dir / "htdemucs" / "song"
        stem_dir.mkdir(parents=True, exist_ok=True)
        for name in STEM_NAMES:
            (stem_dir / f"{name}.wav").write_bytes(b"fake-stem")

    fake_separate = types.SimpleNamespace(main=fake_main)
    fake_demucs = types.SimpleNamespace(separate=fake_separate)
    monkeypatch.setitem(sys.modules, "demucs", fake_demucs)
    monkeypatch.setitem(sys.modules, "demucs.separate", fake_separate)
    return captured


def test_build_demucs_args_standard_mode_uses_cuda_and_no_overlap_override(tmp_path):
    audio_path = tmp_path / "song.wav"
    dest_dir = tmp_path / "out"

    args = build_demucs_args(audio_path, dest_dir, cuda_available=True)

    assert args == ["-o", str(dest_dir), "-n", "htdemucs", "-d", "cuda", str(audio_path)]


def test_build_demucs_args_economic_mode_uses_cpu_and_lower_overlap(tmp_path):
    audio_path = tmp_path / "song.wav"
    dest_dir = tmp_path / "out"

    args = build_demucs_args(audio_path, dest_dir, cuda_available=False)

    assert args == [
        "-o", str(dest_dir), "-n", "htdemucs", "-d", "cpu",
        "--overlap", "0.1", str(audio_path),
    ]


def test_separate_stems_economic_mode_when_gpu_missing(tmp_path, monkeypatch):
    audio_path = tmp_path / "input" / "song.wav"
    audio_path.parent.mkdir(parents=True)
    audio_path.write_bytes(b"fake-audio")
    dest_dir = tmp_path / "output"

    captured = _install_fake_demucs(monkeypatch, dest_dir)
    hardware_status = HardwareStatus(cuda_available=False, message="sem GPU, use a via MANUAL")

    result = separate_stems(audio_path, dest_dir, hardware_status=hardware_status)

    assert result.mode == SeparationMode.ECONOMIC
    assert "--overlap" in captured["args"]
    for name in STEM_NAMES:
        assert result.stems[name].is_file()


def test_separate_stems_standard_mode_when_gpu_available(tmp_path, monkeypatch):
    audio_path = tmp_path / "input" / "song.wav"
    audio_path.parent.mkdir(parents=True)
    audio_path.write_bytes(b"fake-audio")
    dest_dir = tmp_path / "output"

    captured = _install_fake_demucs(monkeypatch, dest_dir)
    hardware_status = HardwareStatus(cuda_available=True, message="GPU ok")

    result = separate_stems(audio_path, dest_dir, hardware_status=hardware_status)

    assert result.mode == SeparationMode.STANDARD
    assert "--overlap" not in captured["args"]


def test_separate_stems_calls_hardware_check_when_status_not_given(tmp_path, monkeypatch):
    dest_dir = tmp_path / "output"
    audio_path = tmp_path / "song.wav"
    audio_path.write_bytes(b"fake-audio")
    _install_fake_demucs(monkeypatch, dest_dir)

    monkeypatch.setattr(
        "tone_matcher.pipeline.demucs_separator.check_gpu_availability",
        lambda: HardwareStatus(cuda_available=False, message="sem GPU"),
    )

    result = separate_stems(audio_path, dest_dir)

    assert result.mode == SeparationMode.ECONOMIC


def test_separate_stems_raises_when_expected_stem_is_missing(tmp_path, monkeypatch):
    audio_path = tmp_path / "song.wav"
    audio_path.write_bytes(b"fake-audio")
    dest_dir = tmp_path / "output"
    _install_fake_demucs(monkeypatch, dest_dir, create_stems=False)
    hardware_status = HardwareStatus(cuda_available=True, message="GPU ok")

    with pytest.raises(RuntimeError):
        separate_stems(audio_path, dest_dir, hardware_status=hardware_status)
