import pytest
from pydantic import ValidationError

from tone_matcher.models.schemas import HardwareStatus, InputRoute, Instrument, RouteDecision


def test_hardware_status_is_immutable():
    status = HardwareStatus(cuda_available=False, message="sem GPU")
    with pytest.raises(ValidationError):
        status.cuda_available = True


def test_route_decision_is_immutable():
    decision = RouteDecision(
        instrument=Instrument.BASS,
        route=InputRoute.MANUAL,
        source="inputs/stems_manuais/baixo/faixa.wav",
    )
    with pytest.raises(ValidationError):
        decision.route = InputRoute.LOCAL


def test_route_decision_default_warning_is_none():
    decision = RouteDecision(
        instrument=Instrument.GUITAR,
        route=InputRoute.LOCAL,
        source="https://youtu.be/abc123",
    )
    assert decision.warning is None
