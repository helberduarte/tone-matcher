# STATUS — Tone Matcher (2026-10-20, último commit de código b0b517f)

## Pronto
- Sprints 0–13 e validador de patches: `tone-matcher validate <json>` e `--strict` em `match`/`package`.
- Catálogos reconciliados com manuais/screenshots (MG-30, Tank-B, Audio Evolution). Verificado em 2026-10-20: 377 testes (99%), ruff/mypy limpos; frontend 42 testes.

## Em andamento
- Nada em código.

## Riscos principais
- Nada validado em hardware. O validador checa estrutura, não som; faixas de knob usam [0,100] e a grade de regressão é circular (mapper x mesmos YAMLs).
- Tank-B: a spec exige escolher IR e preamp, mas o mapper fixa o IR no slot 1 (hoje só um AVISO TB-IR-02); TYPE e MASTER seguem fora do YAML.
- MG-30: listas `*_models` legadas x catálogo divergem, sem regra de fonte da verdade nos YAMLs; GATE antes de CMP no mapper é dúvida em aberto.
- Os 12 presets de texto do Tank-B de agosto não são PedalPatch e precisariam de um conversor. Teclado nunca rodou com .sf2 reais.

## Próximo passo
1. ~~Atualizar CLAUDE.md e README.md~~ — feito em 2026-10-26 (`730fc4b`). O CLAUDE.md agora avisa que o "Estado do projeto" é diário histórico; números atuais seguem aqui e no HANDOFF.md.
2. Colocar os .sf2 em inputs/soundfonts_library/ (único caminho que o código lê; ir_sources.yaml não é lido) e rodar o teclado. Depende do usuário copiar os arquivos.
3. Decidir no chat do Project (recomendação entre parênteses): (b) fonte da verdade da MG-30 (unificar com o catálogo como base); (d) TYPE/MASTER no YAML da Tank-B (descrever após conferir no M-EFCS); (a) seleção de IR da Tank-B (rebaixar a regra no YAML); (c) conversor dos 12 presets de agosto (sim, viram referência independente; falta saber onde estão). Implementar nessa ordem: b, d, a, c.
4. Redesenhar o painel do teclado (XPS-10 = controlador MIDI; Audio Evolution = host). Depois do passo 2; falta o diagrama do XPS-10_PT.pdf (prints do usuário).
5. Validar 3–5 patches em aparelho (MG-30 e Tank-B) para criar o conjunto de referência independente.
6. Medir curvas reais de amp (hoje 3 estimadas para 35 amps), priorizando pelo resultado do passo 5.

## Organização (2026-10-26)
- Os chats antigos do Claude Code ("Helber Tone Matcher 1" e "Helber Tone Matcher 2 (Sprint 10)") foram encerrados; todo o conteúdo relevante está neste repositório. Planejamento segue no chat do Project; implementação em sessões do Claude Code na pasta do repo.

## Fechamento do piloto (2026-10-20)
- Piloto de organização fechado: pasta local, GitHub (privado) e Project vinculados.
- Pendências conhecidas: validate_patch implementado; conjunto de referência independente; teclado sem .sf2 reais; baixo sem áudio real.
- Atualizar CLAUDE.md e README.md (seção 10 do HANDOFF.md).
