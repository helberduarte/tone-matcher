# Tone Matcher

Workstation inteligente de timbres multi-instrumento: recebe um áudio (multitrack, arquivo isolado ou link do YouTube), analisa o timbre e devolve a parametrização (ou recomendação) para três verticais:

- **Guitarra** — NUX MG-30 (firmware v4.0.3)
- **Baixo** — M-VAVE Tank-B
- **Teclado/Synth** — ecossistema híbrido: Roland XPS-10 (controlador MIDI) + Audio Evolution Mobile + biblioteca local de SoundFonts `.sf2`. Indexação **semântica** (nomes de preset via `sf2utils`, sem sintetizar áudio) cruzada por similaridade de texto com uma descrição do timbre-alvo — recomenda arquivo + preset, além de um guia de efeitos de ambiência.
- **Mixagem** — Soundcraft Ui24R como nó central de saída: sugere fader (dB), compressão de canal e envio de aux (reverb/delay da mesa) por instrumento, entregue como relatório Markdown. **Nunca gera/edita arquivos `.show`/`.snapshot`** da mesa (formato proprietário fechado — risco de corromper o hardware em ambiente ao vivo).

## Pipeline híbrido de stems

- **Via LOCAL (automática, grátis)**: link do YouTube ou áudio completo → `yt-dlp` baixa o áudio → HTDemucs v4 (Meta) isola `bass`/`other` localmente.
- **Via MANUAL (Moises)**: arraste um stem já isolado pelo app Moises para `inputs/stems_manuais/{guitarra,baixo}/` — o pipeline pula o demixing e vai direto para a análise DSP.

Veja a arquitetura completa e o plano de sprints em [`docs/`](docs/) e no histórico de planejamento do projeto.

## Estrutura

```
config.json                 # input_list da Ui24R (TODO) + propriedades das pedaleiras
inputs/                      # entradas de áudio (via YouTube, upload cru, ou stems manuais)
inputs/soundfonts_library/   # biblioteca local de arquivos .sf2 do usuário
outputs/                     # stems separados, features extraídas e patches finais
outputs/soundfont_index/     # índice SQLite (metadados) dos presets .sf2
outputs/mixing_reports/      # relatórios .md de mixagem por sessão
docs/hardware_specs/         # bases oficiais de hardware (NUX MG-30, Tank-B, Audio Evolution, Ui24R, IRs externos)
src/tone_matcher/            # pipeline de guitarra/baixo (pipeline, dsp, matching, mapping)
src/keyboard_engine/         # módulo de teclado (indexing, matching, mapping — SoundFonts, indexação semântica)
src/mixing_engine/           # módulo de mixagem (Ui24R) — gain staging, compressão, aux sends, relatório
tests/                       # testes unitários e de integração
```

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
ruff check src/ tests/
mypy src/
```

Veja [`CLAUDE.md`](CLAUDE.md) para o contexto completo do projeto, convenções de código e estado atual dos sprints.
