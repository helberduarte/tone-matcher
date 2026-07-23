# Tone Matcher

Workstation inteligente de timbres multi-instrumento: recebe um áudio (multitrack, arquivo isolado ou link do YouTube), analisa o timbre e devolve a parametrização (ou recomendação) para quatro verticais:

- **Guitarra** — NUX MG-30 (firmware v4.0.3). Correspondência espectral fina contra curvas de referência (34 amps).
- **Baixo** — M-VAVE Tank-B. Classificação macro de estilo (8 categorias → 1 de 9 slots fixos) — o hardware não tem resolução para correspondência espectral fina, então nem tentamos.
- **Teclado/Synth** — Roland XPS-10 (controlador MIDI) + Audio Evolution Mobile + biblioteca local de SoundFonts `.sf2`. Indexação **semântica** (nomes de preset via `sf2utils`, sem sintetizar áudio) cruzada por similaridade de texto com tags derivadas do timbre-alvo.
- **Mixagem** — Soundcraft Ui24R como nó central de saída: sugere fader (dB), compressão de canal e envio de aux (reverb) por instrumento, entregue como relatório Markdown. **Nunca gera/edita arquivos `.show`/`.snapshot`** da mesa (formato proprietário fechado — risco de corromper o hardware em ambiente ao vivo).

> Status: Sprints 0–8 concluídos (scaffold → CLI). 132 testes, ~98% de cobertura, `ruff`/`mypy` limpos. Sprint 9 (este) é polish/documentação — nenhuma lógica nova.

## Instalação

```bash
pip install -e ".[dev]"
```

