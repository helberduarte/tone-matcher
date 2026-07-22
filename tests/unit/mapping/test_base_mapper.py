import pytest

from tone_matcher.mapping.base_mapper import clamp_percent, load_hardware_spec


def test_clamp_percent_bounds_and_rounds():
    assert clamp_percent(-10) == 0
    assert clamp_percent(150) == 100
    assert clamp_percent(42.6) == 43


def test_load_hardware_spec_reads_yaml(tmp_path):
    spec_path = tmp_path / "spec.yaml"
    spec_path.write_text("device: Test\nfoo: bar\n")

    spec = load_hardware_spec(spec_path)

    assert spec == {"device": "Test", "foo": "bar"}


def test_load_hardware_spec_raises_when_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_hardware_spec(tmp_path / "missing.yaml")
