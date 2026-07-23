"""Gera o relatório Markdown de mixagem — única saída v1 do mixing_engine.

Regra de segurança inegociável: nunca gera/edita arquivo .show/.snapshot
binário/proprietário da Ui24R. write_report() sempre grava com extensão
.md, nunca outra.
"""

from __future__ import annotations

from pathlib import Path

from mixing_engine.models import ChannelMixSuggestion, MixingReport


def _format_channel(channel: ChannelMixSuggestion) -> str:
    delay_note = " (sem eco estimado)" if channel.aux_delay_pct == 0 else ""
    return "\n".join(
        [
            f"## {channel.channel_label} — {channel.instrument}",
            f"- Fader sugerido: **{channel.fader_db:+.1f} dB** (unity = 0 dB)",
            f"- Compressão: Threshold **{channel.threshold_db:.1f} dB**, Ratio **{channel.ratio:.1f}:1**",
            f"- Aux 1 (Reverb da mesa): envio **{channel.aux_reverb_pct}%**",
            f"- Aux 2 (Delay da mesa): envio **{channel.aux_delay_pct}%**{delay_note}",
            "",
        ]
    )


def generate_report(mixing_report: MixingReport) -> str:
    header = f"# Relatório de Mixagem — {mixing_report.session_id}\n"
    sections = [_format_channel(channel) for channel in mixing_report.channels]
    return header + "\n" + "\n".join(sections)


def write_report(mixing_report: MixingReport, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"{mixing_report.session_id}.md"
    path.write_text(generate_report(mixing_report), encoding="utf-8")
    return path
