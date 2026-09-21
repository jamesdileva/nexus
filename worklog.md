# Nexus Worklog

Running record of bug investigations and fixes. Newest entries first.
(AGENTS.md remains the operating contract; this file is the history.)

## 2026-09-21 — Insight clarity round: sections, dedupe, migration + rebuild (UNCOMMITTED — verify in-app first)

From live-app feedback (Generate insights worked, 5 rows stored) plus a
read-only DB investigation (queries below):
- Live DB showed: 11 identical `Build a Daily Startup Automator` rows +
  3 identical `Batch tasks…` rows created within milliseconds by ONE
  generate pass (per-signal drafts, no within-run guard); insight exact
  dupes all predated the title-dedupe build; near-dupe families
  (`Frequent Context Switches/Switching`, `High Context Switching`,
  `Excessive App Switching`, …) confirmed as model behavior, not row
  duplication; active profile held 21 friction signals (14
  repeated_actions + 5 excessive_switching + …).
- Fix: `OpportunityEngineService` collapses same-title drafts post-ranking
  (keeps best); new `init_db` migration deletes newer exact-dupe rows,
  keeping earliest per (user_id, title), touching only `status='new'`
  rows with no linked feedback (accepted/dismissed/rated always survive).
  Dry-run on a DB copy, then live: 11→1 (+accepted kept), 3→1, insights
  zero exact dupes, feedback intact (2 rows).
- Insights page drops tabs for own `CollapsibleSection`s: Behavior
  snapshot, Friction signals (grouped by type with counts/severity,
  expandable contexts), AI insights (strict non-predictive), Predictive
  insights; action row permanently above; NEW badges (≤24h); zero-new
  runs report instead of silence.
- Also fixed along the way: two `test_ai_analyzer` time bombs (fixed
  2026-08-21 ANCHOR aged out of the 30-day summary window on 2026-09-21)
  — fixtures now take `recent=True` for window-dependent assertions.
- Rebuild (backend changed → sidecar `AD7347E7…` 20,639,793 B supersedes
  `BB9A75CA…`): vite `index-DpLX3kim.js`, MSI `ADD55E61…` (23,236,608 B),
  NSIS `99A40467…` (22,377,973 B); custody dist==staged==target/release==
  MSI-embedded; direct-exe verified zero-env on live DB (migration counts
  confirmed live, window, 0 leftovers, port freed).
- Verification: pytest 374 passed, vitest 65 files/339 passed, tsc clean.

### Read-only duplicate-investigation queries (sqlite3, live DB safe)

SELECT title, predictive, COUNT(*), MIN(created_at), MAX(created_at)
FROM insights GROUP BY title, predictive ORDER BY COUNT(*) DESC;
SELECT title, status, COUNT(*) FROM recommendations
GROUP BY title, status ORDER BY COUNT(*) DESC;
SELECT title, COUNT(*) c FROM insights GROUP BY title HAVING c > 1;
SELECT COUNT(*) FROM feedback;  -- must stay constant across migrations

## 2026-09-15 — Insight clarity round: tabs, dedupe, persistence, graph + rebuild (UNCOMMITTED — verify in-app first)

