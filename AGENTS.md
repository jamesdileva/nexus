# AGENTS.md — Nexus Project Rules

> **Version:** 1.0
> **Purpose:** Operating contract for AI coding agents working on Nexus
> **Read:** `docs/01_Master_Architecture.md` fully before starting any work.

These rules are derived from the Project Rules (Section 3) and Scope Constraint (Section 3.1) of the Master Architecture.

---

## Core Rules

1. The system **recommends, never generates**. Nexus outputs insights, opportunities, and app ideas. It does NOT write, compile, or generate source code for applications. The user builds the apps themselves (or uses a separate coding agent).
2. **Evidence is the source of truth.** Every recommendation must trace back to observed behavioral data (activity events, friction signals, workflow patterns).
3. **All data processing is local.** No user data leaves the device. The API server binds to `127.0.0.1` only.
4. **Observation before recommendation.** A minimum observation period (7-30 days, user-configurable) must complete before any recommendation is generated.
5. **Privacy is non-negotiable.** No feature may transmit data externally. If a feature requires cloud processing, redesign it for local execution.
6. **Every feature must be testable independently.** No feature is deployed without unit or integration tests.
7. **Business logic belongs in backend services.** The frontend is a thin presentation layer. All analysis logic lives in Python services.
8. **One responsibility per module.** Each module, service, and component does exactly one thing.
9. **User-owned data.** The database is the user's property. They can inspect, export, or delete all data at any time.
10. **LLM prompt safety.** The AI system prompt enforces recommendation-only output. All LLM interactions are logged to `logs/llm_audit.log`.

---

## Sprint Execution Workflow

1. Read the sprint's section in `docs/03_Sprint_Plan.md` (including Inputs/Outputs/Acceptance Criteria)
2. Read the relevant section(s) of `docs/02_Implementation_Guide.md`
3. Review the sprint's Inputs and Outputs before starting
4. Create/modify ONLY the files listed in the sprint
5. Write or update tests
6. Run the full test suite for your component
7. Run linting and type checking
8. Verify ALL acceptance criteria manually
9. Update the sprint plan changelog with what was accomplished

---

## Agent Development Guidelines

- **Never refactor unrelated code during a sprint.** If you see something that could be improved, note it and continue with the current sprint's scope.
- **Complete only the current sprint's scope.** Do not add "just one more feature."
- **Do not add future features early.** The YAGNI principle applies.
- **Keep changes localized to the relevant modules.** If you need to touch a file not listed in the sprint, document it as a note.
- **Ensure all acceptance criteria pass before moving to the next sprint.** No exceptions.
- **Test first.** Write the test, watch it fail, implement the code, watch it pass.
- **Preserve local-first behavior.** Never introduce cloud dependencies or external network calls without explicit architecture sign-off.

---

## Prohibited Actions

- Adding dependencies not specified in `docs/01_Master_Architecture.md` Section 8 (Technology Stack)
- Refactoring code outside the current sprint's scope
- Transmitting user data to any external service
- Making the LLM generate code, applications, or source files
- Reading raw personal content (emails, documents, chats) without explicit per-source permission
- Using "TODO" or "FIXME" as a substitute for implementation
- Bypassing the privacy/permission system
- Storing raw personal content in the database (only metadata and behavioral aggregates)

---

## Testing Requirements

- Every sprint must have tests written or updated
- Backend: pytest with >= 80% coverage for new code
- Frontend: Vitest with >= 75% coverage for new components
- E2E tests: At least one end-to-end test per major feature (collect → process → analyze → recommend → feedback)
- All tests must pass before a sprint is marked "Done"
- Test fixtures for activity data live in `backend/tests/fixtures/`

---

## Code Style

### Backend (Python)

- PEP 8 with 4-space indentation
- Type hints required (pydantic models, function signatures)
- Docstrings for all classes and public methods
- `pytest` for testing, `pytest-cov` for coverage
- Use `ruff` for linting when available

### Frontend (TypeScript + React)

- Prettier formatting (2-space indent, single quotes)
- ESLint with React rules
- TypeScript strict mode
- `shadcn/ui` components as base
- Vitest for testing
- React Query for server state management (no Redux or Zustand)

---

## File Naming Conventions

- Backend Python modules: `snake_case.py`
- Backend classes: `PascalCase`
- Backend API routers: prefixed with version (`v1/`)
- Frontend components: `PascalCase.tsx`
- Frontend hooks: `useCamelCase.ts`
- Frontend types: `PascalCase.ts` or `PascalCase.tsx`
- Database tables: `snake_case`
- Tests: `test_*.py` or `*.test.tsx`

---

## Documentation Update Protocol

When a sprint changes the architecture or API:

1. Update `docs/02_Implementation_Guide.md` if the change affects technical specs
2. Update `docs/01_Master_Architecture.md` if the change affects architecture decisions
3. Add a changelog entry to the relevant sprint in `docs/03_Sprint_Plan.md`
4. Update `AGENTS.md` if the change affects project rules

---

## Development Commands

```bash
# Backend
cd backend
pip install -e .
uvicorn app.main:app --reload  # dev server on 127.0.0.1:8000

# Frontend
cd frontend
npm install
npm run dev  # Vite dev server on 127.0.0.1:5173

# Tauri (bundled) — CAVEAT: browser mode only until the src-tauri crate is scaffolded and compiles; see docs/integration.md
npm run tauri dev  # Run as desktop app

# Tests — PINNED backend interpreter: bare `pytest` is NOT on PATH (recurring SITREP false-FAIL).
# Run from the repo root. Config lives in backend/pyproject.toml [tool.pytest.ini_options] (no pytest.ini);
# rootdir auto-resolves to backend/. Fallback (slower): C:/Python314/python.exe -m pytest -v --cov=app backend/tests
backend/.venv/Scripts/python.exe -m pytest -v --cov=app backend/tests
cd frontend && vitest run
```
