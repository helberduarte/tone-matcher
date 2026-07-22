import sys
import types

from tone_matcher.pipeline.hardware_check import check_gpu_availability


def _install_fake_torch(monkeypatch, *, cuda_available: bool) -> None:
    fake_cuda = types.SimpleNamespace(is_available=lambda: cuda_available)
    fake_torch = types.SimpleNamespace(cuda=fake_cuda)
    monkeypatch.setitem(sys.modules, "torch", fake_torch)


def test_reports_cuda_available(monkeypatch):
    _install_fake_torch(monkeypatch, cuda_available=True)

    status = check_gpu_availability()

    assert status.cuda_available is True
    assert "GPU" in status.message


def test_reports_no_cuda_and_suggests_manual_bypass(monkeypatch):
    _install_fake_torch(monkeypatch, cuda_available=False)

    status = check_gpu_availability()

    assert status.cuda_available is False
    assert "MANUAL" in status.message


def test_missing_torch_is_treated_as_no_gpu(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", None)

    status = check_gpu_availability()

    assert status.cuda_available is False
    assert "PyTorch" in status.message
