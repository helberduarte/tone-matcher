# STATUS — Tone Matcher (2026-10-20, último commit de código f5becbb)

## Pronto
- Sprints 0–13: pipeline (YouTube/arquivo/Moises → Demucs → DSP), CLI `match`/`package`, API (4 endpoints), frontend (Biblioteca + Analisar).
- Catálogos reconciliados com manuais/screenshots (MG-30, Tank-B, Audio Evolution). Verificado em 2026-10-20: backend 220 testes (99%), ruff/mypy limpos; frontend 42 testes, tsc/oxlint limpos.

## Em andamento
- Nada em código. PDFs do XPS-10 analisados sem mudanças (XPS-10_PT.pdf não lido: falta poppler).

## Riscos principais
- Nada validado em hardware (valores são heurísticas); guitarra só tem 3 curvas de amp estimadas para 35 amps.
- Teclado nunca rodou com .sf2 reais; não há testes de integração.
- Tank-B: a spec exige escolher IR e preamp, mas o mapper fixa o IR no slot 1 (conflito spec x código).
- MG-30: listas `*_models` legadas x catálogo de efeitos divergem, sem regra de fonte da verdade.

## Próximo passo
1. Colocar os .sf2 em inputs/soundfonts_library/ (único caminho que o código lê; ir_sources.yaml não é lido) e rodar o teclado.
2. Redesenhar o painel do teclado (XPS-10 = controlador MIDI; Audio Evolution = host) com os screenshots disponíveis.
3. Decidir os achados do XPS-10 (canal MIDI configurável; CCs dos knobs físicos).
4. Corrigir docs desatualizadas (CLAUDE.md/README) e confirmar o input_list da Ui24R.

## Fechamento do piloto (2026-10-20)
- Piloto de organização fechado: pasta local, GitHub (privado) e Project vinculados.
- Pendências conhecidas: validate_patch inexistente; conjunto de referência de teste; teclado sem .sf2 reais; baixo sem áudio real.
- Atualizar CLAUDE.md e README.md (seção 10 do HANDOFF.md).
