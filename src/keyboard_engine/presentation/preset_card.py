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
        "## Efeitos — Audio Evolution Mobile (ToneBoosters V4)",
        "",
        f'- **TB Reverb v4 — estilo sugerido:** {guide.reverb_type} '
        f'(busque um preset com esse nome — não é um parâmetro "Type" isolado, o plugin '
        f'escolhe o algoritmo navegando pela lista de presets, ex.: "Hall - lush reverb")',
        f"- **Reverb mix:** {clock_position(guide.reverb_mix_pct)} — {guide.reverb_mix_pct}%",
        f"- **Reverb decay:** {guide.reverb_decay_s}s",
        f"- **TB EQ v4 — Low Cut (HPF):** {guide.low_cut_hz}Hz",
        f"- **TB EQ v4 — High Cut (LPF):** {guide.high_cut_hz}Hz",
        f"- **TB Compressor v4 — modo (Smooth/Punch/Complex):** {guide.comp_character}",
        f"- **Threshold:** {guide.comp_threshold_db}dB · **Ratio:** {guide.comp_ratio}:1 · "
        f"**Attack:** {guide.comp_attack_ms}ms · **Release:** {guide.comp_release_ms}ms",
        "",
        guide.notes,
        "",
        f"**Confiança:** {round(match.confidence_score * 100)}%",
    ]

    if match.warning:
        lines.append("")
        lines.append(f"⚠ {match.warning}")

    return "\n".join(lines)
