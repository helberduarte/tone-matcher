# HANDOFF — Tone Matcher

> Documento de passagem de contexto para outra IA **sem acesso ao código**.
> Fonte: apenas o repositório (`tone-matcher`, branch `main`) e o histórico da sessão que o produziu.
> Onde não há evidência, está escrito **"não sei"**. Nada aqui foi inventado.

| Item | Valor |
|---|---|
| Gerado em | 2026-10-20 (data do sistema na sessão) |
| Commit base (último commit de código) | `b0b517f` (2026-10-20): validador de patches. Antes dele, o último commit de código era `f5becbb` (2026-08-19). |
| Estado do Git | Os 6 commits do validador (`f4237a5` a `b0b517f`) e o commit de documentação que os registra estavam **apenas locais** (`main` à frente do `origin/main`) até o push ser autorizado: confira com `git status -sb`. `HANDOFF.md` e `STATUS.md` estão commitados desde `74b02eb` e `fd698ee`. |
| Repositório local | `F:\Organização_MKT_Claude\HELBER_CLAUDE\Projetos\tone-matcher` |
| Remoto | GitHub `helberduarte/tone-matcher` |
| Linguagem | Python ≥ 3.11 (ambiente da sessão: 3.13.9) + frontend React/TypeScript |

**Aviso sobre o pedido original:** o pedido falava em "sprints 1 a 10" e em "resumir o Sprint 10". O repositório já está no **Sprint 13** (roadmap original 0–9, frontend 10–13, mais trabalho extra fora do roadmap). Este documento cobre **0 a 13** e resume o Sprint 10 na seção 2.

---

## 1. Objetivo e equipamentos suportados

**Objetivo (3 linhas):**
1. Workstation de timbres: recebe um áudio (link do YouTube, arquivo local ou stem já isolado no app Moises), isola o instrumento e extrai características de áudio (DSP).
2. Devolve, por instrumento, a parametrização para o equipamento real: patch da NUX MG-30 (guitarra), patch da M-VAVE Tank-B (baixo), recomendação de `.sf2` + guia de efeitos do Audio Evolution Mobile (teclado), e um relatório Markdown de mixagem para a Soundcraft Ui24R.
3. Filosofia de **"design defensivo"**: nunca inventar o que não dá para medir; cada vertical é limitada pela capacidade real do destino; confiança baixa sempre vira aviso explícito.

| Equipamento / software | Papel | Modelo / versão | Observação |
|---|---|---|---|
| NUX MG-30 | Guitarra (pedaleira) | **firmware 4.0.3** (`firmware: "4.0.3"` no YAML) | 35 amps. Lista conferida contra o manual oficial "Models List — Firmware 4.03" (archive.org). |
| M-VAVE Tank-B | Baixo (pedaleira) | firmware: **não sei** (o YAML não registra) | Sem tela própria. App de controle: M-EFCS. 9 preamps fixos. |
| Roland XPS-10 | Teclado, **só como controlador MIDI** | firmware: **não sei** | Nunca recebe parametrização. Sons internos e efeitos internos não são usados. |
| Audio Evolution Mobile | App Android que carrega o `.sf2` e hospeda os efeitos | **conflito:** YAML diz `5.5.7.x`; screenshots reais mostram **5.0.5.0**. Versão real: **não sei** | Não tem API/preset editável por script. |
| ToneBoosters V4 | Plugins TB Reverb / TB EQ / TB Compressor v4 dentro do app | "v4" | Confirmados por screenshots reais. |
| Soundcraft Ui24R | Mesa de mixagem (saída central) | firmware: **não sei** | Faixa de fader é **estimada**; `input_list` é **TODO**. |
| Moises (app) | Gera stems isolados manualmente | n/a | Assinatura pessoal do usuário. |
| Demucs (HTDemucs v4) | Separação local de stems | via pacote `demucs>=4.0.1` | 4 stems: vocals/drums/bass/other. |

---

## 2. Estado atual

### Funciona (verificado nesta sessão, 2026-10-20)
- **Backend:** `pytest` → **377 passed, 1 warning**, cobertura combinada **99%** (verificado em 2026-10-20 depois do validador; eram 220 antes). `ruff check` → "All checks passed!". `mypy` (strict) → "Success: no issues found in 60 source files".
- **Frontend:** `vitest run` → **42 passed (7 arquivos)**. `tsc -b` → saída 0. `oxlint` → saída 0 (sem mensagens).
- CLI `match` (um instrumento) e `package` (3 instrumentos + relatório de mixagem), API HTTP (`GET /health`, `GET /patches/{instrument}`, `GET /mixing-reports/{session_id}`, `POST /match`), frontend com telas Biblioteca e Analisar.
- Ficha visual de preset (`*_ficha.md`) com posição de hora + %.
- Validador de patches: comando `tone-matcher validate <json>` e flag `--strict` em `match` e `package` (seção 5).

### Funciona segundo o histórico (não re-executado agora)
- Teste de ponta a ponta com áudio real `EG 1.wav` (guitarra isolada de multitrack de estúdio): resultado **Plexi 100W, ~86% de confiança**, na via LOCAL e na MANUAL. Esse arquivo **não foi encontrado no disco** durante esta sessão (busca em `HELBER_CLAUDE`), então o teste não é reproduzível agora.
- Fluxo pela UI (`uvicorn` + `npm run dev`) validado manualmente nos Sprints 12 e 13 com o mesmo arquivo.

### Parcial
- **Teclado:** nunca rodou ponta a ponta com `.sf2` reais (a pasta `inputs/soundfonts_library/` está vazia; o caminho do Google Drive é pendência). Só foi exercitado com presets fictícios em testes.
- **Baixo (Tank-B):** sem smoke test com áudio real de baixo.
- **Guitarra:** o casamento de amp só tem **3 curvas de referência** (`jazz_clean`, `plexi_100w`, `dual_rect`), todas **estimadas**, para 35 amps no catálogo.
- **Não estimados de propósito** (sem detector de áudio): WAH, EQ corretivo, MOD e DLY da MG-30; Delay e Chorus/Flanger do Audio Evolution; pré-delay/width/density do reverb; threshold e release absolutos do compressor.
- **Tank-B:** os slots 3 (DavEend) e 6 (Marshall 50 Bass) **nunca são escolhidos** pela árvore de decisão. O bloco IR_CAB sempre sai com slot 1 (não há seleção de IR, embora a spec do YAML exija a escolha — ver seção 10, item 5a).
- **MG-30:** o patch gerado só contém GATE, CMP, EFX, AMP, EQ (desligado), MOD (desligado), DLY (desligado), RVB. Não gera WAH, IR nem S/R.
- `src/mixing_engine/websocket_client.py` é um **arquivo vazio (0 bytes)**; o controle ao vivo da Ui24R está documentado, não implementado.

### Quebrado
- **Nada falhando** em testes, lint ou tipos. Há **documentação desatualizada** (lista na seção 10) e um warning inofensivo do pytest (Starlette avisa que `httpx` no `TestClient` está obsoleto, sugerindo `httpx2`).

### Resumo do Sprint 10 (API read-only)
- Criou `src/webapp_api/` (FastAPI): `create_app(outputs_dir, base_dir=None)` é a fábrica testável; `main.py` expõe `app` para `uvicorn webapp_api.main:app`.
- Na época tinha 3 endpoints de leitura: `GET /health`, `GET /patches/{instrument}` (lê `outputs/patches/guitar.json`, `bass.json` ou `keyboard/recommendation.json`), `GET /mixing-reports/{session_id}` (lê `outputs/mixing_reports/{session_id}.md`). `POST /match` veio no Sprint 11.
- **Isolamento total:** `webapp_api` não importa `tone_matcher`/`keyboard_engine`/`mixing_engine`; garantido por teste estático com `ast`.
- `session_id` é entrada não confiável: só `[A-Za-z0-9_-]+`, senão `400` (barra path traversal).
- FastAPI/uvicorn ficam no extra opcional `webapp` do `pyproject.toml`; `httpx` entra no extra `dev`.
- Commits: `8f2d517` (feature, TDD) e `725eb3b` (documentação).

