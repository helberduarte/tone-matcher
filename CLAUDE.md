# Tone Matcher — Contexto do Projeto

## Escopo

Workstation inteligente de timbres multi-instrumento. O sistema recebe um áudio (multitrack, arquivo isolado ou link do YouTube), analisa o timbre real do instrumento e devolve a parametrização (ou recomendação) para três verticais:

- **NUX MG-30** (guitarra) — firmware v4.0.3, tela própria. Parametrização automática de blocos físicos.
- **M-VAVE Tank-B** (baixo) — sem tela própria; controlada pelo app M-EFCS. Parametrização automática, guiada via tela virtual do app (não há hardware para escrever).
- **Teclado/Synth** — ecossistema híbrido: Roland XPS-10 (controlador MIDI, sem parametrização automática) + Audio Evolution Mobile (host, sem API de preset) + biblioteca local de arquivos SoundFont `.sf2`. Aqui **não há simulação de pedal**: o sistema faz uma varredura de similaridade espectral na biblioteca `.sf2` do usuário e recomenda arquivo + preset, mais um guia de efeitos de ambiência (reverb/delay/filtro) para o usuário aplicar manualmente no app. Ver [`keyboard_engine_spec.yaml`](docs/hardware_specs/keyboard_engine_spec.yaml) e [`audio_evolution_effects.yaml`](docs/hardware_specs/audio_evolution_effects.yaml) (este último com ranges estimados, a confirmar pelo usuário).

### Pipeline híbrido de stems (decisão de arquitetura central)

- **Via LOCAL (automática, grátis)**: link do YouTube ou áudio completo → `yt-dlp` → HTDemucs v4 (Meta) local, isola `bass`/`other`.
- **Via MANUAL (Moises)**: usuário arrasta um stem já isolado pelo app Moises (assinatura pessoal) para `inputs/stems_manuais/{guitarra,baixo}/` → pula demixing, vai direto para DSP.
- `input_router.py` é o único módulo que conhece as duas vias. Todo o resto do pipeline (DSP, matching, mapping) é agnóstico à origem do stem.

### Fontes de hardware (fonte de verdade, nunca hardcode no Python)

- [`docs/hardware_specs/nux_mg30_blocks.yaml`](docs/hardware_specs/nux_mg30_blocks.yaml) — 11 blocos móveis, 34 amps, EFX, IR, CMP, MOD, EQ, DLY, RVB, WAH, GATE. Firmware v4.0.3.
- [`docs/hardware_specs/mvave_tankb_blocks.yaml`](docs/hardware_specs/mvave_tankb_blocks.yaml) — cadeia fixa de 7 blocos, 9 slots de preamp, 9 slots de IR cab, tudo em escala 0–100%.
- [`docs/hardware_specs/ir_sources.yaml`](docs/hardware_specs/ir_sources.yaml) — biblioteca externa de IRs/presets comprados pelo usuário, sincronizada localmente via Google Drive Desktop (`local_path` ainda pendente — usuário vai estruturar a pasta antes de informar o caminho). **Decisão importante**: o pipeline nunca fala com a API do Google Drive — trata a pasta sincronizada como filesystem local comum.
- [`docs/hardware_specs/keyboard_engine_spec.yaml`](docs/hardware_specs/keyboard_engine_spec.yaml) — schema do índice SQLite de SoundFonts, parâmetros de renderização de sonda (FluidSynth) e regras do matching engine de teclado.
- [`docs/hardware_specs/audio_evolution_effects.yaml`](docs/hardware_specs/audio_evolution_effects.yaml) — ranges de reverb/delay/filtro do Audio Evolution Mobile. **Marcado como estimado** — confirmar contra o app real antes de v1.

## Comandos

```bash
pip install -e ".[dev]"

# Executar o pipeline
python -m tone_matcher.cli --youtube <url> --instrument guitar
python -m tone_matcher.cli --input inputs/stems_manuais/baixo/faixa.wav --instrument bass

# Testes (meta de cobertura: 80%+)
pytest -v --cov=src/tone_matcher --cov-report=term-missing

# Qualidade
ruff check src/ tests/
mypy src/
```

## Guias de codificação (específicos deste repo)

