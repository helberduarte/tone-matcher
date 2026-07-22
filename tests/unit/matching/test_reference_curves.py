import pytest

from tone_matcher.matching.reference_curves import load_reference_curves


def test_load_reference_curves_reads_all_yaml_files(tmp_path):
    (tmp_path / "amp_a.yaml").write_text(
        "amp_id: amp_a\nband_energy_ratio:\n  bass: 0.3\n  mid: 0.7\n"
    )
    (tmp_path / "amp_b.yaml").write_text(
        "amp_id: amp_b\nband_energy_ratio:\n  bass: 0.6\n  mid: 0.4\n"
    )

    curves = load_reference_curves(tmp_path)

    assert curves == {
        "amp_a": {"bass": 0.3, "mid": 0.7},
        "amp_b": {"bass": 0.6, "mid": 0.4},
    }


def test_load_reference_curves_raises_when_directory_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_reference_curves(tmp_path / "does-not-exist")


def test_load_reference_curves_raises_on_malformed_entry(tmp_path):
    (tmp_path / "broken.yaml").write_text("amp_id: broken\n")

    with pytest.raises(ValueError):
        load_reference_curves(tmp_path)


def test_real_project_reference_curves_load_successfully():
    project_dir = (
        __import__("pathlib").Path(__file__).resolve().parents[3]
        / "docs" / "amp_reference_curves"
    )

    curves = load_reference_curves(project_dir)

    assert "jazz_clean" in curves
    assert "plexi_100w" in curves
    assert "dual_rect" in curves
    for ratios in curves.values():
        assert set(ratios) == {"bass", "mid", "presence", "brilliance"}
