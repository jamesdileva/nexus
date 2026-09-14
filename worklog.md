# Nexus Worklog

Running record of bug investigations and fixes. Newest entries first.
(AGENTS.md remains the operating contract; this file is the history.)

## 2026-09-14 — Full rebuild + installers ship the observation-gate fix

Rebuilt everything at HEAD `dccf601` so the shipped artifacts carry the fix:
- Sidecar rebuilt with PyInstaller 6.22.2 (note: `build_backend_exe.ps1`
  needs the venv on PATH; bare `pyinstaller` is not on a fresh shell's
  PATH). New fingerprint `95E1D711…` (20,634,994 B, ≤60MB budget),
  supersedes `D4D0A508…`.
- `npm run tauri -- build`: tsc+vite (`index-CLv81v1L.js`), stage-sidecar,
  cargo release, MSI + NSIS in one pass.
  - MSI `02A56733…` (23,228,416 B), NSIS `B6A02817…` (22,368,833 B),
    supersede the `70E81AFC…`/`C42E7F25…` pair @ `30dea29`.
  - Custody: new sidecar hash verified identical across `backend/dist` ==
    staged `binaries/` == `target/release` == MSI-embedded (`msiexec /a`
    extract + hash, temp dir removed).
- Direct-run sidecar check first (temp port 8127 + temp DB): `/health` 200
  with new `db_path`, enriched `/onboarding/status` schema, loopback-only
  bind, port + env overrides honored. (Lesson: `Invoke-WebRequest` without
  `-UseBasicParsing` fails in this non-interactive shell — the first
  "unhealthy" reading was a client artifact, server was fine.)
- `target/release/nexus.exe` verified zero-env against the LIVE user DB
  (untouched, 7,991,296 B): native `Nexus` window, tier-(2) parentage,
  `/health` healthy first poll, live API smoke (10,943 events / 28 active
  days), graceful close with 0 leftovers and port 8000 freed.
- Live-DB note: onboarding is not completed there (`observation_start` null),
  so the wall-clock has not started — completing onboarding starts it; all
  10,943 collected events are preserved and count toward the window.
- Installer-level CDP ladder not re-run (direct-exe user; mechanics
  unchanged since the GREEN `30dea29` ladder). Docs: `integration.md` §3.3
  table + §3.6 record updated.

## 2026-09-14 — Observation-gate bug: insights/recommendations appeared to reset on reload

### Reported symptom
App shows no insights/recommendations until 7/14 days of observation, which
seemed to require keeping the app open continuously — and a reload appeared
to clear progress anyway.

### Investigation findings
- `observation_start` itself is wall-clock time persisted in SQLite
  (`backend/app/db/models.py`, `backend/app/api/v1/onboarding.py`) and does
  NOT reset on reload. The perceived reset came from three defects:
  1. `RecommendationScheduler.schedule_daily()` slept a full 24h before the
     first `run_now()`, so every backend restart reset a 24h countdown even
     after the wall-clock window had elapsed. No catch-up pass, no persisted
     `last_run` (`backend/app/services/scheduling/recommendation_scheduler.py`,
     `backend/app/main.py`).
  2. `run_now()` returned `[]` when no behavior profile existed yet, and
     nothing in production ever built the profile automatically — so even a
     completed window yielded nothing until a manual generate.
  3. Every frontend empty state said "appears once the observation period
     completes", hiding the real causes: backend down, fresh DB, `DELETE
     /data`, `POST /onboarding/restart`, dev-vs-frozen DB path switch,
     UTC-midnight `today` rollover, or `observation_days` 7→30 change.

### Fix (progressive disclosure + wall-clock + manual & auto)
- Backend:
  - `schedule_daily(startup_delay_seconds=...)` runs a catch-up `run_now()`
    shortly after startup, then the 24h loop. `main.py` passes 5s; tests use
    0s. Dedupe via existing titles keeps repeats safe.
  - `run_now()` ensures a behavior profile exists (lazy import, no cycle)
    before generating; returns stored rows when the build hook already
    generated.
  - `observation_period_complete()` delegates to the onboarding single source
    of truth (`is_observation_complete()`); clock documented as wall-clock.
  - `GET /onboarding/status` now also returns `observation_start`,
    `observation_days`, `observation_elapsed_days`, `observation_complete`,
    `event_count`, `distinct_active_days` (additive; old clients unaffected).
  - `ActivityRepository.get_distinct_active_days()` added.
  - `GET /health` includes `db_path` to diagnose dev-vs-frozen DB switches.
- Frontend:
  - `Recommendations` page: observation-gate note + `Generate now` button
    (`POST /recommendations/generate`); honest empty state.
  - `Insights` page: early-preview banner + `Generate insights` button
    (`POST /analysis/generate`); predictive copy no longer blames the gate.
  - `ObservationProgress`: complete state + event/active-day detail +
    "clock runs wall-clock, safe to close" note.
  - `RecommendationPreview`, `Dashboard`: neutral copy + UTC-boundary note.
  - `useOnboardingStatus`: 60s refetch + refetch on window focus.
- Descriptive endpoints (profile/workflows/friction/insights) were already
  ungated; now documented as intentional — only prescriptive recommendation
  generation waits for the window.

### Verification
- `backend/.venv/Scripts/python.exe -m pytest -v --cov=app backend/tests`:
  358 passed, total cov 97% (scheduler module 81%).
- `cd frontend && vitest run`: 61 files / 308 tests passed.
- `npx tsc --noEmit`: clean. (ruff not installed in venv — skipped.)
- Manual E2E (in-memory TestClient): fresh status → complete → 12 events →
  reload keeps `observation_start` → backdate 30d → `run_now()` builds
  profile + creates 1 recommendation → `/health` shows `db_path`. Passed.