---

## 3. Mapa de arquivos

### Raiz
- `CLAUDE.md` — contexto, decisões e histórico detalhado do projeto (fonte mais completa; partes desatualizadas, ver seção 10).
- `README.md` — instalação, uso, API, limitações, troubleshooting (também com números desatualizados).
- `pyproject.toml` — dependências; extras `dev`, `webapp`, `audio-based-sf2-matching`; config de pytest/ruff/mypy; comando `tone-matcher`.
- `config.json` — `input_list` da Ui24R (**TODO**, só exemplo), `fader_range_db` (estimado), nomes das pedaleiras.
- `.env.example`, `.gitignore` — áudio, saídas, modelos e `.sf2` nunca são versionados.

### `docs/hardware_specs/` (fonte de verdade dos equipamentos; o Python carrega estes YAMLs)
- `nux_mg30_blocks.yaml` — MG-30: cadeia de 11 blocos, **35 amps** (10 clean/crunch, 18 high-gain/vintage, 5 baixo, 2 acústicos), IR, parâmetros. Contém também 8 listas `*_models` legadas (EFX, CMP, MOD, EQ, DLY, RVB, WAH, GATE) que nenhum código lê e que divergem do catálogo de efeitos (ver seção 10, item 16).
- `nux_mg30_effects_catalog.yaml` — catálogo de efeitos reais da MG-30 (GATE 1, CMP 3, EFX 14, EQ 4, MOD 14, DLY 8, RVB 6 = 50 entradas; o cabeçalho do próprio arquivo fala em 56 — ver seção 10, item 14), com os knobs de cada efeito.
- `mvave_tankb_blocks.yaml` — Tank-B: cadeia fixa de 7 blocos, **9 preamps** com nomes reais, **8 slots de IR** (5 fábrica + 3 usuário, arquivos `.wav`), modulação, compressor.
- `audio_evolution_effects.yaml` — TB Reverb / TB EQ / TB Compressor v4 e efeitos nativos; marca o que é medido e o que é só catálogo.
- `keyboard_engine_spec.yaml` — schema do índice SQLite de `.sf2` e regras do matching semântico.
- `soundcraft_ui24r_spec.yaml` — fader, compressão, aux e a regra de segurança da mesa.
- `ir_sources.yaml` — biblioteca externa de IRs (Google Drive sincronizado); `local_path: null` (**pendente**).

### `docs/amp_reference_curves/`
- `jazz_clean.yaml`, `plexi_100w.yaml`, `dual_rect.yaml` — curva de energia por banda (`bass/mid/presence/brilliance`) de cada amp; **estimadas** por conhecimento de domínio, não medidas.

### `src/tone_matcher/` (guitarra, baixo e infraestrutura comum)
- `cli.py` — CLI Typer (`match`, `package`, `validate`; flag `--strict` em `match` e `package`) e funções de orquestração (`resolve_stem_path`, `run_guitar_pipeline`, `run_bass_pipeline`, `run_keyboard_pipeline`, `run_full_package`).
- `models/schemas.py` — modelos pydantic imutáveis (`AudioFeatures`, `AmpMatch`, `StyleMatch`, `PedalBlock`, `PedalPatch`, `RouteDecision` etc.).
- `pipeline/input_router.py` — único ponto que decide entre via MANUAL e via LOCAL.
- `pipeline/stem_watcher.py` — procura stems manuais em `inputs/stems_manuais/<instrumento>/`.
- `pipeline/hardware_check.py` — verifica CUDA antes de qualquer Demucs.
- `pipeline/youtube_downloader.py` — único ponto que fala com `yt-dlp`; valida a URL e recorta `--start/--end`.
- `pipeline/demucs_separator.py` — único ponto que fala com Demucs; modo padrão ou econômico.
- `dsp/feature_extraction.py` — lê o áudio (valida vazio/NaN) e consolida tudo em `AudioFeatures`.
- `dsp/dynamics_analysis.py` — crest factor, tempo de ataque, decaimento (sustain), RMS em dB.
- `dsp/eq_analysis.py` — energia por banda: bass 60–250 Hz, mid 250–2000, presence 2000–6000, brilliance 6000–8000.
- `dsp/spatial_analysis.py` — cauda de reverb aproximada (RT60 por integração de Schroeder).
- `matching/amp_matcher.py` — guitarra: distância cosseno contra as curvas de referência; define confiança.
- `matching/similarity.py` — função `cosine_distance`.
- `matching/reference_curves.py` — carrega as curvas de `docs/amp_reference_curves/`.
- `matching/style_classifier.py` — baixo: árvore de decisão (crest factor + forma espectral) → 1 de 8 estilos → 1 de 9 slots.
- `matching/nux_effect_classifier.py` — escolhe CMP (3 opções), RVB (6) e EFX/drive (escada de 13 pedais) da MG-30.
- `mapping/base_mapper.py` — `load_hardware_spec` (YAML) e `clamp_percent`.
- `mapping/nux_mg30_mapper.py` — `map_to_mg30`: features + amp + catálogo → `PedalPatch` da MG-30.
- `mapping/mvave_tankb_mapper.py` — `map_to_tankb`: features + estilo → `PedalPatch` da Tank-B.
- `presentation/knob_card.py` — `clock_position` (7h→5h) e `generate_preset_card` (ficha em Markdown).
- `validation/patch_validator.py` — `validate_patch(patch, spec, catálogo)`: escolhe as regras pelo tipo de spec e devolve a lista de problemas.
- `validation/structure_rules.py` — regras comuns: `confidence_score`, `device`, ids de bloco desconhecidos ou repetidos.
- `validation/mg30_rules.py` — regras da MG-30: modelo do amp, modelos e knobs dos efeitos, faixas.
- `validation/tankb_rules.py` — regras da Tank-B: cadeia fixa, preamp 1..9, IR 1..8, compressor, modulação, SPACE.
- `validation/param_checks.py` — checagem numérica e de faixa; normalização de nomes.
- `validation/parsing.py` — `parse_patch_json`: JSON → `PedalPatch`, com erros de formato devolvidos como problemas.
- `validation/device_specs.py` — mapa equipamento → YAMLs e `load_device_specs`.
- `validation/models.py` — `Severity` (erro/aviso) e `PatchIssue` (caminho, regra, gravidade, mensagem).

### `src/keyboard_engine/` (teclado)
- `indexing/sf2_indexer.py` — indexa só metadados de `.sf2` (banco/programa/nome) em SQLite, incremental por sha1.
- `matching/audio_tagger.py` — gera 3 tags em inglês (brilho/ataque/sustain) a partir de `AudioFeatures`.
- `matching/semantic_matcher.py` — ranqueia presets por similaridade de texto (`rapidfuzz`), top 3.
- `mapping/audio_evolution_mapper.py` — `build_effects_guide`: estilo de reverb, mix, decay, Low/High Cut, compressor.
- `models/schemas.py` — `SoundfontPreset`, `KeyboardPatchMatch`, `EffectsGuide`.
- `presentation/preset_card.py` — ficha do teclado (seleção por menu do XPS-10 + efeitos do app).

