# Tone Matcher — Contexto do Projeto

## Escopo

Workstation inteligente de timbres multi-instrumento, projetada sob uma filosofia de **design defensivo**: cada vertical é limitada deliberadamente pela capacidade real do hardware/software de destino, nunca por uma promessa de precisão que o destino não consegue reproduzir. O sistema recebe um áudio (multitrack, arquivo isolado ou link do YouTube) e devolve, numa única rodada, o pacote completo para 4 verticais:

- **NUX MG-30** (guitarra) — firmware v4.0.3, tela própria. Único destino com resolução suficiente para correspondência espectral fina (34 amps, EQ paramétrico) — usa `matching/amp_matcher.py` (distância espectral).
- **M-VAVE Tank-B** (baixo) — sem tela própria, 9 slots fixos de preamp, EQ de 3 bandas em 0–100%. **Não** tenta replicar curva espectral fina — usa `matching/style_classifier.py` (classificação macro por estilo, ver seção abaixo). Resultado é uma aproximação comercial, nunca um clone.
- **Teclado/Synth** — Roland XPS-10 (controlador MIDI, sem parametrização automática) + Audio Evolution Mobile (host, sem API de preset) + biblioteca local de `.sf2`. Indexação **semântica/textual** dos nomes de preset (não sintetiza áudio de cada preset) — ver seção abaixo. Saída: recomendação de arquivo+preset, mais guia de efeitos de ambiência.
- **Soundcraft Ui24R** (mixagem) — nó central de saída. Sugere fader (dB), compressão de canal e envio de aux (reverb/delay da mesa) por instrumento. **Nunca gera/edita arquivos `.show`/`.snapshot`** — ver regra de segurança abaixo.

### Pipeline híbrido de stems (decisão de arquitetura central — vale para os 3 instrumentos)

- **Via LOCAL (automática, grátis)**: link do YouTube ou áudio completo → `yt-dlp` → HTDemucs v4 (Meta) local, isola `bass`/`other`/etc.
- **Via MANUAL (Moises)**: usuário arrasta um stem já isolado pelo app Moises (assinatura pessoal) para `inputs/stems_manuais/{guitarra,baixo,teclado}/` → pula demixing, vai direto para DSP.
- `input_router.py` é o único módulo que conhece as duas vias, e roteia entre os 3 instrumentos a partir do mesmo ponto de entrada — não há três pipelines de roteamento separados.
- **Checagem de hardware obrigatória antes do Demucs**: `pipeline/hardware_check.py` verifica `torch.cuda.is_available()` antes de qualquer separação local. Sem GPU, o HTDemucs pode levar 15–30min por música em CPU — o sistema **avisa explicitamente** e sugere a via MANUAL (Moises) para aquela sessão, em vez de rodar silenciosamente por meia hora. Se o usuário insistir, roda em "modo econômico" (segmentação mais rápida, qualidade ligeiramente menor).

### Fontes de hardware (fonte de verdade, nunca hardcode no Python)

- [`docs/hardware_specs/nux_mg30_blocks.yaml`](docs/hardware_specs/nux_mg30_blocks.yaml) — 11 blocos móveis, 34 amps, EFX, IR, CMP, MOD, EQ, DLY, RVB, WAH, GATE. Firmware v4.0.3.
- [`docs/hardware_specs/mvave_tankb_blocks.yaml`](docs/hardware_specs/mvave_tankb_blocks.yaml) — cadeia fixa de 7 blocos, 9 slots de preamp (8 auto-selecionáveis + 1 custom do usuário), 9 slots de IR cab, tudo em escala 0–100%.
- [`docs/hardware_specs/ir_sources.yaml`](docs/hardware_specs/ir_sources.yaml) — biblioteca externa de IRs/presets comprados pelo usuário, sincronizada localmente via Google Drive Desktop (`local_path` ainda pendente). Pipeline nunca fala com a API do Google Drive — trata como filesystem local comum.
- [`docs/hardware_specs/keyboard_engine_spec.yaml`](docs/hardware_specs/keyboard_engine_spec.yaml) — schema do índice SQLite (metadados, não áudio) e regras do matching semântico. **Revisado em 2026-07-22**: abandona a abordagem de renderização via FluidSynth por gargalo de processamento; ver seção "keyboard_engine" abaixo.
- [`docs/hardware_specs/audio_evolution_effects.yaml`](docs/hardware_specs/audio_evolution_effects.yaml) — ranges de reverb/delay/filtro do Audio Evolution Mobile. **Marcado como estimado** — confirmar contra o app real antes de v1.
- [`docs/hardware_specs/soundcraft_ui24r_spec.yaml`](docs/hardware_specs/soundcraft_ui24r_spec.yaml) — faixa de fader (dB, estimada), estrutura de compressão/aux, e a regra de segurança da mesa.
- [`config.json`](config.json) — `input_list` real da Ui24R (**TODO pendente** — o mapeamento atual é só um exemplo ilustrativo do usuário, não confirmado) e propriedades das pedaleiras.

