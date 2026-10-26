# Tone Matcher

Workstation inteligente de timbres multi-instrumento: recebe um áudio (multitrack, arquivo isolado ou link do YouTube), analisa o timbre e devolve a parametrização (ou recomendação) para quatro verticais:

- **Guitarra** — NUX MG-30 (firmware v4.0.3). Correspondência espectral fina contra curvas de referência (35 amps).
- **Baixo** — M-VAVE Tank-B. Classificação macro de estilo (8 categorias → 1 de 9 slots fixos) — o hardware não tem resolução para correspondência espectral fina, então nem tentamos.
- **Teclado/Synth** — Roland XPS-10 (controlador MIDI) + Audio Evolution Mobile + biblioteca local de SoundFonts `.sf2`. Indexação **semântica** (nomes de preset via `sf2utils`, sem sintetizar áudio) cruzada por similaridade de texto com tags derivadas do timbre-alvo.
- **Mixagem** — Soundcraft Ui24R como nó central de saída: sugere fader (dB), compressão de canal e envio de aux (reverb) por instrumento, entregue como relatório Markdown. **Nunca gera/edita arquivos `.show`/`.snapshot`** da mesa (formato proprietário fechado — risco de corromper o hardware em ambiente ao vivo).

> Status: Sprints 0–13 concluídos (scaffold → CLI → API read-only → API com wiring real → frontend scaffold → fluxo de análise) + orquestração "pacote completo" (`tone-matcher package`) + ficha visual de preset (knob/hora/%) + painel visual com knobs reais no frontend + seleção de efeitos reais do MG-30 (50 efeitos no catálogo, CMP/RVB/EFX escolhidos por análise real) + validador de patches (`tone-matcher validate`, `--strict`). Backend: 377 testes, ~99% de cobertura, `ruff`/`mypy` limpos. Frontend: 42 testes (Vitest), `tsc`/`oxlint` limpos. Estado detalhado, pendências e riscos: [`HANDOFF.md`](HANDOFF.md) e [`STATUS.md`](STATUS.md).

## Instalação

```bash
pip install -e ".[dev]"
```