From live-app feedback on the AI-unblock build (Generate insights worked,
5 insights stored):
1. Fresh vs cheap insights indistinguishable + tab switches "cleared" the
   panels. Fix: action row (build profile, both generates, all result
   messages) lifted permanently above the tablist; strict split —
   Historical shows non-predictive only, Predictive shows predictions only;
   NEW badge (≤24h) on cards; result lines name their tab; zero-new runs
   report instead of silence ("already stored" / "no strong daily
   patterns").
2. Duplicates, two sources confirmed: (a) AI service had no cross-run
   guard (predictions/recommendations already skip stored titles) — added
   normalized-title skip + within-run collapse; (b) content repetition is
   model behavior, mitigated by (a), semantic dedupe deferred. Re-running
   on unchanged data now stores nothing and reports 0 new.
3. Dashboard sections persist open/closed in `localStorage`
   (`nexus-dashboard-sections`), best-effort like the theme; corrupt data
   falls back to open.
4. Knowledge graph: labels alternate above/below by hemisphere, truncated
   to 24 chars (full text in tooltip), top-12 by weight with overflow
   note, canvas 480×340. Ring look kept; grouped-rings redesign deferred.
- Rebuild (backend changed → sidecar `BB9A75CA…` 20,638,131 B supersedes
  `3F990A18…`): vite `index-D5m7F1YX.js`, MSI `6A40F0AC…` (23,236,608 B),
  NSIS `6751079E…` (22,374,760 B); custody dist==staged==target/release==
  MSI-embedded. Direct-exe verified zero-env on live DB (Day 2 of 7,
  12,463 events, window, tier-2, health, 0 leftovers, port freed).
- Verification: pytest 369 passed cov 97% (one unrelated collector timing
  flake passed on re-run), vitest 64 files/338 passed, tsc clean.

## 2026-09-15 — Nav color, insights timeout, predictive copy, collapsible dashboard + rebuild (UNCOMMITTED — verify in-app first)

Follow-up to the AI-unblock change, from live-app feedback:
1. Nav links rendered browser-default purple once visited — no `:visited`
   rule anywhere. Fixed in `index.css` (theme tokens only, no hex) and
   `app.tsx` now uses `NavLink`, so the current page is underlined.
2. "Generate insights" could never succeed: every axios client pins
   `timeout: 5000`, but local CPU inference takes 60–160s (measured). The
   client aborted at 5s while the server kept working — hence the exact
   fallback copy reported. Fix: per-endpoint budgets (`generateInsights`
   600s, predictions/recommendations/profile-build 60s) + a timeout-specific
   message ("takes several minutes on CPU — leave the app open") instead of
   the misleading disabled-AI copy, + a duration note under the button.
3. Predictive empty state was data-blind ("run generation once a few days
   of activity" at 28 active days). Now data-aware: names the active-day
   count from onboarding status. The generate path itself was verified
   sound (rule-based, idempotent); no backend change.
4. Dashboard stacked ~7 full sections. New `CollapsibleSection` (button +
   `aria-expanded`, all open by default, no persistence) wraps each
   section; queries/load behavior unchanged.
- Rebuild (backend untouched → sidecar stays `3F990A18…`, re-proven inside
  the new MSI via `msiexec /a`): vite `index-OqBkNqOj.js`, MSI `867D70FC…`
  (23,232,512 B), NSIS `D5F4B9C5…` (22,372,459 B). Direct-exe verified
  zero-env on live DB (window, tier-2, health first poll, 0 leftovers).
- Verification: vitest 64 files/328 passed, tsc clean, backend suite
  untouched (no backend changes this round).

## 2026-09-15 — AI generation unblocked + model shootout + rebuild (UNCOMMITTED — verify in-app first)

Reported: pre-window Generate buttons failed with an Ollama-looking error
even though Ollama was running. Investigation found four stacked blockers,
none of them Ollama itself (`logs/llm_audit.log` held zero real attempts):
1. AI disabled by default AND env-only (`NEXUS_AI_ENABLED`); the packaged
   app never sees shell env → permanent 503. The Settings `ai_enabled`
   column was write-only (nothing read it) and had no UI at all.
2. Default model `llama3` is not installed (you have `llama3.1:8b`, …) →
   would 502 even when enabled. The status indicator showing this was
   mounted nowhere.
3. No behavior profile existed and no UI path built one → 409 dead end on
   both generate endpoints (recommendations need no LLM at all).
4. Socket timeout 30s while local CPU inference takes 60–160s → production
   generation could never finish on this hardware.

Fix (all in this change):
- DB-backed AI config: Settings persists `ai_enabled` + new `ai_model`;
  `NEXUS_AI_*` env still overrides per field. Fresh installs default off;
  existing rows keep their flag. `GET /settings` now returns `ai_model`.
- New `POST /api/v1/profile/build` (descriptive, never 409s); both generate
  endpoints auto-build a missing profile and retry once (still 409 only
  pre-onboarding).
- Prompt hardening: summary trims to top-8 workflows / 6-app sequences and
  demands JSON-only output (first shootout round scored 0/6 parseable
  without it; 28/28 drafts after). HTTP timeout 30s → 600s.
- Frontend: Settings "Local AI" section (enable toggle, model picker with
  installed-model suggestions + not-installed warning, live status);
  AIStatusIndicator mounted on Settings + Insights; Build/refresh profile
  buttons on Insights + Recommendations; server `detail` text surfaced on
  failures instead of generic copy.
- Model shootout (`backend/scripts/compare_insight_models.py`, live-DB copy
  only): `qwen2.5:7b-instruct` beat `llama3.1:8b` — blind vote 2–1 plus more
  evidence-grounded drafts (8 vs 6) and lower latency. Full transcript:
  `docs/evidence/model-compare-20260915-qwen-vs-llama.md`. Default model is
  now `qwen2.5:7b-instruct` (code + Impl Guide §10).
- Rebuild @ this change: sidecar `3F990A18…` (20,637,438 B, supersedes
  `95E1D711…`); MSI `2B287385…` (23,232,512 B) + NSIS `3043BB9B…`
  (22,374,042 B) supersede `02A56733…`/`B6A02817…`; custody dist == staged
  == target/release == MSI-embedded (`msiexec /a` proof). Direct-exe
  verified zero-env on the live DB: Nexus window, tier-2 parentage,
  `/health` first poll, `ai-status` enabled+available with the installed
  model list, 12k events / Day 1 of 7, graceful close with 0 leftovers.
  Live DB untouched by the build (migration adds `ai_model` in place).
- Live-DB note: onboarding completes 2026-09-14, observation Day 1 of 7.

Verification: pytest 367 passed cov 97%, vitest 62 files/318 passed, tsc
clean. Awaiting human in-app verification before commit+push.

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