### `src/webapp_api/` — camada de API read-only do frontend (Sprint 10)

- **Isolamento total**: `webapp_api` nunca reimplementa lógica de `tone_matcher`/`keyboard_engine`/`mixing_engine` — só lê arquivos já escritos em `outputs/` (`outputs_reader.py`). Não chama o pipeline nesta versão. Teste de regressão explícito (`test_webapp_api_source_never_imports_pipeline_business_logic`) faz análise estática (`ast`) dos imports do pacote e falha se qualquer arquivo de `src/webapp_api/` importar `tone_matcher`/`keyboard_engine`/`mixing_engine`.
- **4 endpoints**: `GET /health`, `GET /patches/{instrument}` (lê `outputs/patches/{guitar,bass}.json` ou `outputs/patches/keyboard/recommendation.json` — mesmos caminhos que `cli.py` já escreve), `GET /mixing-reports/{session_id}` (lê `outputs/mixing_reports/{session_id}.md`, mesmo caminho que `report_generator.write_report()` já escreve), `POST /match` (Sprint 11 — ver abaixo).
- **`session_id` é fronteira de entrada não confiável**: `is_valid_session_id()` restringe a `[A-Za-z0-9_-]+` antes de tocar o disco — barra travessia de diretório (`..`, `/`, `\`) via path param.
- **FastAPI/uvicorn isolados da instalação padrão do CLI**: entram só no extra `[project.optional-dependencies].webapp` do `pyproject.toml` (`pip install -e ".[webapp]"`). `httpx` (exigido pelo `TestClient`) entra no extra `dev`.
- **Uso**: `create_app(outputs_dir: Path, base_dir: Path | None = None) -> FastAPI` em `app.py` é a fábrica testável (usada com `outputs_dir`/`base_dir` = subpastas de `tmp_path` nos testes); `main.py` instancia `app = create_app(OUTPUTS_DIR, base_dir=INPUTS_DIR)` contra `outputs/`/`inputs/` reais do projeto, entrypoint pra `uvicorn webapp_api.main:app`.

### `POST /match` (Sprint 11) — wiring pro pipeline real

- **Exceção deliberada e única ao isolamento**: `match_service.run_match()` é o único ponto de `webapp_api` que importa `tone_matcher` além do necessário para leitura — mas só `tone_matcher.cli` (via `import tone_matcher.cli as cli`, chamadas por atributo do módulo) e `tone_matcher.models.schemas.Instrument`. **Nunca** importa `tone_matcher.matching`/`mapping`/`pipeline` diretamente, nem `keyboard_engine`/`mixing_engine` em nenhuma hipótese — reaproveita `cli.resolve_stem_path()`/`cli.extract_features()`/`cli.run_guitar_pipeline()`/`cli.run_bass_pipeline()`/`cli.run_keyboard_pipeline()`, que já fazem toda a orquestração testada. Regra verificada por teste de regressão estático (`test_match_service_never_reaches_into_pipeline_internals_directly`), separado do teste que garante os 3 endpoints GET read-only (`test_read_only_endpoints_never_import_pipeline_business_logic`).
- **Corpo da requisição** (`MatchRequest`, pydantic): `instrument` (`guitar`\|`bass`\|`keyboard`), `youtube_url?`, `input_path?`, `start?`, `end?` — mesmos parâmetros de `tone-matcher --instrument ... --youtube/--input --start --end`.
- **Grava o resultado no mesmo caminho que o CLI já escreve** (`outputs/patches/{guitar,bass}.json` ou `outputs/patches/keyboard/recommendation.json`) e devolve `{"result": <patch json>, "warning": <str|null>}` — o `warning` é o mesmo aviso que o CLI imprime no terminal (ex.: stem `other` aproximado para guitarra/teclado na via LOCAL), nunca omitido.
- **`ValueError` do pipeline vira `400`** (ex.: `run_keyboard_pipeline` levanta `ValueError` quando a biblioteca `.sf2` está vazia — mesmo comportamento já testado em `test_cli.py`).
- Testes usam o mesmo padrão de mock de `tests/unit/test_cli.py`: `monkeypatch.setattr("tone_matcher.cli.resolve_stem_path", ...)` etc. — patcheando o atributo do módulo `tone_matcher.cli`, não uma referência importada isoladamente, então o mock funciona independente de quem chama.
- **CORS restrito a localhost** (`LOCAL_FRONTEND_ORIGINS` em `app.py`): só `localhost`/`127.0.0.1` nas portas 5173/4173 (dev/preview do Vite) — o frontend nunca precisa de acesso de origens externas.

### `frontend/` — app web (Sprint 12)

- **Stack**: Vite + React + TypeScript + Tailwind v4 (config CSS-first via `@theme` em `src/index.css`, sem `tailwind.config.js`). Testes com Vitest + Testing Library, lint com `oxlint`.
- **Isolamento**: fala **só** com `webapp_api` via `fetch` (`src/api/client.ts`), nunca importa nada de Python nem duplica lógica do pipeline — `src/types.ts` é só um espelho tipado do JSON que a API já devolve.
- **Tema dark por vertical**: `guitar` (âmbar), `bass` (ciano), `keyboard` (roxo/violeta) — tokens em `@theme` de `src/index.css`, consumidos como classes Tailwind (`bg-guitar`, `text-bass`, etc.).
- **Tela "Biblioteca de patches"** (`src/screens/Library.tsx`, Sprint 12): busca `GET /patches/{guitar,bass,keyboard}` em paralelo ao montar e renderiza um `InstrumentCard` por instrumento em 4 estados (`loading`/`empty`/`error`/`ready`) — nunca esconde `warning` de baixa confiança, sempre mostra como banner.
- **`VITE_API_BASE_URL`** (`.env.example`) aponta pro backend local (`http://127.0.0.1:8000` por padrão) — nunca hardcoded no código.
- **Tela "Analisar áudio"** (`src/screens/Analyze.tsx`, Sprint 13): formulário (instrumento, link do YouTube, caminho local, início/fim) → `POST /match` → `ResultPanel` (`src/components/ResultPanel.tsx`) com o resultado completo — todos os blocos da pedaleira (não só a contagem, como na biblioteca) ou preset+guia de efeitos do teclado. Estados de carregamento (`Analisando…`, botão desabilitado) e erro (mensagem exata devolvida pelo backend em `detail`, via `ApiError`) sempre visíveis. **Dois avisos distintos, ambos sempre exibidos**: o `warning` da resposta (roteamento — ex. stem `other` aproximado) e o `warning` do próprio patch (confiança de matching) — nunca escondidos, nunca fundidos num só.
- `App.tsx` tem navegação simples por abas (Biblioteca/Analisar, sem router) — cada aba desmonta a outra, então voltar pra Biblioteca sempre busca os patches mais recentes de novo (útil depois de gerar um novo via Analisar).
- `Row`/`WarningBanner` (`src/components/primitives.tsx`) e `formatConfidence` (`src/utils/format.ts`) são compartilhados entre `InstrumentCard` (compacto) e `ResultPanel` (completo) — nunca duplicados.
- Validado manualmente com `uvicorn` + `npm run dev` lado a lado (Sprints 12 e 13): fluxo completo pela UI (form → loading → resultado real) contra o arquivo real `EG 1.wav`, mesmo resultado do teste via CLI/curl (Plexi 100W, 86% confiança) — sem erro de CORS/console.

## Comandos

```bash
pip install -e ".[dev]"

# Um instrumento por invocação
python -m tone_matcher.cli match --youtube <url> --instrument guitar
python -m tone_matcher.cli match --input inputs/stems_manuais/baixo/faixa.wav --instrument bass
python -m tone_matcher.cli match --input inputs/stems_manuais/teclado/faixa.wav --instrument keyboard

# Pacote completo (guitarra + baixo + teclado + relatório de mixagem, 1 sessão)
python -m tone_matcher.cli package --youtube <url>

# Testes (meta de cobertura: 80%+)
pytest -v --cov=src/tone_matcher --cov-report=term-missing

# Qualidade
ruff check src/ tests/
mypy src/
```

## Guias de codificação (específicos deste repo)

- **Imutabilidade**: `AudioFeatures`, `AmpMatch`, `StyleMatch`, `KeyboardPatchMatch`, `PedalPatch`, `MixingReport` (pydantic) são sempre imutáveis. Nunca mutar — sempre retornar uma nova instância.
- **Ranges de hardware nunca hardcoded**: qualquer `*_mapper.py`/`mixing_engine/*.py` carrega ranges/modelos dos YAMLs em `docs/hardware_specs/`, nunca embutidos no código Python.
- **Isolamento de dependências externas**: `pipeline/demucs_separator.py` e `pipeline/youtube_downloader.py` são os únicos pontos que conhecem Demucs/yt-dlp. `dsp/`, `matching/` e `mapping/` nunca importam essas libs diretamente.
- **Confiança de matching nunca falha silenciosamente**: se qualquer matcher (`amp_matcher.py`, `style_classifier.py`, `semantic_matcher.py`) retornar confiança abaixo do limiar (padrão 0.6), a saída marca isso explicitamente (`confidence: baixa`), nunca omite.
- **Validação de áudio na entrada**: sempre validar sample rate/canais/shape ao ler um stem em `dsp/feature_extraction.py` — é a fronteira do sistema com dados externos.
- **TDD obrigatório**: cada módulo novo entra com teste primeiro (RED → GREEN → REFACTOR). Cobertura mínima 80%.
- **`youtube_downloader.py` exige `security-reviewer`** antes de qualquer commit final, por lidar com URL externa.
- **Tank-B nunca tenta correspondência espectral fina**: `style_classifier.py` é uma árvore de decisão de classificação macro (8 categorias de estilo → 1 dos 9 slots), não uma distância espectral contra curva de referência. O hardware não tem resolução para justificar a segunda abordagem.
- **`keyboard_engine` nunca sintetiza áudio de presets `.sf2`**: `sf2_indexer.py` lê só metadados (via `sf2utils`). O matching é semântico/textual (`audio_tagger.py` + `semantic_matcher.py`), não áudio-contra-áudio. A dependência `pyfluidsynth`/`libfluidsynth` fica opcional (extra `audio-based-sf2-matching`), não obrigatória.
- **`mixing_engine` nunca gera/edita arquivos `.show`/`.snapshot` da Ui24R** — formato proprietário fechado da Harman; um arquivo malformado pode travar a mesa em ambiente ao vivo. A única saída v1 é um relatório Markdown (`report_generator.py`). O cliente WebSocket de controle ao vivo é experimental/opt-in, documentado mas não implementado, e nunca deve ser acionado automaticamente pelo pipeline — sempre disparo manual do usuário.

## Arquitetura — visão unificada

```
                         ┌─ hardware_check.py (GPU/CUDA?) ─┐
[YouTube | upload | stem manual] → input_router.py ────────┴──► (demucs_separator | stem manual)
                                                                          │
                                                            dsp/feature_extraction.py
                                                            dsp/dynamics_analysis.py
                                                            dsp/eq_analysis.py
                                                            dsp/spatial_analysis.py
                                                                          │
                                                     AudioFeatures (imutável, compartilhado)
                                                                          │
                ┌──────────────────┬──────────────────────┬──────────────┴───────────────┐
                ▼                  ▼                      ▼                              ▼
     matching/amp_matcher   matching/style_classifier   keyboard_engine/matching/*    mixing_engine/*
     (guitarra, espectral)  (baixo, classificação)      (teclado, semântico)          (Ui24R, todos os stems)
                │                  │                      │                              │
     mapping/nux_mg30_mapper  mapping/mvave_tankb_mapper  keyboard_engine/mapping/     report_generator.py
                │                  │                 audio_evolution_mapper.py            │
                ▼                  ▼                      ▼                              ▼
   outputs/patches/*.json (guitarra, baixo, teclado)                        outputs/mixing_reports/*.md
```

`src/keyboard_engine/` e `src/mixing_engine/` são módulos paralelos e independentes de `src/tone_matcher/dsp` e `matching` — reaproveitam apenas as mesmas primitivas de extração de features (`AudioFeatures`), nunca duplicam lógica de DSP.

## keyboard_engine — notas importantes

- **Indexação é só metadados**: `sf2_indexer.py` usa `sf2utils` para ler banco/programa/nome de preset — nunca sintetiza áudio. Incremental via `file_hash` (sha1).
- **Matching é semântico, não espectral**: `audio_tagger.py` deriva uma descrição textual do timbre-alvo a partir de `AudioFeatures` (regras determinísticas de bucket, sem LLM externo); `semantic_matcher.py` compara essa descrição contra `preset_name` via similaridade de texto (`rapidfuzz`).
- **`audio_evolution_effects.yaml` tem ranges estimados**, não confirmados contra o app real — não tratar como fonte definitiva até o usuário validar.
- **Nunca escreve automaticamente** em Audio Evolution Mobile nem no Roland XPS-10 — saída é sempre recomendação manual.

## matching/style_classifier.py (Tank-B) — notas importantes

- Classifica o stem de baixo em 1 de 8 categorias de estilo (mapeadas 1:1 aos slots auto-selecionáveis da Tank-B: clean, vintage tube, modern slap, rock classic, overdrive, distortion, fuzz, synth). O slot 9 (`custom_user`) nunca é escolhido automaticamente.
- EQ resultante é grosseiro e quantizado em degraus de 10% — nunca uma curva fina.
- Expectativa documentada para o usuário: **aproximação comercial, não clone**.

## mixing_engine — notas importantes

- **Regra inegociável**: nunca gerar, editar ou enviar arquivo `.show`/`.snapshot` binário/proprietário da Ui24R.
- `gain_staging.py`: `fader_db_sugerido = referencia_db - stem_db` (loudness relativo via RMS/librosa), sujeito ao range de `docs/hardware_specs/soundcraft_ui24r_spec.yaml`.
- `channel_compression.py` e `aux_send_estimator.py` reaproveitam `dsp/dynamics_analysis.py` e `dsp/spatial_analysis.py` já existentes — nunca duplicam extração de features.
- `report_generator.py` é a única saída v1 (Markdown, `outputs/mixing_reports/<sessao>.md`).
- `websocket_client.py` é **experimental/opt-in, sem sprint numerado** — protocolo reverso-comunitário não documentado oficialmente pela Harman. Nunca acionado automaticamente.
- `config.json.soundcraft_ui24r.input_list` está com `status: TODO` — o mapeamento de canais atual é ilustrativo, não confirmado pelo usuário.

## Como adicionar uma nova pedaleira/dispositivo no futuro

1. Criar `docs/hardware_specs/<novo_dispositivo>_spec.yaml` seguindo a mesma estrutura (ranges sempre com `range`/`status`, nunca hardcoded).
2. Implementar o mapper/matcher correspondente, herdando de `mapping/base_mapper.py` quando aplicável.
3. Decidir explicitamente o nível de precisão do matching **antes de codificar**, com base na resolução real do hardware — não assumir que "mais IA" resolve limitação física (ver decisão da Tank-B acima).
4. Nenhuma mudança necessária em `dsp/` — todos os módulos consomem `AudioFeatures` do mesmo jeito.

## Ficha visual de preset (src/tone_matcher/presentation/, src/keyboard_engine/presentation/)

- **Origem**: usuário trouxe um PDF de referência (`Tank_B_Presets_Customizados.pdf`) com knobs listados como "posição de hora" (10h, 12h, 1h...) + percentual — formato mais tátil pra ler ao lado da pedaleira do que JSON cru. Pesquisa dedicada (2026-08-10, 2 relatórios) confirmou que **nenhum dos 3 equipamentos (NUX MG-30, M-VAVE Tank-B, Roland XPS-10) tem especificação oficial de ângulo/curva de potenciômetro** — são controles digitais (encoders), não pots analógicos com batente físico.
- **`tone_matcher/presentation/knob_card.py`**: `clock_position(percent) -> str` mapeia 0–100% em 11 posições (7h→12h→5h) — **convenção de apresentação, nunca especificação mecânica do fabricante** (documentado explicitamente nos YAMLs de MG-30/Tank-B). Validado byte-a-byte contra os valores do PDF do usuário (33%→10h, 42%→11h, 50%→12h, 58%→1h, 67%→2h, 75%→3h). `generate_preset_card(patch, device_label)` gera o markdown completo por bloco; params com sufixo `_db` ou nomes `model`/`type`/`slot` **nunca** viram hora (ficam em unidade real/texto puro).
- **`keyboard_engine/presentation/preset_card.py`**: o XPS-10 é diferente — pesquisa confirmou que só tem **1 knob físico (VOLUME)**, toda edição de tom é por menu + VALUE [-]/[+]. A ficha reflete isso: seção "Seleção no XPS-10" (banco/programa/preset, **nunca** hora de relógio) + seção "Audio Evolution Mobile" (reverb mix com hora, já que é um knob virtual na tela do app; Hz/segundos ficam em unidade real).
- **Escrita**: `cli.py._write_ficha()` grava a ficha (`.md`) sempre ao lado do JSON (`guitar_ficha.md`, `bass_ficha.md`, `keyboard/recommendation_ficha.md`), tanto no comando `match` quanto no `package`.
- **Frontend**: `utils/format.ts` espelha exatamente a mesma fórmula (`clockPosition`/`isPercentParam`) — `ResultPanel.tsx` mostra hora+% nos blocos da pedaleira e no reverb mix do teclado.

## Estado do projeto

- **Orquestração "pacote completo" implementada em 2026-08-06** (item (1) do "trabalho remanescente" abaixo, fora do roadmap original de sprints). `cli.py` ganha um segundo comando, `package` (`tone-matcher package --youtube <url>`), que processa guitarra+baixo+teclado numa única sessão e gera o relatório de mixagem — **muda a sintaxe do CLI**: como agora há 2 comandos (`match`/`package`), o Typer deixa de aceitar `tone-matcher --instrument guitar` direto; passa a exigir `tone-matcher match --instrument guitar` explicitamente. Decisões confirmadas com o usuário antes de codar: (a) falha de um instrumento (ex.: teclado sem `.sf2`) **nunca aborta a sessão inteira** — `run_full_package()` captura a exceção por instrumento em `InstrumentOutcome.error` (nunca escondida) e segue com os demais; o relatório de mixagem inclui só os canais que deram certo; sessão com 0 sucessos retorna `mixing_report=None`; (b) escopo só CLI por enquanto — sem `POST /match-all` na `webapp_api` ainda (fica fácil de adicionar depois, reaproveitando `run_full_package()`). Loudness por canal é medida com `dsp.dynamics_analysis.rms_db()` (nova função pura, RMS em dB) sobre o áudio carregado via `dsp.feature_extraction.load_mono_audio()` (antes `_load_mono`, exposta publicamente pra reuso — mesma regra de "nunca duplicar extração de features"). Rótulo do canal no relatório usa o nome do amp/preamp/preset já presente no patch (`_pedal_model_label()` procura `params["model"]` nos blocos) — nunca reprocessa nada. Testado com dados reais (`EG 1.wav`): guitarra processada com sucesso (Plexi 100W, fader 0dB por ser o único canal), baixo/teclado falharam explicitamente por falta de fonte de áudio (comportamento esperado, não bug) — relatório gerado mesmo assim, só com o canal da guitarra. 174 testes no total (166 + 4 de `rms_db` + 4 de `run_full_package`/comando `package`), `ruff`/`mypy` limpos.
- **Ficha visual de preset implementada em 2026-08-10** (ver seção própria acima) — knob/hora/% pra guitarra e baixo, seleção por menu + efeitos com hora pro teclado. Backend: 191 testes, `ruff`/`mypy` limpos. Frontend: 37 testes, `tsc -b`/`oxlint` limpos. Testado com dados reais (`EG 1.wav`).
- **Painel visual com knobs de verdade (componente React) implementado em 2026-08-10** — usuário aprovou um mockup de painel de hardware (via Artifact) inspirado numa imagem de referência (Tank-B), pediu pra virar componente React de verdade nos 3 instrumentos. `frontend/src/components/Knob.tsx`: knob com ponteiro rotacionado via CSS `transform: rotate()`, mesma fórmula de ângulo (`-150° + percent/100 * 300°`) do `clock_position()` Python. `ResultPanel.tsx` reescrito: guitarra/baixo mostram um knob por parâmetro (bloco desligado → 1 knob "OFF"; param não-percentual → knob "N/D" com valor bruto na legenda) + tabs com todos os block_id; teclado mostra o knob virtual do reverb (Audio Evolution) — nunca knobs de tom do XPS-10 (não existem). **Bug real encontrado e corrigido durante o teste com `EG 1.wav`**: `bass=5%` (índice exatamente 0.5) dava "7h" no `.md` gerado pelo Python (`round()` usa banker's rounding, arredonda 0.5 pro par mais próximo) mas "8h" no navegador (`Math.round()` do JS sempre arredonda .5 pra cima) — `clock_position()` (Python) corrigido pra `int(x + 0.5)` (round-half-up), agora byte-a-byte igual ao JS; teste de regressão em ambos os lados (`test_clock_position_rounds_ties_up_matching_the_frontend_js_math_round` / equivalente em `format.test.ts`). Backend: 192 testes. Frontend: 42 testes (Knob.tsx: 3 novos; ResultPanel reescrito: 4 testes).
- **Sprint atual**: Sprint 13 concluído — fluxo de análise do frontend (`src/screens/Analyze.tsx` + `src/components/ResultPanel.tsx`, ver seção própria acima): formulário → `POST /match` → tela de resultado completa, com os dois avisos (roteamento + confiança) sempre visíveis. **Roadmap do frontend (Sprints 10-13) completo.** Backend: 166 testes, 98% cobertura combinada, `ruff`/`mypy` limpos (sem alteração nesta sprint). Frontend: 24 testes (Vitest + Testing Library), `tsc -b`/`oxlint` limpos. Validado manualmente com `uvicorn` + `npm run dev` lado a lado: fluxo completo pela UI contra o arquivo real `EG 1.wav`, resultado idêntico ao teste via CLI/curl (Plexi 100W, 86%).
- **Sprint 12 concluído** — scaffold do frontend (`frontend/`, ver seção própria acima), Vite+React+TS+Tailwind, tema dark por vertical, tela de biblioteca de patches consumindo `GET /patches/{instrument}`.
- **Sprint 11 concluído** — `POST /match` (`src/webapp_api/match_service.py`, ver seção própria acima), TDD, wiring real pro pipeline via `tone_matcher.cli` (chamar, nunca duplicar).
- **Sprint 10 concluído** — camada de API read-only do frontend (`src/webapp_api/`, ver seção própria acima), TDD, isolada do pipeline.
- **Sprint 9 concluído** — `README.md` reescrito (instalação, uso por instrumento, limitações conhecidas, pendências, troubleshooting, estrutura). **Roadmap original (Sprints 0-9) completo.** 132 testes, ~98% cobertura combinada, `ruff`/`mypy` limpos.
- **Recorte de tempo (`--start`/`--end`) implementado em 2026-07-23** — sugestão do usuário. `youtube_downloader.download_audio()` aceita `start`/`end` opcionais (segundos ou `'MM:SS'`/`'HH:MM:SS'`, via `_parse_timestamp()`), usando `yt_dlp.utils.download_range_func` (API real do yt-dlp, mesma usada pelo `--download-sections` da CLI oficial) + `force_keyframes_at_cuts=True` pra corte preciso. Exige os dois juntos (`ValueError` se só um for dado) e `end > start`. Amarrado em `cli.py`/`resolve_stem_path()` como `--start`/`--end`, só efetivo com `--youtube` (via MANUAL/`--input` já são um arquivo/stem só, recorte não se aplica). 147 testes no total, 98% cobertura, ruff/mypy limpos.
- **Trabalho remanescente, fora do roadmap original**: ~~(1) orquestração "pacote completo" num único comando~~ **implementado em 2026-08-06, ver bullet acima**; (2) cliente WebSocket de controle ao vivo da Ui24R — documentado como experimental/opt-in desde a sessão de 2026-07-22, sem sprint numerado; (3) confirmação pelo usuário dos itens `TODO`/`estimado` listados no README (`config.json.input_list`, faixa de fader da Ui24R, ranges do Audio Evolution, caminho da biblioteca externa de IRs).
- **Teste real de ponta a ponta em 2026-07-23** (deps pesadas instaladas: `demucs`+`torch` CPU-only, `torch.cuda.is_available()` = `False` neste ambiente) contra um arquivo de guitarra isolado real (`EG 1.wav`, multitrack de estúdio) revelou e corrigiu um bug de produção: `stem_watcher.find_manual_stem()`/`start_watching()` procuravam em `inputs/<instrumento>/` em vez de `inputs/stems_manuais/<instrumento>/` (a estrutura real documentada em todo o resto do projeto). Os testes unitários nunca pegaram isso porque todos usavam a mesma estrutura simplificada de diretório de teste — lição: pelo menos um teste de integração deveria exercitar a estrutura de pastas real, não só um `tmp_path` genérico. Corrigido com `MANUAL_STEM_ROOT = "stems_manuais"` + teste de regressão explícito (`test_find_manual_stem_does_not_match_folder_directly_under_base_dir`). Resultado real do teste (Plexi 100W, confiança ~86%, via LOCAL e via MANUAL quase idênticas porque o arquivo de entrada já era guitarra isolada) confirma o pipeline ponta a ponta funcional contra hardware/deps reais, não só mocks.
- **Decisão de escopo do Sprint 8**: o CLI processa **um instrumento por invocação** (`--instrument guitar|bass|keyboard`) via o comando `match` — o "pacote completo em 1 comando" originalmente cogitado no roadmap ficou fora de escopo por custo/tempo naquele momento; implementado depois como o comando `package`, ver bullet "Orquestração 'pacote completo'" acima.
- **Limitação técnica conhecida documentada em `cli.py`**: o HTDemucs padrão (4 stems: vocals/drums/bass/other) não separa guitarra de teclado — os dois caem juntos no stem `other` na via LOCAL. `resolve_stem_path()` emite um aviso explícito nesse caso e recomenda a via MANUAL (Moises) para guitarra/teclado; o baixo usa o stem `bass` dedicado, sem essa limitação.
- `run_guitar_pipeline()`/`run_bass_pipeline()` são testados **contra os YAMLs reais** de `docs/hardware_specs/` e `docs/amp_reference_curves/` (não mockados) — validação de integração real, não só unitária.
- Detalhe de implementação do Sprint 7: `gain_staging.suggest_fader_db()` usa o **canal mais alto entre os instrumentos processados na sessão** como referência de 0dB (decisão de 2026-07-23 — não há faixa completa com vocal/bateria no pipeline; sessão com 1 único instrumento produz fader 0dB, documentado como limitação, não erro). `aux_send_estimator.suggest_aux_sends()` sempre retorna `delay: 0` — sem detector de eco implementado, melhor omitir que inventar. `report_generator.write_report()` sempre grava `.md`; existe teste de regressão explícito garantindo que o texto do relatório nunca menciona `.show`/`.snapshot`.
- Detalhe de implementação do Sprint 6: `sf2_indexer.py` usa `sf2utils` só pra metadados (banco/programa/nome, pula o sentinela `EOP`) e persiste em SQLite incremental por hash de arquivo (`build_index`/`query_index`). `audio_tagger.derive_tags()` gera 3 tags em inglês (brilho/ataque/sustain) a partir de `AudioFeatures` — inglês de propósito, porque é a convenção de nomes de preset em bibliotecas `.sf2`. `semantic_matcher.rank_presets()` usa `rapidfuzz.fuzz.token_set_ratio` pra rankear — nunca compara áudio contra áudio. `audio_evolution_mapper.build_effects_guide()` não estima delay (sem detector de eco implementado) — melhor omitir do que inventar.
- `pyproject.toml` `addopts` agora mede cobertura de `src/tone_matcher` **e** `src/keyboard_engine` juntos (antes só media `tone_matcher`).
- Detalhe de implementação do Sprint 5: os mappers só preenchem blocos com sinal de DSP real por trás (CMP/AMP/EQ/RVB na MG-30; COMPRESSOR/PREAMP_EQ/SPACE na Tank-B) — blocos sem medição correspondente (GATE fino, WAH, MOD, DLY, S/R, BOOST/ATT) ficam `enabled=False` com valores neutros, nunca inventados. `mvave_tankb_mapper.map_to_tankb()` nunca escreve no slot 9 (`custom_user`) mesmo que algo upstream sugira isso por engano — força fallback pro slot 1.
- Detalhe de implementação do Sprint 4: `docs/amp_reference_curves/{jazz_clean,plexi_100w,dual_rect}.yaml` — 3 curvas mínimas viáveis (marcadas explicitamente como estimadas por conhecimento de domínio, não medidas; TODO refinar com captura real). `amp_matcher.match_amp()` faz distância cosseno (`matching/similarity.py`) contra essas curvas. `style_classifier.classify_style()` é uma árvore de decisão determinística (crest factor + forma espectral) que mapeia para 1 dos 8 estilos auto-selecionáveis da Tank-B — nunca escolhe o slot 9 (`custom_user`) e nunca tenta reproduzir uma curva fina, só EQ grosseiro quantizado em degraus de 10%.
- Detalhe de implementação do Sprint 3: `feature_extraction.extract_features()` consolida tudo num `AudioFeatures` imutável — usa `librosa.feature.spectral_centroid` (biblioteca já validada/battle-tested, sem reinventar) para o brilho, e `numpy` puro para crest factor/energia por banda/RT60 aproximado (Schroeder, 1965 — método clássico de DSP, não um algoritmo novo). Todos os módulos de `dsp/` são funções puras sobre `(y: np.ndarray, sr: int)`, testadas com fixtures sintéticas (tons puros, decaimentos exponenciais com constante de tempo conhecida) — nunca dependem de arquivo de áudio real, exceto `feature_extraction.py`, que valida shape/valores finitos na fronteira de entrada (arquivo vazio ou com NaN levanta `ValueError`).
- Detalhe de implementação do Sprint 1: `route_input()` prioriza a via MANUAL (`find_manual_stem`) sempre que houver um stem em `inputs/stems_manuais/<instrumento>/`, sem sequer chamar `check_gpu_availability()`; só roda a checagem de GPU quando a via é LOCAL (link do YouTube ou upload). `youtube_downloader.validate_youtube_url()` valida contra uma allowlist de hosts do YouTube antes de qualquer chamada ao `yt-dlp`.
- Detalhe de implementação do Sprint 2: `separate_stems()` decide o modo (`SeparationMode.STANDARD`/`ECONOMIC`) a partir do `HardwareStatus` (do `hardware_check.py` ou injetado pelo chamador) — em modo econômico, `build_demucs_args()` força `-d cpu` e `--overlap 0.1` (overlap padrão do Demucs é 0.25; reduzir corta tempo de processamento com leve perda de qualidade nas bordas dos chunks). `separate_stems()` valida explicitamente que os 4 stems (`vocals`/`drums`/`bass`/`other`) foram gerados, levantando `RuntimeError` em vez de retornar um resultado incompleto silenciosamente.
- Ainda não instalamos as deps pesadas (`demucs`/`torch`/`librosa`) neste ambiente de desenvolvimento — os testes usam `sys.modules` para mockar `demucs.separate`/`torch`, então rodam sem GPU e sem download de modelo. Antes de rodar `separate_stems()` contra áudio real, instalar com `pip install -e ".[dev]"` (ou pelo menos `pip install demucs torch`).
- Roadmap completo revisado em 2026-07-22 (auditoria de viabilidade do usuário): Sprints 0–9 + item futuro sem sprint numerado (WebSocket Ui24R). Ver histórico de planejamento do projeto para o roadmap sprint a sprint.
- Bases de dados de hardware (NUX MG-30 v4.0.3, Tank-B, keyboard_engine, Audio Evolution, Ui24R) já registradas no escopo.
- Mockup de UI/UX do workspace (estilo AmpliTube + NUX Quicktone) cobre guitarra/baixo — falta desenhar a experiência de recomendação semântica de SoundFont e do relatório de mixagem.
- Pendências explícitas aguardando o usuário: caminho local da biblioteca externa de IRs (Google Drive), confirmação dos ranges do Audio Evolution Mobile, confirmação do `input_list` real da Ui24R em `config.json`.
