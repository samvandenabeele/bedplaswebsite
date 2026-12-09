# Notes for AI assistants

See README.md for setup. Conventions:

- Code, identifiers and comments in English; everything users see in Dutch (UI text, API error messages, export).
- Prefer a library over hand-written code (SQLAlchemy, Pydantic, Flask-Migrate, TanStack Query, Headless UI, tailwind-merge).
- Backend: all derived numbers live in `backend/app/calculations.py`; permissions in `backend/app/access.py`; labels and intake questions in `backend/app/vocabulary.py`. Schema changes need an Alembic migration (`uv run flask db migrate`). Run `uv run pytest` and `uv run ruff check .`.
- Frontend: server state through hooks in `src/queries.ts`; shared controls in `src/components/ui.tsx`. Run `npm run lint`, `npx prettier --write src` and `npm run build`.
- Design: follow `.claude/skills/frontend-design`. Colour carries meaning: straw = pees, lagoon = drinks, wet (raspberry) = accidents. No all-caps labels, no shadow-card layouts. One typeface (Atkinson Hyperlegible Next).