- **Imutabilidade**: `AudioFeatures`, `AmpMatch` e `PedalPatch` (em `models/schemas.py`) são `pydantic` imutáveis. Nunca mutar — sempre retornar uma nova instância.
- **Ranges de hardware nunca hardcoded**: qualquer `*_mapper.py` carrega os ranges/modelos dos YAMLs em `docs/hardware_specs/`, nunca embutidos no código Python.
- **Isolamento de dependências externas**: `pipeline/demucs_separator.py` e `pipeline/youtube_downloader.py` são os únicos pontos que conhecem Demucs/yt-dlp. `dsp/`, `matching/` e `mapping/` nunca importam essas libs diretamente.
- **Confiança de matching nunca falha silenciosamente**: se `amp_matcher.py` retornar `confidence_score` abaixo do limiar (padrão 0.6), o `PedalPatch` deve marcar isso explicitamente (`amp_match_confidence: baixa`), nunca omitir.
- **Validação de áudio na entrada**: sempre validar sample rate/canais/shape ao ler um stem em `dsp/feature_extraction.py` — é a fronteira do sistema com dados externos.
- **TDD obrigatório**: cada módulo novo entra com teste primeiro (RED → GREEN → REFACTOR). Cobertura mínima 80%.
- **`youtube_downloader.py` exige `security-reviewer`** antes de qualquer commit final, por lidar com URL externa.

## Arquitetura — visão geral

Guitarra/baixo:
```
input_router → (demucs_separator | stem manual) → dsp/* → matching/amp_matcher
             → mapping/{nux_mg30,mvave_tankb}_mapper → outputs/patches/<sessao>.json
```

Teclado/synth (módulo `src/keyboard_engine/`, paralelo e independente de `dsp/` e `matching/` do pipeline de guitarra/baixo — reaproveita apenas as mesmas primitivas de extração espectral):
```
inputs/soundfonts_library/*.sf2 → indexing/sf2_indexer.py (+ sf2_feature_extractor.py)
    → outputs/soundfont_index/index.sqlite3

input_router → (demucs_separator | stem manual) → dsp/feature_extraction.py
    → matching/soundfont_matcher.py (consulta o índice SQLite)
    → mapping/audio_evolution_mapper.py → outputs/patches/keyboard/<sessao>.json
```

Detalhes completos do fluxo, tabela de mapeamento DSP→hardware e heurística do matching engine: ver histórico de planejamento do projeto (plano de arquitetura aprovado em 2026-07-22; extensão do módulo de teclado em 2026-07-22).

## Como adicionar uma nova pedaleira no futuro

1. Criar `docs/hardware_specs/<nova_pedaleira>_blocks.yaml` seguindo a mesma estrutura (`signal_chain`, modelos por bloco, `*_params` com `range`).
2. Implementar `mapping/<nova_pedaleira>_mapper.py` herdando de `mapping/base_mapper.py`.
3. Nenhuma mudança necessária em `dsp/` ou `matching/` — eles são agnósticos ao hardware de destino.

## keyboard_engine — notas importantes

- **Pré-requisito de sistema**: `pyfluidsynth` precisa da lib `libfluidsynth` instalada no SO — não é resolvido só com `pip install`. Documentar isso no setup local antes do Sprint de indexação.
- **Indexação é incremental**: `sf2_indexer.py` sempre compara `file_hash` (sha1) antes de re-renderizar um preset — renderizar milhares de presets do zero a cada execução é caro e desnecessário.
- **Pré-filtro antes do ranking fino**: `soundfont_matcher.py` nunca compara o alvo contra o índice inteiro — sempre filtra por brilho/ataque primeiro (ver `matching.prefilter` em `keyboard_engine_spec.yaml`).
- **`audio_evolution_effects.yaml` tem ranges estimados**, não confirmados contra o app real — não tratar como fonte definitiva até o usuário validar.
- **Nunca escreve automaticamente** em Audio Evolution Mobile nem no Roland XPS-10 — a saída é sempre uma recomendação para o usuário aplicar manualmente (mesmo princípio de "guia" já usado para a Tank-B).

## Estado do projeto

- **Sprint atual**: Sprint 0 concluído (scaffold do repositório, incluindo o 3º módulo `keyboard_engine`). Próximo: Sprint 1 — vias de entrada híbridas (`input_router.py`, `stem_watcher.py`, `youtube_downloader.py`).
- Bases de dados de hardware (NUX MG-30 v4.0.3, Tank-B, e specs do keyboard_engine/Audio Evolution) já registradas no escopo — não é necessário fazer scraping de manual novamente.
- Mockup de UI/UX do workspace (estilo AmpliTube + NUX Quicktone, tela por bloco fiel ao hardware) já validado com o usuário como referência visual para o frontend futuro — ainda cobre apenas guitarra/baixo; falta desenhar a experiência de recomendação de SoundFont para o teclado.
- Sprints de implementação do `keyboard_engine` (indexação, matching, mapping) ainda não numerados formalmente — a incluir na próxima revisão do plano de sprints.