As dependências pesadas (`demucs`, `torch`, `librosa`) são reais e vão ser baixadas — se você só quer rodar os testes (que mockam essas libs), pode instalar um subconjunto leve; veja [`CLAUDE.md`](CLAUDE.md#comandos).

## Uso — um instrumento por execução

O CLI processa **um instrumento por invocação** (ver [Limitações conhecidas](#limitações-conhecidas) sobre por quê).

```bash
# Guitarra, a partir de um link do YouTube
tone-matcher --instrument guitar --youtube "https://youtu.be/exemplo"

# Guitarra, só um trecho representativo (01:15 a 02:33) — mais preciso e
# mais rápido do que analisar a música inteira, porque evita misturar
# seções com timbres diferentes e o Demucs processa menos áudio
tone-matcher --instrument guitar --youtube "https://youtu.be/exemplo" --start 01:15 --end 02:33

# Baixo, a partir de um arquivo de áudio completo
tone-matcher --instrument bass --input caminho/para/musica.wav

# Teclado — requer .sf2 em inputs/soundfonts_library/ primeiro
tone-matcher --instrument keyboard --youtube "https://youtu.be/exemplo"
```

`--start`/`--end` só valem com `--youtube` (ignorados com `--input`/via MANUAL, que já são um arquivo/stem só); aceitam segundos ou `MM:SS`/`HH:MM:SS`, e precisam vir os dois juntos.

**Via MANUAL (mais precisa para guitarra/teclado)**: arraste um stem já isolado (ex.: exportado do app Moises) para a pasta do instrumento antes de rodar — o pipeline detecta o arquivo e pula a separação automática:

```
inputs/stems_manuais/guitarra/minha_faixa.wav
inputs/stems_manuais/baixo/minha_faixa.wav
inputs/stems_manuais/teclado/minha_faixa.wav
```

Se houver um arquivo em uma dessas pastas, ele sempre tem prioridade sobre `--youtube`/`--input`.

### Saída

| Instrumento | Arquivo gerado |
|---|---|
| Guitarra | `outputs/patches/guitar.json` (`PedalPatch` — blocos da MG-30) |
| Baixo | `outputs/patches/bass.json` (`PedalPatch` — blocos da Tank-B) |
| Teclado | `outputs/patches/keyboard/recommendation.json` (preset `.sf2` recomendado + guia de efeitos) |

## Pipeline híbrido de stems

- **Via LOCAL (automática, grátis)**: link do YouTube ou áudio completo → `yt-dlp` baixa o áudio → HTDemucs v4 (Meta) isola `vocals`/`drums`/`bass`/`other` localmente. Roda em modo econômico automaticamente se não houver GPU CUDA disponível (ver aviso no terminal).
- **Via MANUAL (Moises)**: arraste um stem já isolado para `inputs/stems_manuais/{guitarra,baixo,teclado}/` — pula o demixing, vai direto para a análise DSP.

## Limitações conhecidas

- **HTDemucs padrão não separa guitarra de teclado.** O modelo de 4 stems (`vocals`/`drums`/`bass`/`other`) joga guitarra e teclado juntos no stem `other`. Na via LOCAL, o CLI usa esse stem como aproximação e **avisa explicitamente no terminal** quando isso acontece. Para guitarra/teclado, prefira a via MANUAL (Moises) — o baixo não tem esse problema, tem stem dedicado.
- **Um instrumento por execução.** O comando não gera "pacote completo" (3 presets + relatório de mixagem) numa única rodada — isso exigiria coordenar a referência de loudness do `mixing_engine` entre múltiplos instrumentos processados juntos, fora de escopo por ora. Rode o comando uma vez por instrumento.
- **Heurísticas, não medições de laboratório.** Curvas de referência da guitarra (`docs/amp_reference_curves/*.yaml`), classificação de estilo do baixo, tags semânticas do teclado e sugestões de mixagem são todas heurísticas determinísticas documentadas como estimativas — não foram calibradas contra hardware real. Todo resultado de baixa confiança vem com aviso explícito (`warning` no JSON / `[aviso]` no terminal), nunca falha silenciosamente.
- **Delay não é estimado.** `dsp/spatial_analysis.py` só mede RT60 (cauda de reverb), não tempo de eco — os blocos de delay/aux de delay ficam sempre desligados/zerados em vez de receberem um valor inventado.

## Pendências aguardando confirmação do usuário

Estes itens estão marcados `TODO`/`estimado` nos arquivos e não bloqueiam o uso, mas os valores podem não bater com o hardware real até serem confirmados:

- [`config.json`](config.json) — `input_list` da Ui24R (mapeamento de canais é só um exemplo ilustrativo).
- [`docs/hardware_specs/soundcraft_ui24r_spec.yaml`](docs/hardware_specs/soundcraft_ui24r_spec.yaml) — faixa real de fader (dB).
- [`docs/hardware_specs/audio_evolution_effects.yaml`](docs/hardware_specs/audio_evolution_effects.yaml) — nomes/ranges reais dos efeitos do Audio Evolution Mobile.
- [`docs/hardware_specs/ir_sources.yaml`](docs/hardware_specs/ir_sources.yaml) — caminho local da biblioteca externa de IRs (Google Drive).

## Troubleshooting

**"Nenhuma GPU CUDA detectada" / separação lenta em CPU** — normal sem placa Nvidia; o HTDemucs pode levar 15–30min por música em CPU. O aviso sugere a via MANUAL (Moises) como alternativa mais rápida para aquela sessão.

**`ValueError: Nenhum preset .sf2 indexado`** — a pasta `inputs/soundfonts_library/` está vazia. Copie seus arquivos `.sf2` para lá antes de rodar `--instrument keyboard`.

**`ValueError: URL inválida (host não é do YouTube)`** — `youtube_downloader.py` só aceita `youtube.com`, `www.youtube.com`, `youtu.be` e `m.youtube.com` por segurança; links encurtados de terceiros não passam.

**Resultado guitarra/teclado "estranho" vindo da via LOCAL** — veja [Limitações conhecidas](#limitações-conhecidas); é o stem `other` compartilhado. Isole a faixa manualmente e use a via MANUAL.

**Confiança baixa (`warning` no JSON de saída)** — o matching/classificação não encontrou uma correspondência forte. Trate o resultado como ponto de partida, não como configuração final; ajuste manualmente no equipamento.

## Estrutura

```
config.json                  # input_list da Ui24R (TODO) + propriedades das pedaleiras
inputs/                      # entradas de áudio (via YouTube, upload cru, ou stems manuais)
inputs/soundfonts_library/   # biblioteca local de arquivos .sf2 do usuário
inputs/stems_manuais/{guitarra,baixo,teclado}/  # via MANUAL (Moises)
outputs/                     # stems separados, features extraídas e patches finais
outputs/soundfont_index/     # índice SQLite (metadados) dos presets .sf2
outputs/mixing_reports/      # relatórios .md de mixagem por sessão
docs/hardware_specs/         # bases oficiais de hardware (NUX MG-30, Tank-B, Audio Evolution, Ui24R, IRs externos)
docs/amp_reference_curves/   # curvas de referência espectral por amp (guitarra)
src/tone_matcher/            # pipeline de guitarra/baixo + cli.py (pipeline, dsp, matching, mapping)
src/keyboard_engine/         # módulo de teclado (indexing, matching, mapping — SoundFonts, indexação semântica)
src/mixing_engine/           # módulo de mixagem (Ui24R) — gain staging, compressão, aux sends, relatório
tests/unit/                  # testes unitários (espelham a estrutura de src/)
```

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest                       # 132 testes, ~98% cobertura combinada (3 pacotes)
ruff check src/ tests/
mypy src/
```

Regras de codificação, decisões de arquitetura e estado sprint-a-sprint: [`CLAUDE.md`](CLAUDE.md).
