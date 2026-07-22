# Tone Matcher — Contexto do Projeto

## Escopo

Engenharia reversa de timbre para guitarra e baixo. O sistema recebe um áudio (multitrack, arquivo isolado ou link do YouTube), analisa o timbre real do instrumento e devolve a parametrização exata para duas pedaleiras físicas:

- **NUX MG-30** (guitarra) — firmware v4.0.3, tela própria.
- **M-VAVE Tank-B** (baixo) — sem tela própria; controlada pelo app M-EFCS.

### Pipeline híbrido de stems (decisão de arquitetura central)

- **Via LOCAL (automática, grátis)**: link do YouTube ou áudio completo → `yt-dlp` → HTDemucs v4 (Meta) local, isola `bass`/`other`.
- **Via MANUAL (Moises)**: usuário arrasta um stem já isolado pelo app Moises (assinatura pessoal) para `inputs/stems_manuais/{guitarra,baixo}/` → pula demixing, vai direto para DSP.
- `input_router.py` é o único módulo que conhece as duas vias. Todo o resto do pipeline (DSP, matching, mapping) é agnóstico à origem do stem.

### Fontes de hardware (fonte de verdade, nunca hardcode no Python)

- [`docs/hardware_specs/nux_mg30_blocks.yaml`](docs/hardware_specs/nux_mg30_blocks.yaml) — 11 blocos móveis, 34 amps, EFX, IR, CMP, MOD, EQ, DLY, RVB, WAH, GATE. Firmware v4.0.3.
- [`docs/hardware_specs/mvave_tankb_blocks.yaml`](docs/hardware_specs/mvave_tankb_blocks.yaml) — cadeia fixa de 7 blocos, 9 slots de preamp, 9 slots de IR cab, tudo em escala 0–100%.
- [`docs/hardware_specs/ir_sources.yaml`](docs/hardware_specs/ir_sources.yaml) — biblioteca externa de IRs/presets comprados pelo usuário, sincronizada localmente via Google Drive Desktop (`local_path` ainda pendente — usuário vai estruturar a pasta antes de informar o caminho). **Decisão importante**: o pipeline nunca fala com a API do Google Drive — trata a pasta sincronizada como filesystem local comum.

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

```
input_router → (demucs_separator | stem manual) → dsp/* → matching/amp_matcher
             → mapping/{nux_mg30,mvave_tankb}_mapper → outputs/patches/<sessao>.json
```

Detalhes completos do fluxo, tabela de mapeamento DSP→hardware e heurística do matching engine: ver histórico de planejamento do projeto (plano de arquitetura aprovado em 2026-07-22).

## Como adicionar uma nova pedaleira no futuro

1. Criar `docs/hardware_specs/<nova_pedaleira>_blocks.yaml` seguindo a mesma estrutura (`signal_chain`, modelos por bloco, `*_params` com `range`).
2. Implementar `mapping/<nova_pedaleira>_mapper.py` herdando de `mapping/base_mapper.py`.
3. Nenhuma mudança necessária em `dsp/` ou `matching/` — eles são agnósticos ao hardware de destino.

## Estado do projeto

- **Sprint atual**: Sprint 0 concluído (scaffold do repositório). Próximo: Sprint 1 — vias de entrada híbridas (`input_router.py`, `stem_watcher.py`, `youtube_downloader.py`).
- Bases de dados de hardware (NUX MG-30 v4.0.3 e Tank-B) já registradas no escopo — não é necessário fazer scraping do manual novamente.
- Mockup de UI/UX do workspace (estilo AmpliTube + NUX Quicktone, tela por bloco fiel ao hardware) já validado com o usuário como referência visual para o frontend futuro.
