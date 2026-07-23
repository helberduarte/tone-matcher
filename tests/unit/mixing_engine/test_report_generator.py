from mixing_engine.models import ChannelMixSuggestion, MixingReport
from mixing_engine.report_generator import generate_report, write_report


def _report() -> MixingReport:
    return MixingReport(
        session_id="sessao-teste",
        channels=(
            ChannelMixSuggestion(
                channel_label="Canal 3",
                instrument="Baixo (Rock Classic)",
                fader_db=-4.5,
                threshold_db=-18.0,
                ratio=3.0,
                aux_reverb_pct=12,
                aux_delay_pct=0,
            ),
        ),
    )


def test_generate_report_contains_channel_values():
    text = generate_report(_report())

    assert "Canal 3" in text
    assert "Baixo (Rock Classic)" in text
    assert "-4.5 dB" in text
    assert "-18.0 dB" in text
    assert "3.0:1" in text
    assert "12%" in text


def test_generate_report_never_mentions_show_or_snapshot_files():
    text = generate_report(_report()).lower()

    assert ".show" not in text
    assert ".snapshot" not in text


def test_write_report_always_writes_a_markdown_file(tmp_path):
    path = write_report(_report(), tmp_path)

    assert path.suffix == ".md"
    assert path.is_file()
    assert path.read_text(encoding="utf-8") == generate_report(_report())
