import json

from tone_matcher.models.schemas import PedalBlock, PedalPatch
from tone_matcher.validation.models import Severity
from tone_matcher.validation.parsing import parse_patch_json


def _valid_json() -> str:
    patch = PedalPatch(
        device="NUX MG-30",
        blocks=(
            PedalBlock(block_id="AMP", enabled=True, params={"model": "Plexi 100W", "gain": 55}),
        ),
        confidence_score=0.8,
    )
    return patch.model_dump_json()


def test_parse_patch_json_returns_patch_and_no_issues_for_valid_json():
    patch, issues = parse_patch_json(_valid_json())

    assert issues == []
    assert patch is not None
    assert patch.device == "NUX MG-30"
    assert patch.blocks[0].params["gain"] == 55


def test_parse_patch_json_reports_malformed_json_at_the_root():
    patch, issues = parse_patch_json("{isto não é json")

    assert patch is None
    assert len(issues) == 1
    assert issues[0].rule == "FMT-01"
    assert issues[0].severity is Severity.ERROR
    assert issues[0].path == "$"
    assert "JSON inválido" in issues[0].message


def test_parse_patch_json_reports_missing_required_fields_with_their_path():
    patch, issues = parse_patch_json(json.dumps({"device": "NUX MG-30", "confidence_score": 0.5}))

    assert patch is None
    assert [issue.path for issue in issues] == ["blocks"]
    assert issues[0].rule == "FMT-01"


def test_parse_patch_json_reports_wrong_type_with_an_indexed_path():
    raw = json.dumps(
        {
            "device": "NUX MG-30",
            "blocks": [{"block_id": "AMP", "enabled": "talvez", "params": {}}],
            "confidence_score": 0.5,
        }
    )

    patch, issues = parse_patch_json(raw)

    assert patch is None
    assert [issue.path for issue in issues] == ["blocks[0].enabled"]


def test_parse_patch_json_rejects_a_json_that_is_not_an_object():
    patch, issues = parse_patch_json("[1, 2, 3]")

    assert patch is None
    assert [issue.path for issue in issues] == ["$"]


def test_parse_patch_json_flags_a_keyboard_recommendation_as_not_a_pedal_patch():
    raw = json.dumps({"match": {"preset_name": "x"}, "effects_guide": {}})

    patch, issues = parse_patch_json(raw)

    assert patch is None
    assert sorted(issue.path for issue in issues) == ["blocks", "confidence_score", "device"]
