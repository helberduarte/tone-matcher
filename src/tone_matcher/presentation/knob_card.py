"""Ficha visual de preset — knob / posição de hora / percentual.

Convenção de apresentação (7h→12h→5h, 11 posições), inspirada no PDF de
referência do usuário (Tank_B_Presets_Customizados) — validada contra os
valores reais desse PDF (33%→10h, 42%→11h, 50%→12h, 58%→1h, 67%→2h, 75%→3h).

**Não é uma especificação mecânica do fabricante.** Pesquisa dedicada (ver
docs/hardware_specs/*.yaml) confirmou que NUX MG-30 e M-VAVE Tank-B não têm
ângulo/curva de potenciômetro documentado oficialmente — os controles são
encoders digitais, a "posição de hora" aqui é só uma leitura visual rápida
de um valor 0–100%, nunca um dado calibrado no hardware.
"""

from __future__ import annotations

from tone_matcher.models.schemas import PedalPatch

_CLOCK_SEQUENCE = ("7h", "8h", "9h", "10h", "11h", "12h", "1h", "2h", "3h", "4h", "5h")
_NON_PERCENT_PARAMS = {"model", "type", "slot"}


def clock_position(percent: float) -> str:
    clamped = max(0.0, min(100.0, percent))
    # Arredonda sempre pra cima em empate (.5) — round() do Python usa
    # banker's rounding (round-half-to-even), que diverge do Math.round()
    # do JS (sempre round-half-up). O frontend replica essa mesma fórmula
    # (clockPosition em utils/format.ts) — precisa ser byte-a-byte igual.
    index = int(clamped / 100 * (len(_CLOCK_SEQUENCE) - 1) + 0.5)
    return _CLOCK_SEQUENCE[index]


def _is_percent_param(key: str, value: float | int | str) -> bool:
    return isinstance(value, (int, float)) and not key.endswith("_db") and key not in _NON_PERCENT_PARAMS


def _format_param(key: str, value: float | int | str) -> str:
    if _is_percent_param(key, value):
        return f"{clock_position(float(value))} — {float(value):.0f}%"
    return str(value)


def generate_preset_card(patch: PedalPatch, device_label: str) -> str:
    lines = [f"# Ficha de Preset — {device_label}", ""]

    for block in patch.blocks:
        status = "ativo" if block.enabled else "desligado"
        lines.append(f"## {block.block_id} ({status})")
        lines.append("")
        if block.params:
            lines.append("| Parâmetro | Posição |")
            lines.append("|---|---|")
            for key, value in block.params.items():
                lines.append(f"| {key} | {_format_param(key, value)} |")
            lines.append("")

    lines.append(f"**Confiança:** {round(patch.confidence_score * 100)}%")
    if patch.warning:
        lines.append("")
        lines.append(f"⚠ {patch.warning}")

    return "\n".join(lines)
