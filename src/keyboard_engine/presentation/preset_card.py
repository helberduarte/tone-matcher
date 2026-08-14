"""Ficha visual de preset — Roland XPS-10 + Audio Evolution Mobile.

Diferente da guitarra/baixo (NUX MG-30/M-VAVE Tank-B), o XPS-10 **não tem
knobs de tom parametrizáveis** — pesquisa dedicada confirmou que o único
knob físico é [VOLUME]; toda edição de patch/efeito é por menu + VALUE
[-]/[+]. Por isso a seção de seleção no XPS-10 nunca usa posição de hora,
só banco/programa/preset — fiel à interface real do equipamento.

A seção de efeitos do Audio Evolution Mobile usa a mesma convenção de
"hora de relógio" de tone_matcher.presentation.knob_card só onde faz
sentido (reverb_mix_pct — um knob virtual na tela do app); low_cut_hz,
high_cut_hz e reverb_decay_s ficam em unidade real (Hz/segundos), nunca
convertidos, porque não são valores 0-100%.
"""

from __future__ import annotations

from keyboard_engine.models.schemas import EffectsGuide, KeyboardPatchMatch
from tone_matcher.presentation.knob_card import clock_position


def generate_keyboard_card(match: KeyboardPatchMatch, guide: EffectsGuide) -> str:
    lines = [
        "# Ficha de Preset — Roland XPS-10",
        "",
        "## Seleção no XPS-10 (por menu — sem knobs de tom)",
        "",
        f"- **Preset:** {match.preset_name}",
        f"- **Arquivo:** {match.sf2_path}",
        f"- **Banco {match.bank}, Programa {match.program}**",
        "",
        "## Efeitos — Audio Evolution Mobile",
        "",
        f"- **Reverb mix:** {clock_position(guide.reverb_mix_pct)} — {guide.reverb_mix_pct}%",
        f"- **Reverb decay:** {guide.reverb_decay_s}s",
        f"- **Filtro:** {guide.low_cut_hz}Hz – {guide.high_cut_hz}Hz",
        "",
        guide.notes,
        "",
        f"**Confiança:** {round(match.confidence_score * 100)}%",
    ]

    if match.warning:
        lines.append("")
        lines.append(f"⚠ {match.warning}")

    return "\n".join(lines)