As dependências pesadas (`demucs`, `torch`, `librosa`) são reais e vão ser baixadas — se você só quer rodar os testes (que mockam essas libs), pode instalar um subconjunto leve; veja [`CLAUDE.md`](CLAUDE.md#comandos).

## Uso

O CLI tem 3 comandos: `match` (um instrumento por invocação), `package` (pacote completo — os 3 instrumentos + relatório de mixagem numa única sessão) e `validate` (confere a estrutura de um patch já gerado).

### `match` — um instrumento por execução

```bash
# Guitarra, a partir de um link do YouTube
tone-matcher match --instrument guitar --youtube "https://youtu.be/exemplo"

# Guitarra, só um trecho representativo (01:15 a 02:33) — mais preciso e
# mais rápido do que analisar a música inteira, porque evita misturar
# seções com timbres diferentes e o Demucs processa menos áudio
tone-matcher match --instrument guitar --youtube "https://youtu.be/exemplo" --start 01:15 --end 02:33

# Baixo, a partir de um arquivo de áudio completo
tone-matcher match --instrument bass --input caminho/para/musica.wav

# Teclado — requer .sf2 em inputs/soundfonts_library/ primeiro
tone-matcher match --instrument keyboard --youtube "https://youtu.be/exemplo"
```

`--start`/`--end` só valem com `--youtube` (ignorados com `--input`/via MANUAL, que já são um arquivo/stem só); aceitam segundos ou `MM:SS`/`HH:MM:SS`, e precisam vir os dois juntos.

### `package` — pacote completo (guitarra + baixo + teclado + relatório de mixagem)

```bash
tone-matcher package --youtube "https://youtu.be/exemplo"
tone-matcher package --youtube "https://youtu.be/exemplo" --session-id minha_sessao
```

Processa os 3 instrumentos a partir da mesma fonte (ou dos stems em `inputs/stems_manuais/`, se houver) e gera `outputs/mixing_reports/<sessão>.md` com fader/compressão/aux por canal — a referência de 0dB do fader é sempre o instrumento mais alto entre os processados com sucesso na sessão.

**Falha de um instrumento nunca aborta a sessão inteira**: se, por exemplo, o teclado não tiver `.sf2` na biblioteca, o comando imprime `[erro] keyboard: ...` explicitamente e segue gerando os patches/relatório dos instrumentos que funcionaram — nunca falha silenciosamente, nunca descarta o que já deu certo.

**Via MANUAL (mais precisa para guitarra/teclado)**: arraste um stem já isolado (ex.: exportado do app Moises) para a pasta do instrumento antes de rodar — o pipeline detecta o arquivo e pula a separação automática:

```
inputs/stems_manuais/guitarra/minha_faixa.wav
inputs/stems_manuais/baixo/minha_faixa.wav
inputs/stems_manuais/teclado/minha_faixa.wav
```

Se houver um arquivo em uma dessas pastas, ele sempre tem prioridade sobre `--youtube`/`--input`.

### `validate` e `--strict` — conferir o patch contra os YAMLs

```bash
tone-matcher validate outputs/patches/bass.json        # saída 0 = sem ERRO; 1 = há ERRO; 2 = não foi possível validar
tone-matcher match --instrument bass --youtube "https://youtu.be/exemplo" --strict
tone-matcher package --youtube "https://youtu.be/exemplo" --strict
```

O validador checa a **estrutura** do patch (blocos, modelos, parâmetros e faixas) contra os YAMLs de `docs/hardware_specs/`. **Não checa o som** nem prova que o patch funciona no aparelho. Cada problema sai como `ERRO` (impossível no aparelho) ou `AVISO` (possível, mas suspeito). Sem `--strict`, `match` e `package` se comportam como antes; com `--strict`, um patch com ERRO não é gravado e o comando sai com 1 (no `package`, só aquele instrumento falha). Não se aplica ao teclado. Lista de regras: seção 5 do [`HANDOFF.md`](HANDOFF.md).

### Saída

| Instrumento | Arquivo gerado | Ficha visual |
|---|---|---|
| Guitarra | `outputs/patches/guitar.json` (`PedalPatch` — blocos da MG-30) | `guitar_ficha.md` |
| Baixo | `outputs/patches/bass.json` (`PedalPatch` — blocos da Tank-B) | `bass_ficha.md` |
| Teclado | `outputs/patches/keyboard/recommendation.json` (preset `.sf2` recomendado + guia de efeitos) | `keyboard/recommendation_ficha.md` |

**Ficha visual** (`*_ficha.md`): cada knob mostrado como posição de hora (7h–5h) + %, formato pra consultar do lado do equipamento — convenção de apresentação (não spec do fabricante, nenhum dos 3 equipamentos documenta ângulo de knob). O teclado é diferente: o XPS-10 não tem knobs de tom (só o [VOLUME]), então a ficha mostra banco/programa a selecionar por menu + os efeitos do Audio Evolution Mobile.

## API read-only (para o frontend)

`src/webapp_api/` expõe os resultados já gerados em `outputs/` como uma API HTTP simples — **não roda o pipeline**, só lê os arquivos que o CLI já escreveu. Isolamento total: nunca importa `tone_matcher`/`keyboard_engine`/`mixing_engine` (garantido por teste de regressão).

```bash
# Instalação — FastAPI/uvicorn ficam fora do install padrão do CLI
pip install -e ".[webapp]"

# Rodar localmente
uvicorn webapp_api.main:app --reload
```

| Endpoint | Lê/chama | Resposta |
|---|---|---|
| `GET /health` | — | `200 {"status": "ok"}` |
| `GET /patches/{instrument}` | `outputs/patches/guitar.json`, `bass.json` ou `keyboard/recommendation.json` (`instrument` = `guitar`\|`bass`\|`keyboard`) | `200` com o JSON do patch, `404` se ainda não foi gerado, `422` se `instrument` for inválido |
| `GET /mixing-reports/{session_id}` | `outputs/mixing_reports/{session_id}.md` | `200` com o Markdown do relatório (texto puro), `404` se não existir, `400` se `session_id` tiver caracteres fora de `[A-Za-z0-9_-]` (proteção contra path traversal) |
| `POST /match` | Chama o pipeline real (`resolve_stem_path`/`run_*_pipeline` de `cli.py`, sem duplicar lógica) e grava o resultado em `outputs/`, mesmos caminhos da tabela de [Saída](#saída) | `200 {"result": <patch json>, "warning": <str\|null>}`, `400` se o pipeline levantar erro (ex.: biblioteca `.sf2` vazia), `422` se `instrument` for inválido |

`POST /match` recebe o mesmo conjunto de parâmetros do CLI, em JSON:

```bash
curl -X POST http://127.0.0.1:8000/match \
  -H "Content-Type: application/json" \
  -d '{"instrument": "guitar", "youtube_url": "https://youtu.be/exemplo", "start": "01:15", "end": "02:33"}'
```

`GET /patches`/`GET /mixing-reports` só servem o que já existe em disco — rode `tone-matcher match ...`/`tone-matcher package ...` (CLI) ou `POST /match` (API) primeiro para gerar os arquivos.

## Frontend (app web)

`frontend/` (Vite + React + TypeScript + Tailwind) consome a API acima — nunca fala direto com o pipeline. Duas telas: **Biblioteca** (lista os patches já gerados) e **Analisar** (formulário → `POST /match` → resultado completo, com os avisos de roteamento e de confiança sempre visíveis). Ver [`frontend/README.md`](frontend/README.md) para instruções completas.

```bash
# Backend
pip install -e ".[webapp]"
uvicorn webapp_api.main:app --reload

# Frontend (outro terminal)
cd frontend
npm install
npm run dev   # http://localhost:5173
```

## Pipeline híbrido de stems

- **Via LOCAL (automática, grátis)**: link do YouTube ou áudio completo → `yt-dlp` baixa o áudio → HTDemucs v4 (Meta) isola `vocals`/`drums`/`bass`/`other` localmente. Roda em modo econômico automaticamente se não houver GPU CUDA disponível (ver aviso no terminal).
- **Via MANUAL (Moises)**: arraste um stem já isolado para `inputs/stems_manuais/{guitarra,baixo,teclado}/` — pula o demixing, vai direto para a análise DSP.

## Limitações conhecidas

- **HTDemucs padrão não separa guitarra de teclado.** O modelo de 4 stems (`vocals`/`drums`/`bass`/`other`) joga guitarra e teclado juntos no stem `other`. Na via LOCAL, o CLI usa esse stem como aproximação e **avisa explicitamente no terminal** quando isso acontece. Para guitarra/teclado, prefira a via MANUAL (Moises) — o baixo não tem esse problema, tem stem dedicado.
- **Heurísticas, não medições de laboratório.** Curvas de referência da guitarra (`docs/amp_reference_curves/*.yaml`), classificação de estilo do baixo, tags semânticas do teclado e sugestões de mixagem são todas heurísticas determinísticas documentadas como estimativas — não foram calibradas contra hardware real. Todo resultado de baixa confiança vem com aviso explícito (`warning` no JSON / `[aviso]` no terminal), nunca falha silenciosamente.
- **Delay não é estimado.** `dsp/spatial_analysis.py` só mede RT60 (cauda de reverb), não tempo de eco — os blocos de delay/aux de delay ficam sempre desligados/zerados em vez de receberem um valor inventado.

## Pendências aguardando confirmação do usuário

Estes itens estão marcados `TODO`/`estimado` nos arquivos e não bloqueiam o uso, mas os valores podem não bater com o hardware real até serem confirmados:

- [`config.json`](config.json) — `input_list` da Ui24R (mapeamento de canais é só um exemplo ilustrativo).
- [`docs/hardware_specs/soundcraft_ui24r_spec.yaml`](docs/hardware_specs/soundcraft_ui24r_spec.yaml) — faixa real de fader (dB).
- [`docs/hardware_specs/ir_sources.yaml`](docs/hardware_specs/ir_sources.yaml) — caminho local da biblioteca externa de IRs e timbres `.sf2`/`.wav`/`.mp3` (Google Drive).

## Troubleshooting

**"Nenhuma GPU CUDA detectada" / separação lenta em CPU** — normal sem placa Nvidia; o HTDemucs pode levar 15–30min por música em CPU. O aviso sugere a via MANUAL (Moises) como alternativa mais rápida para aquela sessão.

**`ValueError: Nenhum preset .sf2 indexado`** — a pasta `inputs/soundfonts_library/` está vazia. Copie seus arquivos `.sf2` para lá antes de rodar `match --instrument keyboard` (ou `package`, que reporta esse erro e segue com os outros instrumentos).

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
src/webapp_api/              # API HTTP (FastAPI) para o frontend — GET read-only + POST /match (wiring)
frontend/                    # app web (Vite+React+TS+Tailwind) — só fala com webapp_api via fetch
tests/unit/                  # testes unitários (espelham a estrutura de src/)
```

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest                       # 377 testes, ~99% cobertura combinada (tone_matcher, keyboard_engine, mixing_engine)
ruff check src/ tests/
mypy src/

# Camada de API (opcional, isolada do CLI)
pip install -e ".[dev,webapp]"
pytest tests/unit/webapp_api
```

Regras de codificação, decisões de arquitetura e estado sprint-a-sprint: [`CLAUDE.md`](CLAUDE.md).
