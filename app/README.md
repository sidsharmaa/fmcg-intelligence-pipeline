# FMCG Deal Intelligence — Frontend

React 19 + TypeScript + Vite application. Talks to the FastAPI backend in `../api`. See the [repo root README](../README.md) for the full system overview, architecture, and how this fits into the pipeline.

## Commands

```bash
npm install
npm run dev        # dev server at http://localhost:5173
npm run build       # production build -> dist/
npm run lint
```

## Environment

Copy `.env.example` to `.env` and set:

| Variable | Purpose | Default |
|---|---|---|
| `VITE_API_BASE_URL` | Base URL of the FastAPI backend | `http://127.0.0.1:8000` |
| `VITE_USE_MOCKS` | `true` to run against in-memory mock data instead of a live backend (useful for frontend-only work) | `false` |

## Backend

```bash
# from repo root, with the venv from requirements.txt active
python -m uvicorn api.main:app --reload --port 8000
```

## Design system

Design tokens live in `src/styles/tokens.css` — semantic CSS variables with full light/dark pairs, no hardcoded colors anywhere in the component tree. Component/page conventions follow that token system consistently across `src/components/` and `src/pages/`.
