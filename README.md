# Tone Matcher

Engenharia reversa de timbre de guitarra e baixo: recebe um áudio (multitrack, arquivo isolado ou link do YouTube), analisa o timbre e devolve a parametrização exata para duas pedaleiras:

- **NUX MG-30** (guitarra) — firmware v4.0.3
- **M-VAVE Tank-B** (baixo)

## Pipeline híbrido de stems

- **Via LOCAL (automática, grátis)**: link do YouTube ou áudio completo → `yt-dlp` baixa o áudio → HTDemucs v4 (Meta) isola `bass`/`other` localmente.
- **Via MANUAL (Moises)**: arraste um stem já isolado pelo app Moises para `inputs/stems_manuais/{guitarra,baixo}/` — o pipeline pula o demixing e vai direto para a análise DSP.

Veja a arquitetura completa e o plano de sprints em [`docs/`](docs/) e no histórico de planejamento do projeto.

## Estrutura

```
inputs/            # entradas de áudio (via YouTube, upload cru, ou stems manuais)
outputs/            # stems separados, features extraídas e patches finais
docs/hardware_specs/ # bases de dados oficiais de hardware (NUX MG-30, Tank-B, IRs externos)
src/tone_matcher/    # código-fonte (pipeline, dsp, matching, mapping)
tests/               # testes unitários e de integração
```

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
ruff check src/ tests/
mypy src/
```

Veja [`CLAUDE.md`](CLAUDE.md) para o contexto completo do projeto, convenções de código e estado atual dos sprints.
