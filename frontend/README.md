# Tone Matcher — Frontend

App web (Vite + React + TypeScript + Tailwind) que consome a `webapp_api` (`src/webapp_api/`, backend do repo) — nunca reimplementa lógica do pipeline, só fala com a API via `fetch`.

## Rodando localmente

```bash
# 1. Backend (na raiz do repo)
pip install -e ".[webapp]"
uvicorn webapp_api.main:app --reload

# 2. Frontend (nesta pasta)
npm install
cp .env.example .env.local   # ajuste VITE_API_BASE_URL se a API não estiver em 127.0.0.1:8000
npm run dev
```

Abre em `http://localhost:5173`. O backend só aceita requisições de `localhost:5173`/`localhost:4173` (CORS restrito — ver `LOCAL_FRONTEND_ORIGINS` em `src/webapp_api/app.py`).

## Estrutura

```
src/
├── api/client.ts          # fetch wrapper tipado — único ponto que fala com a webapp_api
├── types.ts                # espelho tipado do JSON que a webapp_api devolve (sem lógica)
├── utils/format.ts          # formatConfidence, compartilhado entre os componentes
├── components/
│   ├── primitives.tsx        # Row/WarningBanner — compartilhados
│   ├── InstrumentCard.tsx     # card compacto (tela Biblioteca)
│   └── ResultPanel.tsx         # painel completo (tela Analisar — "tela do dispositivo")
└── screens/
    ├── Library.tsx            # biblioteca de patches (GET /patches/{instrument})
    └── Analyze.tsx              # formulário → POST /match → ResultPanel
```

## Testes

```bash
npm test          # Vitest + Testing Library
npx tsc -b        # type-check
npm run lint      # oxlint
```

## Tema

Dark, com um acento de cor por instrumento (definido em `src/index.css` via `@theme` do Tailwind v4): `guitar` (âmbar), `bass` (ciano), `keyboard` (roxo/violeta).