### `src/mixing_engine/` (Ui24R)
- `gain_staging.py` — fader sugerido: o canal mais alto é a referência de 0 dB.
- `channel_compression.py` — threshold/ratio sugeridos por canal.
- `aux_send_estimator.py` — envio de reverb sugerido; **delay sempre 0** (sem detector de eco).
- `models.py` — `ChannelMixSuggestion`, `MixingReport`.
- `report_generator.py` — única saída: relatório `.md`.
- `websocket_client.py` — **vazio**.

### `src/webapp_api/`
- `app.py` — `create_app`, rotas, CORS restrito a localhost (portas 5173/4173).
- `main.py` — instancia o app contra `outputs/` e `inputs/` reais.
- `match_service.py` — wiring de `POST /match`; chama só `tone_matcher.cli` e `Instrument`.
- `outputs_reader.py` — leitura pura de `outputs/`; `is_valid_session_id`.

### `frontend/` (Vite + React + TypeScript + Tailwind v4)
- `src/App.tsx` — abas Biblioteca/Analisar, sem router.
- `src/api/client.ts` — `fetch` para a API; `ApiError`.
- `src/types.ts` — espelho tipado do JSON da API.
- `src/screens/Library.tsx`, `src/screens/Analyze.tsx` — as duas telas.
- `src/components/ResultPanel.tsx`, `InstrumentCard.tsx`, `Knob.tsx`, `primitives.tsx` — painel de knobs, cartão, knob rotativo, `Row`/`WarningBanner`.
- `src/utils/format.ts` — `clockPosition`, `isPercentParam`, `formatConfidence` (mesma fórmula do Python).
- `src/index.css` — tokens de tema por instrumento (guitarra âmbar, baixo ciano, teclado violeta).

### `tests/`
- `tests/unit/` espelha `src/` (dsp, matching, mapping, pipeline, keyboard_engine, mixing_engine, presentation, webapp_api, validation, `test_cli.py`). `tests/unit/validation/` tem 157 testes do validador.
- `tests/integration/` — **só contém `__init__.py`** (nenhum teste de integração).
- `inputs/` e `outputs/` — só `.gitkeep` versionados.

### Fora do repositório (a outra IA não tem acesso, mas existem)
- Manuais transcritos pelo usuário em `F:\Organização_MKT_Claude\HELBER_CLAUDE\SCRIPTS e MD\`: `manual_amplificadores_nux_mg30.md` e `manual_efeitos_amplificadores_tank-b.md` (confirmados). Os 4 `.md` do Audio Evolution (`guia_roland_xps10_audio_evolution.md`, `manual_audio_evolution.md`, `manual_engenharia_efeitos_audio_evolution.md`, `toneboosters_v4_audio_evolution.md`): pasta **não registrada**.
- 13 screenshots + PDFs da ToneBoosters em `F:\Organização_MKT_Claude\HELBER_CLAUDE\VARIADOS\IMG tonebooster\{AEVO,COMP,EQ,REV}`.
- 3 PDFs do XPS-10 em `...\IMG tonebooster\XPS10\`: `XPS-10_EffectList_e01.pdf`, `XPS-10_MIDI_Imple_e01.pdf` (ambos lidos), `XPS-10_PT.pdf` (**não lido**: o ambiente não tem `poppler`/`pdftoppm`).
- PDF de referência do usuário `Tank_B_Presets_Customizados.pdf`: local **não sei**.

---

## 4. Schema de dados

### 4.1 `AudioFeatures` (entrada comum de todos os matchers; imutável)
`sample_rate:int`, `duration_s:float`, `spectral_centroid_hz:float`, `crest_factor_db:float`, `band_energy_ratio:dict[str,float]` (chaves `bass`, `mid`, `presence`, `brilliance`), `attack_ms:float`, `sustain_decay_s:float`, `reverb_tail_s:float`.

### 4.2 Perfil de equipamento (YAML em `docs/hardware_specs/`)
Trecho real de `nux_mg30_blocks.yaml`:
```yaml
device: "NUX MG-30"
firmware: "4.0.3"
display: true
param_scale: [0, 100]
signal_chain: [WAH, CMP, GATE, EFX, AMP, IR, EQ, S/R, MOD, DLY, RVB]
amp_models:
  guitar_clean_crunch:
    - id: jazz_clean
      name: "Jazz Clean"
      based_on: "Roland JC-120"
```
Trecho real de `mvave_tankb_blocks.yaml`:
```yaml
device: "M-VAVE Tank-B"
display: false
control_app: "M-EFCS"
param_scale_pct: [0, 100]
preamp_slots:
  - slot: 1
    id: clean_solid_state
    name: "Agula"
    based_on: "Aguilar DB751"
    character: "Timbre de estúdio Hi-Fi — graves encorpados e limpos, médios presentes e definidos"
