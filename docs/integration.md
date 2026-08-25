# Nexus Integration Playbook

> **Adaptation note:** This playbook is adapted from the original desktop-integration plan
> (Electron-based) to the shipped stack: **Tauri 2 shell + React/Vite frontend + Python/FastAPI
> backend + optional Ollama local LLM**. Every command and path below reflects the code as it
> exists in this repository.

## 1. Component Map

```
Tauri 2 window (tauri.conf.ts)
        |
Vite dev server / built assets (React, TypeScript)
        |  HTTP via axios (baseURL /api/v1 through the dev proxy)
FastAPI backend (app/main.py, binds 127.0.0.1:8000)
        |                     |                      |
Collector loop      Analysis services     Optional Ollama client
(1 s poll)          (profile/workflow/    (http://127.0.0.1:11434,
(win32gui+psutil)    friction/recs)        loopback-guarded)
        |                     |                      |
        +---------- SQLite (backend/data/nexus.db)--+
```

- **Frontend** (`frontend/`): thin presentation layer. All business logic stays behind the REST
  API; React Query owns server state. Server state refreshes on a 30–60 s polling cadence per hook.
- **Backend** (`backend/app/`): FastAPI app under `/api/v1`. Binds loopback only — no feature may
  expose the API beyond `127.0.0.1` (privacy rule 3).
- **Collector** (`backend/app/services/collector/application_monitor.py`): records an
  `app_focus` event per foreground-app switch (Windows `win32gui`/`win32process`/`psutil`;
  gracefully inert when those imports are unavailable). Sessions split after >30 min gaps.
- **Scheduler** (`backend/app/services/scheduling/recommendation_scheduler.py`): daily
  recommendation generation, gated until the observation period completes.
- **LLM** (`backend/app/services/ai/ollama_client.py`): stdlib-urllib client; constructor refuses
  non-loopback endpoints. Receives behavior **summaries only**, never raw content.

## 2. Ports and Trust Boundaries

| Boundary | Value | Enforced by |
| --- | --- | --- |
| Backend bind | `127.0.0.1:8000` | uvicorn invocation + loopback-first design |
| Frontend dev server | `127.0.0.1:5173` (strict port) | `vite.config.ts` |
| API proxy | `/api/*` → `http://127.0.0.1:8000` | `vite.config.ts` proxy block |
| CORS origins | `localhost:5173`, `127.0.0.1:5173`, `null` (packaged `file://` renderer) | `app/main.py` middleware |
| LLM endpoint | `http://127.0.0.1:11434` default; non-loopback refused | `OllamaClient.__init__` |

No wildcard CORS policies; methods/headers restricted to what the v1 API uses.

## 3. Run Modes

### 3.1 Browser development (verified end-to-end path)

```powershell
# Terminal 1 — backend (auto-starts collector + scheduler via lifespan)
cd backend
pip install -e .
uvicorn app.main:app --reload

# Terminal 2 — frontend with API proxy
cd frontend
npm install
npm run dev          # http://127.0.0.1:5173
```

Smoke check: `GET http://127.0.0.1:8000/health` returns `{"status": "healthy"}`;
the Dashboard loads once onboarding completes and events accumulate.

### 3.2 Desktop development (Tauri)

Config lives in `frontend/src-tauri/tauri.conf.json`:
`beforeDevCommand: npm run dev`, `devUrl: http://127.0.0.1:5173`,
`beforeBuildCommand: npm run build`, `frontendDist: ../dist`.

**Status:** the Rust crate (`Cargo.toml`, `build.rs`, `src/main.rs`, `src/lib.rs`)
is scaffolded and `cargo check` passes (Rust 1.98 / tauri 2.11). A placeholder
app icon lives at `src-tauri/icons/icon.ico`. The interactive window launch
(`npm run tauri dev`) is wired via the frontend `tauri` script but has not been
manually verified yet; browser mode above remains the supported day-to-day path.
The backend still must be started separately — it does not launch from the
Tauri config today.

### 3.3 Packaged desktop build

Verified headless on 2026-08-24: `npm run tauri -- build` runs the full chain —
`tsc && vite build` → `../dist` embedded into the binary, cargo release compile
(`target/release/nexus.exe`), then bundling produced both Windows installers:
`bundle/msi/Nexus_0.1.0_x64_en-US.msi` (WiX) and
`bundle/nsis/Nexus_0.1.0_x64-setup.exe` (NSIS). Installing/launching those
installers still needs a GUI session. A packaged renderer loads from `file://`,
producing `Origin: null` — already an allowed CORS origin in `app/main.py`.
The backend must be launched separately (or bundled as a sidecar process);
it does not start automatically from the Tauri config today.

## 4. Background Services (lifespan-managed)

`app/main.py::lifespan` starts and cancels both loops:

1. `run_collection_loop()` — polls every 1 s; transient OS errors skip a cycle instead of
   crashing collection.
2. `RecommendationScheduler().schedule_daily()` — 24 h cadence; generates recommendations only
   after `observation_period_complete()` (onboarding done + `observation_days` elapsed;
   bounds clamped to 7–30 days per Master Architecture).

## 5. Data Stores and Environment

| Concern | Default | Override |
| --- | --- | --- |
| SQLite database | `backend/data/nexus.db` (created by `init_db()`) | `NEXUS_DB_PATH` |
| AI enabled | `False` | `NEXUS_AI_ENABLED` |
| AI endpoint | `http://127.0.0.1:11434` (non-loopback refused) | `NEXUS_AI_ENDPOINT` |
| AI model | `llama3` | `NEXUS_AI_MODEL` |
| Max tokens / temperature | `2048` / `0.3` | `NEXUS_AI_MAX_TOKENS` / `NEXUS_AI_TEMPERATURE` |

Every LLM interaction appends metadata-only JSONL (never prompt text) to
`backend/logs/llm_audit.log`.

## 6. Optional Local LLM Setup (Ollama)

1. Install Ollama; start it (`ollama serve`, default port 11434).
2. Pull a model: `ollama pull llama3`.
3. Enable integration: `$env:NEXUS_AI_ENABLED = "true"` before starting the backend.
4. Verify: `GET /api/v1/analysis/ai-status` reports `{enabled: true, available: true, models: [...]}`.

With AI disabled, everything else (collection, profiles, friction, rule-based predictive
insights, knowledge graph) works unchanged.

## 7. Privacy Invariants Across Boundaries

- Backend binds loopback only; the LLM endpoint guard rejects non-loopback URLs.
- Only aggregate behavior summaries reach the LLM (no URL/title/path keys, asserted in tests).
- System prompt enforces recommendation-only output; violations are auditable via
  `logs/llm_audit.log`.
- Raw personal content is never persisted — only metadata and behavioral aggregates.

## 8. Verification Checklist

```powershell
# Backend suite (from backend/)
.venv\Scripts\python.exe -m pytest -q --cov=app

# Frontend suites (from frontend/)
npx vitest run
npx tsc --noEmit
npm run build
```

End-to-end smoke: complete onboarding → let the collector record activity → confirm
Dashboard sections populate → trigger insight generation (dev endpoint) → verify feedback
round-trip on a recommendation.
