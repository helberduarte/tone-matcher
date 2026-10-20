import pytest

from tone_matcher.validation.models import Severity
from tone_matcher.validation.param_checks import check_param_value, normalize_name, range_of

LABEL = "blocks[CMP]"


def _summary(issues):
    return [(issue.rule, issue.severity, issue.path) for issue in issues]


# ---------- normalize_name ----------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("  Plexi   100W ", "plexi 100w"), ("ST Singer", "st singer"), (42, "42")],
)
def test_normalize_name_ignores_case_and_extra_spaces(raw, expected):
    assert normalize_name(raw) == expected


# ---------- range_of ----------


def test_range_of_reads_the_range_of_a_param_definition():
    assert range_of({"range": [-96, 0], "unit": "dB"}) == (-96.0, 0.0)


def test_range_of_accepts_a_bare_two_number_list_like_param_scale():
    assert range_of([0, 100]) == (0.0, 100.0)


@pytest.mark.parametrize(
    "definition", [None, {}, {"range": None}, {"range": [1]}, {"range": ["a", "b"]}, "texto"]
)
def test_range_of_returns_none_when_there_is_no_usable_range(definition):
    assert range_of(definition) is None


# ---------- check_param_value ----------


@pytest.mark.parametrize("value", [0, 50, 100, 33.5])
def test_check_param_value_accepts_numbers_inside_the_range(value):
    assert check_param_value(LABEL, "sustain", value, (0.0, 100.0)) == []


@pytest.mark.parametrize("value", [-1, 100.5, 101, 1000])
def test_check_param_value_flags_numbers_outside_the_range(value):
    issues = check_param_value(LABEL, "sustain", value, (0.0, 100.0))

    assert _summary(issues) == [("RANGE-01", Severity.ERROR, "blocks[CMP].params.sustain")]


def test_check_param_value_flags_text_where_a_number_is_expected():
    issues = check_param_value(LABEL, "sustain", "alto", (0.0, 100.0))

    assert _summary(issues) == [("PARAM-02", Severity.ERROR, "blocks[CMP].params.sustain")]


def test_check_param_value_skips_the_range_check_when_there_is_no_range():
    assert check_param_value(LABEL, "sustain", 9999, None) == []


def test_check_param_value_flags_text_even_without_a_range():
    issues = check_param_value(LABEL, "sustain", "x", None)

    assert [issue.rule for issue in issues] == ["PARAM-02"]