```
Curva de referência real (`docs/amp_reference_curves/plexi_100w.yaml`):
```yaml
# STATUS: estimado a partir de conhecimento de domínio, NÃO medido.
amp_id: plexi_100w
band_energy_ratio: { bass: 0.20, mid: 0.45, presence: 0.25, brilliance: 0.10 }
```
Convenção: todo YAML de hardware leva `status`/`range`; valores não confirmados são marcados `estimado` ou `TODO`.

### 4.3 Preset de pedaleira — `PedalPatch` (`outputs/patches/guitar.json` e `bass.json`)
Campos: `device:str`, `blocks:[{block_id:str, enabled:bool, params:{nome: float|int|str}}]`, `confidence_score:float`, `warning:str|null`.

> **Como estes exemplos foram obtidos:** saída **real do código** (`run_guitar_pipeline` / `run_bass_pipeline` / `build_effects_guide`) com `AudioFeatures` **ilustrativos** montados na sessão, **não** a partir de áudio real. Não há patch real salvo em disco (`outputs/` só tem `.gitkeep`). No exemplo de guitarra as bandas foram escolhidas iguais à curva do Plexi, por isso a confiança sai `1.0` — é artefato do exemplo, não um resultado esperado.

Guitarra (features: crest 9.0 dB, bandas 0.20/0.45/0.25/0.10, cauda de reverb 0.6 s):
```json
{
  "device": "NUX MG-30",
  "blocks": [
    {"block_id": "GATE", "enabled": true, "params": {"threshold_db": -40, "decay": 50}},
    {"block_id": "CMP",  "enabled": true, "params": {"model": "K Comp", "sustain": 55, "level": 50, "attack": 50}},
    {"block_id": "EFX",  "enabled": true, "params": {"model": "Blues Drv", "gain": 55, "tone": 25, "level": 50}},
    {"block_id": "AMP",  "enabled": true, "params": {"model": "Plexi 100W", "gain": 55, "bass": 20, "mid": 45, "treble": 25}},
    {"block_id": "EQ",   "enabled": false, "params": {}},
    {"block_id": "MOD",  "enabled": false, "params": {}},
    {"block_id": "DLY",  "enabled": false, "params": {}},
    {"block_id": "RVB",  "enabled": true, "params": {"model": "Damp", "decay": 40, "mix": 40, "damp_amount": 50}}
  ],
  "confidence_score": 1.0,
  "warning": null
}
```
(JSON reformatado em linhas compactas; o código grava com `indent=2`.)

Baixo (features: crest 12.5 dB, bandas 0.55/0.30/0.10/0.05, cauda 0.3 s) — blocos `TUNER_MUTE`, `BOOST_ATT` e `MODULATION` omitidos aqui (todos `enabled:false`):
```json
{
  "device": "M-VAVE Tank-B",
  "blocks": [
    {"block_id": "COMPRESSOR", "enabled": true, "params": {"sustain": 38, "attack": 50}},
    {"block_id": "PREAMP_EQ",  "enabled": true, "params": {"slot": 1, "model": "Agula", "gain": 38, "bass": 60, "middle": 30, "treble": 20}},
    {"block_id": "SPACE",      "enabled": true, "params": {"mode": "reverb", "decay": 20, "level": 12}},
    {"block_id": "IR_CAB",     "enabled": true, "params": {"slot": 1}}
  ],
  "confidence_score": 0.85,
  "warning": null
}
```

### 4.4 Preset de teclado (`outputs/patches/keyboard/recommendation.json`)
Formato: `{"match": KeyboardPatchMatch, "effects_guide": EffectsGuide}`. Exemplo real do código com **um único preset fictício** (`exemplo.sf2`) e features ilustrativas (centroide 1800 Hz, ataque 8 ms, sustain 1.8 s, cauda 1.4 s, crest 8.5 dB):
```json
{
  "match": {
    "sf2_path": "exemplo.sf2", "bank": 0, "program": 4,
    "preset_name": "Bright EPiano Fast",
    "confidence_score": 0.5142857142857143,
    "warning": "Confiança baixa (51%) para 'Bright EPiano Fast' — revisar manualmente antes de carregar no Audio Evolution."
  },
  "effects_guide": {
    "reverb_type": "Hall", "reverb_decay_s": 1.4, "reverb_mix_pct": 93,
    "low_cut_hz": 120, "high_cut_hz": 7000,
    "comp_threshold_db": -18.0, "comp_ratio": 3.0, "comp_attack_ms": 15, "comp_release_ms": 100,
    "comp_character": "Complex",
    "notes": "Delay não estimado nesta versão — sem detector de eco implementado em dsp/spatial_analysis.py. Ajuste manualmente se a faixa tiver eco perceptível. Threshold/Release do compressor não são medidos (sem pico/RMS absoluto ou BPM) — pontos de partida, ajustar ouvindo o resultado."
  }
}
```
`reverb_type` é um **estilo sugerido** para buscar entre os presets do TB Reverb v4 (o plugin navega por presets e **não tem** parâmetro "Type"). `comp_character` usa os três modos reais do TB Compressor v4: Smooth / Punch / Complex.

### 4.5 Outras saídas
- Ficha visual `*_ficha.md` ao lado de cada JSON (`guitar_ficha.md`, `bass_ficha.md`, `keyboard/recommendation_ficha.md`).
- Relatório de mixagem `outputs/mixing_reports/<sessao>.md` (fader dB, threshold/ratio, aux reverb %, aux delay % = 0).
- `MatchRequest` da API: `{instrument: "guitar"|"bass"|"keyboard", youtube_url?, input_path?, start?, end?}` → resposta `{"result": <patch>, "warning": <str|null>}`.

---

## 5. Validador

**Existe desde 2026-10-20** (6 commits, `f4237a5` a `b0b517f`): pacote `src/tone_matcher/validation/`. Ele **checa a estrutura do patch contra os YAMLs de `docs/hardware_specs/`, não o som**. Antes disso não havia nenhuma verificação do patch final.

**Como usar**
```bash
tone-matcher validate outputs/patches/bass.json                 # saída 0 = sem ERRO; 1 = há ERRO; 2 = não foi possível validar
tone-matcher match --instrument bass --youtube <url> --strict   # valida antes de gravar; com ERRO não grava e sai com 1
tone-matcher package --youtube <url> --strict                   # um patch com ERRO vira falha só daquele instrumento
```
- Sem `--strict`, `match` e `package` ficam **idênticos ao que eram** (um teste garante que o validador nem é chamado). AVISO nunca faz o comando falhar. `--strict` não se aplica ao teclado (a recomendação não é um `PedalPatch`): só imprime uma nota.
- Em código: `validate_patch(patch, hardware_spec, effects_catalog=None) -> list[PatchIssue]`. Cada problema tem `path` (ex.: `blocks[IR_CAB].params.slot`), `rule`, `severity` (`erro` ou `aviso`) e `message`. A MG-30 **exige** o catálogo de efeitos (`ValueError` sem ele).

**Regras** (ERRO = impossível no aparelho; AVISO = possível, mas suspeito)

| Regra | Gravidade | Condição |
|---|---|---|
| FMT-01 | ERRO | JSON inválido ou que não vira `PedalPatch` |
| FMT-02 | ERRO | `confidence_score` fora de 0..1 |
| DEV-01 | ERRO | `device` do patch diferente do `device` do YAML |
| CHAIN-01, CHAIN-02 | ERRO | bloco fora da `signal_chain`; bloco repetido |
| MODEL-01 | ERRO | amp ausente ou fora dos 35 de `amp_models` |
| MODEL-02 | ERRO | modelo de CMP, EFX, RVB, GATE etc. ausente, ou inexistente no catálogo e na lista legada |
| MODEL-03 | AVISO | modelo que só existe na lista legada (ex.: Full-OD HP, Touch Wah) |
| PARAM-01 | ERRO | parâmetro que o bloco, efeito ou modo não tem |
| PARAM-02 | ERRO | valor não numérico onde se espera número |
| RANGE-01 | ERRO | valor fora da faixa |
| TB-CHAIN-01, TB-CHAIN-02 | ERRO | Tank-B: bloco obrigatório ausente; cadeia fora da ordem fixa |
| TB-PRE-01, TB-PRE-02 | ERRO | preamp: `slot` ausente, não inteiro ou fora de 1..9; `model` não bate com o nome do slot |
| TB-MOD-01 | ERRO | MODULATION com `mode` fora dos modos do YAML (só é checado se `mode` estiver presente) |
| TB-SPACE-01, TB-SPACE-02 | ERRO | SPACE sem `mode` ou com modo inexistente; parâmetro de outro modo (mistura delay+reverb) ou desconhecido |
| TB-IR-01 | ERRO | IR_CAB: `slot` ausente, não inteiro ou fora de 1..8 |
| TB-IR-02 | AVISO | IR no slot 1 com preamp diferente do slot 1 (assinatura do fallback do mapper: o patch não registra proveniência) |

**Fonte da verdade (decisão do usuário, 2026-10-20) e divergência registrada**
- **MG-30:** o catálogo (`nux_mg30_effects_catalog.yaml`) vale primeiro para o nome e os knobs de cada efeito. As listas `*_models` do `nux_mg30_blocks.yaml` entram só como fallback de existência (AVISO `MODEL-03`), porque o catálogo não traz modelos do firmware v4 (Full-OD HP, Horsemen OD, Monoctave, os 5 WAH, Touch Wah). O amp vem de `amp_models`.
- **Chaves aceitas = knobs do efeito no catálogo, mais as chaves de `<bloco>_params`, sem AVISO.** Isso aceita as grafias que **divergem entre os YAMLs**: o GATE usa `threshold` no catálogo e `threshold_db` (faixa −96 a 0 dB) nas listas legadas; o DLY usa `time` no catálogo e `time_ms` nas legadas. O mapper emite `threshold_db`. Faixa: a de `<bloco>_params` quando a chave existe lá; senão `param_scale` (0 a 100).
- **Tank-B:** tudo vem de `mvave_tankb_blocks.yaml` (cadeia fixa de 7 blocos, `preamp_slots`, `ir_cab_slots`, `compressor.params`, `modulation.modes`, `space.modes`).

**Escolhas de escopo aprovadas:** blocos desligados não têm parâmetros validados; `TUNER_MUTE` e `BOOST_ATT` são ignorados (o YAML não define parâmetros deles); a ordem dos blocos da MG-30 **não** gera aviso (dúvida sobre GATE antes de CMP: seção 10, item 8a); os slots de IR 6 a 8 não geram aviso.

**Outras verificações automáticas do projeto**
- **Testes** (`pytest`, 377): comportamento de cada módulo, incluindo as regras do validador. Há testes de regressão específicos, por exemplo: `webapp_api` não importa o pipeline (análise estática `ast`); o relatório da Ui24R nunca menciona `.show`/`.snapshot`; busca de stem manual na pasta certa; arredondamento de `clock_position` igual ao `Math.round` do JS.
- **Tipos e estilo:** `mypy` em modo `strict`, `ruff` (linha de 100 colunas).
- **Validações em tempo de execução no código:** `validate_youtube_url` (só `youtube.com`, `www.youtube.com`, `youtu.be`, `m.youtube.com`); `--start`/`--end` exigem os dois juntos e `end > start`; `load_mono_audio` rejeita arquivo vazio e NaN/Inf; `separate_stems` confere que os 4 stems foram gerados; `is_valid_session_id`; `match_amp` e `rank_presets` levantam erro se não houver curvas/presets; modelos pydantic imutáveis; `clamp_percent` limita 0–100.

**O que NÃO checa**
- Que o patch gerado funciona **no aparelho** (nenhum teste em hardware).
- **(a) O validador checa estrutura, não som.** Ele não diz se o patch soa como o original nem se funciona no aparelho. As faixas dos knobs do catálogo da MG-30 usam `[0, 100]` (`param_scale`) por falta de faixas reais no catálogo; só as chaves que existem em `<bloco>_params` têm faixa própria (ex.: `threshold_db`, de −96 a 0).
- **(b) A grade de regressão é circular.** Ela gera patches com os mappers reais e os valida contra os mesmos YAMLs de onde os mappers leem. Prova que mapper e validador estão em sincronia, não que os YAMLs estão certos.
- **(c) Os 12 presets de texto do Tank-B de agosto não são `PedalPatch`** (informação do usuário; não sei onde estão esses arquivos e não os vi) e precisariam de um conversor antes de passar pelo validador. O `validate` recusa qualquer JSON que não seja um `PedalPatch`.
- **(d) `TYPE` e `MASTER` seguem fora do YAML da Tank-B**; por isso o validador não os exige (um patch sem eles é válido).
- Também não checa: o teclado (formato diferente); o conteúdo dos slots de IR 6 a 8 (depende do que o usuário carregou); o gate de ruído da Tank-B (não há bloco de gate no patch); parâmetros de `TUNER_MUTE` e `BOOST_ATT` (o YAML não define nenhum); IR, WAH e S/R da MG-30 além do nome do modelo; disponibilidade por firmware (`added_in`); a ordem dos blocos da MG-30.
- Que os YAMLs de hardware batem com os manuais — a reconciliação foi feita **manualmente** (sessões de 2026-08-19).
- Que o timbre resultante soa como o original (não há teste auditivo nem métrica perceptual).
- Que o `.sf2` recomendado carrega no Audio Evolution Mobile.
- Que a confiança reportada está calibrada (ver seção 7).
- Integração real: `tests/integration/` está vazio.

**Como rodar**
```bash
pip install -e ".[dev,webapp]"
pytest                          # cobertura de src/tone_matcher, keyboard_engine e mixing_engine já vem no addopts
ruff check src/ tests/
mypy src/
cd frontend && npm install && npm test && npx tsc -b && npm run lint
```

**Última saída (2026-10-20, esta sessão)**
```
pytest   -> 377 passed, 1 warning             | TOTAL 1412 stmts, 12 miss, 99%
ruff     -> All checks passed!
mypy     -> Success: no issues found in 60 source files
vitest   -> Test Files 7 passed (7) | Tests 42 passed (42)   (frontend não mudou; medido antes do validador)
tsc -b   -> exit 0        oxlint -> exit 0
```
Linhas sem cobertura: `cli.py` 219 e 486 (a segunda é o `app()` do `__main__`); `dynamics_analysis.py` 40, 55, 61; `spatial_analysis.py` 33; `base_mapper.py` 21; `mvave_tankb_mapper.py` 25; `nux_effect_classifier.py` 82; `style_classifier.py` 65; `stem_watcher.py` 58-59. O pacote `validation/` está com 100%.

**Saída real do validador** (patches gerados pelo código com features ilustrativas, não por áudio real):
```
## Tank-B gerado pelo pipeline (crest 7 dB)
[AVISO] blocks[IR_CAB].params.slot (TB-IR-02): IR no slot 1 com o preamp do slot 2 ('Ampg SVT'): possível fallback do mapper, não uma escolha de IR.
0 erro(s), 1 aviso(s).
## Tank-B com IR no slot 9
[ERRO] blocks[IR_CAB].params.slot (TB-IR-01): O slot 9 não existe: os slots de IR vão de 1 a 8.
1 erro(s), 0 aviso(s).
## Tank-B com SPACE misturando delay e reverb
[ERRO] blocks[SPACE].params.time (TB-SPACE-02): 'time' é parâmetro do modo 'delay', mas o SPACE está no modo 'reverb': um modo por vez, com 2 knobs.
## MG-30 com amp inexistente
[ERRO] blocks[AMP].params.model (MODEL-01): O modelo 'unknown_amp' não existe entre os modelos do bloco AMP.
```
(No terceiro caso o `TB-IR-02` também aparece; omitido aqui por brevidade.)

---

## 6. Fluxo ponta a ponta

1. **Entrada:** `tone-matcher match --instrument <guitar|bass|keyboard> [--youtube URL | --input ARQ] [--start --end]` ou `tone-matcher package ...` (3 instrumentos). A API `POST /match` chama as mesmas funções de `cli.py`. A sintaxe exige o subcomando (`match`/`package`).
2. **Roteamento** (`resolve_stem_path` → `route_input`): se existir arquivo em `inputs/stems_manuais/{guitarra,baixo,teclado}/`, usa a **via MANUAL** (tem prioridade, não consulta GPU). Senão exige link ou arquivo e entra na **via LOCAL**, onde `check_gpu_availability()` avisa se não houver CUDA.
3. **Via LOCAL:** `download_audio` (yt-dlp, com recorte opcional) → `separate_stems` (HTDemucs; modo econômico sem GPU). Baixo usa o stem `bass`; **guitarra e teclado usam o stem `other`** (aproximado, com aviso explícito, porque o Demucs de 4 stems não separa os dois).
4. **Features:** `extract_features(stem)` → `AudioFeatures`.
5. **Por instrumento:**
   - **Guitarra:** `match_amp` (cosseno contra as 3 curvas) → `AmpMatch` → `map_to_mg30`. Regras: `ganho = (20 − crest limitado a 0–20)/20 × 100`; EQ do amp = participação de cada banda; `reverb_mix = min(cauda,1.5)/1.5 × 100`; GATE fixo (−40 dB, decay 50); CMP/RVB/EFX escolhidos por `nux_effect_classifier`; EQ/MOD/DLY desligados.
   - **Baixo:** `classify_style` → `StyleMatch` → `map_to_tankb`. Árvore: se `presence ≥ 0.35` e `mid ≤ 0.25` → modern_slap (slot 9, conf. 0.8). Senão, por crest factor: ≥11 clean_solid_state (slot 1, 0.85); ≥8 vintage_tube (5, 0.8); ≥6 rock_classic (2, 0.8); ≥4 overdrive_bass (8, 0.75); ≥2.5 distortion_bass (4, 0.7); abaixo disso, fuzz_bass (slot 4, 0.6) se `bass ≥ 0.5` e `brilliance ≤ 0.05`, senão synth_bass (slot 7, 0.5, com aviso). EQ do preamp é grosseiro, em degraus de 10%.
   - **Teclado:** `build_index` (SQLite, só metadados do `.sf2`) → `derive_tags` (brilho/ataque/sustain em inglês) → `rank_presets` (top 3; a CLI usa o primeiro) → `build_effects_guide`. Falha com `ValueError` se não houver `.sf2` indexado.
6. **Saída:** grava `outputs/patches/...json` + `*_ficha.md`.
7. **Pacote (`package`):** repete o passo 5 para os 3 instrumentos; **falha de um não aborta os outros** (erro vai para `InstrumentOutcome.error`). Mede RMS de cada stem (`rms_db`), calcula fader (canal mais alto = 0 dB; sessão com 1 canal = 0 dB), compressão e aux, e grava `outputs/mixing_reports/<sessao>.md`.
8. **Consumo:** `GET /patches/{instrument}` serve o JSON; o frontend mostra a Biblioteca e a tela Analisar (formulário → `POST /match` → `ResultPanel` com knobs). Dois avisos distintos aparecem sempre: o do roteamento e o de confiança do patch.
9. **Aplicação manual:** o usuário digita os valores no equipamento/app. **Nada é escrito automaticamente** em MG-30, Tank-B, XPS-10, Audio Evolution ou Ui24R.

---

## 7. Fontes do tom original e marcação de confiança

**De onde vem o áudio-alvo**
- Link do YouTube (`yt-dlp`, só hosts do YouTube).
- Arquivo de áudio local (`--input` ou upload).
- Stem já isolado no Moises, colocado em `inputs/stems_manuais/<instrumento>/` (a fonte **mais precisa** para guitarra/teclado).
- O sistema **só infere do espectro e da dinâmica**. Ele **não sabe** qual equipamento o artista realmente usou: não existe metadado de "tom original" nem fonte externa de presets de artistas. Os IRs/presets comprados do usuário (Google Drive) estão previstos em `ir_sources.yaml`, mas **não conectados** (`local_path: null`).

**De onde vêm os dados de referência**
- Catálogo de amps da MG-30: manual oficial NUX (Models List fw 4.03). Efeitos da MG-30: manual transcrito pelo usuário.
- Tank-B: manual transcrito pelo usuário (9 preamps, 8 slots de IR).
- Audio Evolution / ToneBoosters: manuais `.md` **corrigidos por 13 screenshots reais** (quando divergem, o screenshot vence).
- Curvas espectrais dos amps: **estimadas**, 3 de 35.

**Como a confiança é marcada (`confidence_score` + `warning`; limiar padrão 0,6)**
- **Guitarra:** `confiança = 1 − distância cosseno` do melhor amp entre as curvas carregadas. É a **única** confiança do patch: CMP, EFX e RVB não têm confiança própria.
- **Baixo:** a confiança é uma **constante por faixa de crest factor** (0,85/0,8/0,8/0,75/0,7/0,6/0,5), **não uma medida**. Só gera aviso quando cai no catch-all `synth_bass` (0,5).
- **Teclado:** `rapidfuzz.token_set_ratio` entre as tags e o nome do preset. Isso mede semelhança de **texto**, não de som.
- Abaixo do limiar: `warning` explícito no JSON, `[aviso]` no terminal e banner no frontend. **Nunca omitido.**
- O README admite que tudo isso é heurística determinística, não calibrada contra hardware.

---

## 8. Validado no aparelho vs teórico

**Resposta geral: nenhum item foi validado em hardware.** Não há registro disso no repositório nem no histórico da sessão. Se o usuário testou algo por conta própria, **não sei**. O README diz que as heurísticas "não foram calibradas contra hardware real".

| Item | Testado em hardware? | Testado em software com áudio real? | Base documental |
|---|---|---|---|
| Patch MG-30 (guitarra) | Não | Sim, 1 arquivo (`EG 1.wav`: Plexi 100W, ~86%, CMP=K Comp, EFX=Katana Boost, RVB=Hall); arquivo hoje indisponível | Manual oficial + catálogo transcrito |
| Curvas `jazz_clean`, `plexi_100w`, `dual_rect` | Não | Indireto | **Estimadas**, sem medição |
| Demais 32 amps da MG-30 | Não | Não (sem curva, nunca são escolhidos) | Manual oficial fw 4.03 |
| Patch Tank-B (baixo) | Não | **Não** (sem áudio de baixo real) | Manual transcrito |
| Preamps Tank-B 1, 2, 4, 5, 7, 8, 9 | Não | Não | Manual transcrito |
| Preamps Tank-B 3 e 6 | Não | Inalcançáveis pelo classificador | Manual transcrito |
| Recomendação de teclado (`.sf2` + preset) | Não | **Não** (sem biblioteca `.sf2`) | Metodologia própria |
| Guia de efeitos do Audio Evolution | Não | Chamada direta com features ilustrativas | Manuais `.md` + screenshots do app 5.0.5.0 |
| Relatório de mixagem Ui24R | Não | Sim, só com 1 canal (guitarra) | Faixa de fader **estimada**; `input_list` **TODO** |
| Ficha visual (hora/%) | n/a | Sim | Convenção de apresentação; nenhum dos 3 equipamentos documenta ângulo de knob |

---

## 9. Decisões travadas e motivo

1. **Design defensivo:** nunca estimar o que `AudioFeatures` não mede (delay, tipo de modulação, wah, ressonância de EQ). *Motivo:* inventar parâmetro engana o usuário; melhor catalogar e deixar desligado.
2. **YAMLs em `docs/hardware_specs/` são a fonte de verdade;** nada de range ou modelo hardcoded no Python. *Motivo:* trocar/atualizar equipamento sem tocar em código.
3. **Tank-B usa classificação macro, não correspondência espectral.** *Motivo:* 9 slots fixos e EQ de 3 bandas não têm resolução para justificar distância espectral.
4. **Teclado: matching semântico/textual, sem sintetizar áudio dos `.sf2`** (FluidSynth abandonado em 2026-07-22). *Motivo:* sintetizar cada preset da biblioteca inteira é um gargalo de processamento e armazenamento. `pyfluidsynth` fica como extra opcional.
5. **Ui24R: nunca gerar/editar `.show`/`.snapshot`;** única saída é relatório Markdown. O cliente WebSocket é opt-in, manual e não implementado. *Motivo:* formato proprietário fechado; arquivo malformado pode travar a mesa ao vivo.
6. **Pipeline híbrido de stems:** via LOCAL (yt-dlp + HTDemucs) e via MANUAL (Moises); `input_router.py` é o único módulo que conhece as duas; checagem de GPU antes do Demucs; modo econômico sem CUDA. *Motivo:* sem GPU a separação leva 15–30 min por música.
7. **Dependências externas isoladas:** só `demucs_separator.py` e `youtube_downloader.py` conhecem Demucs/yt-dlp. `youtube_downloader.py` exige revisão de segurança antes de commit final.
8. **Modelos pydantic imutáveis**; confiança abaixo de 0,6 vira aviso, nunca falha silenciosa.
9. **`webapp_api` isolada do pipeline;** a única exceção é `POST /match`, que só pode importar `tone_matcher.cli` e `Instrument`. CORS restrito a localhost; `session_id` validado.
10. **Frontend só fala com a API** (`VITE_API_BASE_URL`); `types.ts` apenas espelha o JSON; os dois avisos (roteamento e confiança) nunca são escondidos nem fundidos.
11. **`clock_position`** (7h→12h→5h) é **convenção de apresentação**, não especificação do fabricante; arredondamento "half-up" (`int(x+0.5)`) para ser idêntico ao `Math.round` do JS (um bug real de 5% → 7h/8h motivou isso).
12. **`package` não aborta por falha parcial;** o relatório inclui só os canais que deram certo.
13. **Arbitragem de fontes:** quando duas fontes do usuário divergem, buscar fonte oficial (manual NUX v4.03) ou screenshot real. Os `.md` genéricos já erraram: o "Character VCA/Opto/Vari-Mu" do compressor não existe, e o reverb não tem parâmetro "Type".
14. **Tank-B reconciliada:** os 9 slots são todos fixos e nomeados; a regra antiga "slot 9 reservado ao usuário" foi removida; só o IR_CAB tem slots de usuário (6/7/8).
15. **Steel Singer é EFX, não AMP** (confirmado por vídeo do firmware v3.0); removido de `amp_models`.
16. **XPS-10 = só controlador MIDI** (Local Control desligado); os efeitos reais ficam no Audio Evolution. As conclusões da leitura dos PDFs do XPS-10 **reforçaram** essa decisão, sem mudar código.
17. **Processo de trabalho:** TDD (teste primeiro), cobertura ≥ 80%, **só commitar com confirmação explícita do usuário** ("sim, pode commitar e subir"), commits convencionais (`feat`/`fix`/`docs`; mensagens em inglês nos Sprints 0–9 e em português depois), push em `origin main`.

---

## 10. Pendências e riscos (ordem de prioridade)

**Alta — afetam a confiança no resultado**
1. **Nada validado em hardware** (seção 8). Todos os valores de patch são heurísticas; o risco é o usuário confiar em números nunca testados no aparelho.
2. **Guitarra sempre cai em 1 de 3 amps:** só há 3 curvas (estimadas) para 35 amps. Medir/capturar curvas reais e adicionar mais amps é o maior ganho de precisão.
3. **Teclado sem teste real:** falta a biblioteca `.sf2` e o caminho local do Google Drive (`ir_sources.yaml: local_path: null`; o acesso ao Drive pelo navegador foi bloqueado por política na sessão). Para destravar o teclado, os `.sf2` precisam estar em `inputs/soundfonts_library/`: é o **único** caminho que o código lê (`cli.py` e `webapp_api/match_service.py`); o `ir_sources.yaml` não é lido por nenhum código.
4. **Sem teste de integração** (`tests/integration/` vazio). Um bug real (pasta de stem manual errada) passou nos testes unitários por usar um diretório de teste simplificado.
5. **Confiança do baixo é constante por faixa**, não medida; a do teclado mede texto, não som.
5a. **Tank-B: conflito entre spec e código.** A regra de decisão no fim de `mvave_tankb_blocks.yaml` diz que o engine **deve escolher obrigatoriamente** um `preamp_slots[1..9]` **e** um `ir_cab_slots[1..8]`. O `mvave_tankb_mapper.py` escolhe o preamp (vem de `StyleMatch.slot`), mas **fixa o IR no slot 1** (`_FALLBACK_SLOT = 1`; comentário no código: "ainda sem lógica de seleção de IR"). Efeito: todo patch de baixo sai com o IR do slot 1, qualquer que seja o preamp. Decisão pendente: implementar a seleção de IR ou rebaixar a regra no YAML. O validador já sinaliza o sintoma como AVISO `TB-IR-02` (IR no slot 1 com preamp diferente do 1): numa medição com 1.050 patches do pipeline real, 798 (76%) dispararam o aviso.
5b. **Validador: estrutura, não som; faixas padrão.** O validador checa estrutura contra os YAMLs, não o som, e não prova que o patch funciona no aparelho. Por falta de faixas reais no catálogo, os knobs da MG-30 sem entrada em `<bloco>_params` usam `[0, 100]` (`param_scale`). Falta medir faixas reais no aparelho ou nos manuais.
5c. **Validador: a grade de regressão é circular.** Mapper e validador leem os mesmos YAMLs, então a grade (144 entradas × os pipelines reais) só garante sincronia entre eles. Se um YAML estiver errado, os dois errarão juntos. Um conjunto de referência independente (patches conferidos no aparelho) ainda não existe.
5d. **Os 12 presets de texto do Tank-B de agosto não são `PedalPatch`.** Informação do usuário; não sei onde estão nem os vi. Precisariam de um conversor para `PedalPatch` antes de passar pelo `validate`; sem ele, o validador não cobre os erros que já ocorreram neles (IR acima de 8, `TYPE`/`MASTER` ausentes, Delay+Reverb com mais parâmetros que os 2 knobs do SPACE) a não ser que sejam reescritos como JSON de patch.
5e. **`TYPE` e `MASTER` seguem fora do YAML da Tank-B.** Sem eles no YAML, o validador não pode exigi-los (decisão de 2026-10-20: não validar agora). Para voltar a esse ponto, é preciso primeiro descrever esses parâmetros em `mvave_tankb_blocks.yaml` (fora do escopo da tarefa do validador, que não altera YAMLs).

**Média**
6. `config.json` → `input_list` da Ui24R é **TODO** (só exemplo ilustrativo); faixa de fader `−inf…+10 dB` é estimada.
7. Tank-B: slots 3 e 6 inalcançáveis; IR_CAB fixo no slot 1 (conflito com a spec: item 5a); sem seleção de IR nem uso da biblioteca externa de IRs.
8. Parâmetros não estimados (WAH/EQ/MOD/DLY da MG-30; Delay e Chorus/Flanger do app; pré-delay, width, density do reverb; threshold/release do compressor).
8a. **Ordem GATE → CMP na MG-30 (dúvida em aberto).** O `nux_mg30_mapper.py` emite GATE antes de CMP, mas a ordem de fábrica em `signal_chain` é CMP antes de GATE (o usuário pode reordenar no aparelho). Não sei se é intencional. Por decisão de 2026-10-20 o validador **não** emite aviso de ordem na MG-30.
9. Via LOCAL com guitarra/teclado usa o stem `other` (impreciso); preferir Moises. Sem GPU o Demucs é lento (neste ambiente `torch.cuda.is_available()` era `False`).
10. **Pedido do usuário adiado até a guitarra ficar pronta (agora provavelmente liberado):** redesenhar o painel do teclado no frontend para refletir que o XPS-10 é só controlador MIDI e o Audio Evolution é o host que carrega o `.sf2`. Há screenshots reais em `IMG tonebooster/`. O manual `XPS-10_PT.pdf` pode ter o diagrama do painel, mas precisa de `poppler` ou de prints enviados pelo usuário.
11. **Achados dos PDFs do XPS-10 ainda sem implementação** (decisão do usuário pendente): o canal MIDI é configurável/"memorizado" (a documentação do projeto sugeria canal 1); os knobs físicos continuam transmitindo CC 71/72/73/74 mesmo com Local Control desligado (poderiam controlar plugins ao vivo — recurso novo, fora do escopo atual).

**Baixa — higiene de documentação (não corrigida a pedido: "não altere nenhum outro arquivo")**
12. `CLAUDE.md` está **desatualizado** em pontos: a linha ~7 do `CLAUDE.md`, a docstring de `amp_matcher.py` (linha 1) e o cabeçalho de `nux_mg30_effects_catalog.yaml` (linha 5) ainda dizem "34 amps" (são 35; a correção do código e do YAML fica para depois, fora desta tarefa); linha ~22 diz "8 auto-selecionáveis + 1 custom do usuário" e "9 slots de IR" (são 9 preamps fixos e 8 slots de IR); linhas ~179 e ~181 ainda falam do slot 9 `custom_user`; linha ~163 sobre `comp_character` Opto/VCA foi superada pelo bullet seguinte (Smooth/Punch/Complex).
13. `README.md` ainda diz "211 testes" (linha ~10) e "174 testes" (linha ~174); o valor atual é **377**. Nem o `README.md` nem o `CLAUDE.md` documentam `validate` e `--strict` (o usuário pediu para não alterá-los na tarefa do validador).
14. **Origem do "56 efeitos" da MG-30 (esclarecida).** O cabeçalho de `nux_mg30_effects_catalog.yaml` cita como fonte o manual `manual_nux_mg30.md` (2026-08-10) e fala em "56 efeitos nativos documentados". As 8 listas legadas `*_models` de `nux_mg30_blocks.yaml` somam exatamente 56 (EFX 16 + CMP 3 + MOD 13 + EQ 4 + DLY 8 + RVB 6 + WAH 5 + GATE 1). O catálogo atual tem só **50** entradas (EFX 14, MOD 14 e nenhuma lista de WAH). `CLAUDE.md` e `README.md` repetem o "56". O arquivo `manual_nux_mg30.md` não está no repositório; onde ele está: **não sei**.
15. Versão do Audio Evolution inconsistente **dentro do mesmo arquivo**: `audio_evolution_effects.yaml` cita `5.0.5.0` na linha 7 (comentário sobre os screenshots reais) e traz `app_version: "5.5.7.x"` na linha 18; o `CLAUDE.md` também usa 5.5.7.x. Versão real do app: **não sei**.
16. **Listas legadas x catálogo, sem fonte da verdade definida.** `nux_mg30_blocks.yaml` tem 8 listas `*_models` legadas (EFX, CMP, MOD, EQ, DLY, RVB, WAH, GATE; 56 entradas) que **nenhum código nem teste lê**: o mapper usa só `amp_models` desse arquivo e as chaves `cmp`/`efx`/`rvb` do `nux_mg30_effects_catalog.yaml`. As duas fontes divergem: EFX 16 × 14 (só no legado: `full_od_hp`, `horsemen_od`, `touch_wah`; só no catálogo: `st_singer`); MOD 13 × 14 (só no legado: `ce1_ce2`, `monoctave`; só no catálogo: `ce_1`, `ce_2`, `sch_1`); EQ (4 ids) e DLY (5 ids) trazem os mesmos efeitos com ids diferentes; CMP, RVB e GATE coincidem. Nos ids comuns, 13 têm o texto de `based_on` diferente; em 5 deles (por minha leitura: `crunch`, `k_comp`, `rose`, `st_chorus`, `t_scream`) o equipamento citado é outro, e nos demais a diferença é de grafia ou de detalhe. **Não há regra definida** de qual arquivo vale: o `CLAUDE.md` lista `nux_mg30_blocks.yaml` como fonte de verdade de todos os blocos, enquanto o cabeçalho do catálogo diz que ele cobre os "OUTROS blocos". Decisão pendente nos YAMLs. **O validador adota uma regra própria desde 2026-10-20 (seção 5):** catálogo primeiro; a lista legada só vale como fallback de existência, com AVISO; chaves aceitas = knobs do catálogo mais as chaves de `<bloco>_params`.
17. `websocket_client.py` vazio (decisão consciente, mas confunde quem lê a árvore).
18. Warning do pytest (`httpx` obsoleto no `TestClient`); inofensivo hoje.

**Operacional**
19. **Push pendente.** Os 6 commits do validador (`f4237a5`, `b6f7681`, `f56dd89`, `5f62203`, `8ee5f9e`, `b0b517f`) e o commit de documentação que os registra estavam só locais em 2026-10-20 (`main` à frente do `origin/main`); o push depende de autorização do usuário. Confira com `git status -sb`. `HANDOFF.md` e `STATUS.md` foram adicionados em `74b02eb` e `fd698ee`.
20. **Escopo do `--strict`.** Para implementar a flag, o passo 6 alterou `match`, `package` e `run_full_package` em `cli.py`. Isso foi interpretado como parte do "registro do comando na CLI" autorizado; o usuário pode vetar antes do push (o commit é `b0b517f` e o comportamento sem a flag não muda).

---

## 11. Histórico resumido dos sprints

| Sprint | Data (commit) | O que entregou |
|---|---|---|
| 0 | 2026-07-22 (`016d15d`) | Scaffold do projeto. |
| (pré-1) | 2026-07-22 (`5cedb65`, `b05811c`) | Módulo `keyboard_engine` e módulo de mixagem Ui24R; unificação do Sprint 1 entre instrumentos. |
| 1 | 2026-07-22 (`da74aa9`) | Roteamento híbrido unificado (MANUAL × LOCAL) para os 3 instrumentos. |
| 2 | 2026-07-22 (`48db868`) | Separação com Demucs e modo econômico sem GPU. |
| 3 | 2026-07-22 (`731e8c6`) | Extração de features DSP compartilhadas (`AudioFeatures`). |
| 4 | 2026-07-22 (`bd8a000`) | Matching espectral de amp (guitarra) e classificador de estilo (baixo). |
| 5 | 2026-07-22 (`dd137b3`) | Mappers para MG-30 e Tank-B. |
| 6 | 2026-07-23 (`38125d9`) | Módulo do teclado: indexação de `.sf2` e matching semântico. |
| 7 | 2026-07-23 (`cff6d14`) | Módulo de mixagem Ui24R (fader, compressão, aux, relatório). |
| 8 | 2026-07-23 (`0626d3b`) | CLI unificado, um instrumento por execução. |
| 9 | 2026-07-23 (`772ad65`) | README final. No mesmo dia: correção da pasta de stems manuais (`e43c2a4`) e recorte `--start/--end` (`645f144`). |
| 10 | 2026-07-28 (`8f2d517`, `725eb3b`) | API read-only (`webapp_api`) com isolamento garantido por teste. |
| 11 | 2026-07-28 (`0fe8ca1`) | `POST /match` ligado ao pipeline real via `tone_matcher.cli`. |
| 12 | 2026-08-06 (`7f7fd6c`) | Scaffold do frontend (Vite + React + TS + Tailwind), tela Biblioteca. |
| 13 | 2026-08-06 (`8d99f81`) | Fluxo Analisar: formulário → `POST /match` → resultado completo com os dois avisos. |

**Fora do roadmap numerado:**
- 2026-08-06 (`717cd7b`): comando `package` (3 instrumentos + relatório numa sessão).
- 2026-08-07 (`d8a4481`): redesenho visual do frontend ("console técnico").
- 2026-08-14 (`ff5882f`): ficha visual de preset (knob/hora/%) + painel React com knobs.
- 2026-08-19 (`9a0ae99`): efeitos reais da MG-30 (CMP/RVB/EFX) + catálogo de 35 amps reconciliado.
- 2026-08-19 (`4776e78`): Tank-B reconciliada contra o manual (9 preamps reais, 8 slots de IR, Pitch Shifter).
- 2026-08-19 (`9049bdc`): Reverb/EQ/Compressor reais do Audio Evolution Mobile.
- 2026-08-19 (`f5becbb`): correção do Compressor (Smooth/Punch/Complex) e do Reverb (estilo sugerido) contra 13 screenshots reais.
- 2026-10-20 (`74b02eb`, `fd698ee`, `d0e6758`): `HANDOFF.md` e `STATUS.md`, fechamento do piloto e reconciliação (só documentação). Análise dos PDFs do XPS-10 sem implementação.
- 2026-10-20 (`f4237a5`, `b6f7681`, `f56dd89`, `5f62203`, `8ee5f9e`, `b0b517f`; commits locais): validador de patches (`tone_matcher/validation/`), comando `validate` e flag `--strict` (seção 5).
