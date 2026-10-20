from pathlib import Path

import pytest

from tone_matcher.validation.device_specs import DEVICE_SPEC_FILES, load_device_specs

SPECS_DIR = Path(__file__).resolve().parents[3] / "docs" / "hardware_specs"


@pytest.mark.parametrize("device", sorted(DEVICE_SPEC_FILES))
def test_every_registered_device_matches_the_device_field_of_its_yaml(device):
    spec, _ = load_device_specs(device, SPECS_DIR)

    assert spec["device"] == device


def test_mg30_comes_with_its_effects_catalog():
    spec, catalog = load_device_specs("NUX MG-30", SPECS_DIR)

    assert "amp_models" in spec
    assert catalog is not None
    assert "cmp" in catalog


def test_tankb_has_no_effects_catalog():
    spec, catalog = load_device_specs("M-VAVE Tank-B", SPECS_DIR)

    assert "preamp_slots" in spec
    assert catalog is None


def test_unknown_device_is_rejected_listing_the_known_ones():
    with pytest.raises(ValueError, match="desconhecido") as excinfo:
        load_device_specs("Boss GT-1", SPECS_DIR)

    assert "NUX MG-30" in str(excinfo.value)


def test_missing_yaml_file_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_device_specs("NUX MG-30", tmp_path)
