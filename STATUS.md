# STATUS — Tone Matcher (2026-10-20, último commit de código b0b517f)

## Pronto
- Sprints 0–13 e validador de patches: `tone-matcher validate <json>` e `--strict` em `match`/`package` (6 commits locais, sem push).
- Catálogos reconciliados com manuais/screenshots (MG-30, Tank-B, Audio Evolution). Verificado em 2026-10-20: 377 testes (99%), ruff/mypy limpos; frontend 42 testes.

## Em andamento
- Nada em código. Aguardando a autorização do usuário para o push dos commits do validador.

## Riscos principais
- Nada validado em hardware. O validador checa estrutura, não som; faixas de knob usam [0,100] e a grade de regressão é circular (mapper x mesmos YAMLs).
- Tank-B: a spec exige escolher IR e preamp, mas o mapper fixa o IR no slot 1 (hoje só um AVISO TB-IR-02); TYPE e MASTER seguem fora do YAML.
- MG-30: listas `*_models` legadas x catálogo divergem, sem regra de fonte da verdade nos YAMLs; GATE antes de CMP no mapper é dúvida em aberto.
- Os 12 presets de texto do Tank-B de agosto não são PedalPatch e precisariam de um conversor. Teclado nunca rodou com .sf2 reais.

## Próximo passo
1. Autorizar o push; depois atualizar CLAUDE.md e README.md (`validate`, `--strict`, contagem de testes).
2. Colocar os .sf2 em inputs/soundfonts_library/ (único caminho que o código lê; ir_sources.yaml não é lido) e rodar o teclado.
3. Decidir: seleção de IR da Tank-B, fonte da verdade da MG-30, conversor dos 12 presets, descrição de TYPE/MASTER no YAML.
4. Redesenhar o painel do teclado (XPS-10 = controlador MIDI; Audio Evolution = host).

## Fechamento do piloto (2026-10-20)
- Piloto de organização fechado: pasta local, GitHub (privado) e Project vinculados.
- Pendências conhecidas: validate_patch implementado (local, sem push); conjunto de referência independente; teclado sem .sf2 reais; baixo sem áudio real.
- Atualizar CLAUDE.md e README.md (seção 10 do HANDOFF.md).
