# STATUS — Tone Matcher (2026-10-20, commit base f5becbb)

## Pronto
- Roadmap Sprints 0–13: pipeline (YouTube/arquivo/Moises → Demucs → DSP), CLI `match`/`package`, API (4 endpoints) e frontend (Biblioteca + Analisar).
- Catálogos reconciliados com manuais e screenshots: MG-30 (35 amps, efeitos CMP/RVB/EFX), Tank-B (9 preamps, 8 IRs), Audio Evolution (Reverb/EQ/Compressor).
- Verificado hoje: backend 220 testes (99% cobertura), ruff/mypy limpos; frontend 42 testes, tsc/oxlint limpos. Tudo em origin/main.

## Em andamento
- Nada em código. Análise dos PDFs do XPS-10 concluída sem mudanças (XPS-10_PT.pdf não lido: falta poppler).

## Riscos principais
- Nada foi validado em hardware; todos os valores são heurísticas.
- Guitarra só tem 3 curvas de amp (estimadas) para 35 amps.
- Teclado nunca rodou com .sf2 reais (falta a pasta do Google Drive); não há testes de integração.

## Próximo passo
1. Usuário informa o caminho local da biblioteca .sf2/IRs → rodar o teclado ponta a ponta.
2. Redesenhar o painel do teclado (XPS-10 = controlador MIDI; Audio Evolution = host) com os screenshots já disponíveis.
3. Decidir sobre os achados do XPS-10 (canal MIDI configurável; CCs dos knobs físicos).
4. Corrigir docs desatualizadas (CLAUDE.md/README) e confirmar o input_list da Ui24R.

## Fechamento do piloto (2026-10-20)
- Piloto de organização fechado: pasta local, GitHub (privado) e Project vinculados.
- Pendências conhecidas: validate_patch inexistente; conjunto de referência de teste; teclado sem .sf2 reais; baixo sem áudio real.
- Atualizar CLAUDE.md e README.md (seção 10 do HANDOFF.md).
