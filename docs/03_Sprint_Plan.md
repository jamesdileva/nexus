# Nexus — Sprint Plan

> **Version:** 1.0
> **Status:** Draft — Pre-MVP
> **Audience:** Developers, AI coding agents
> **Related:** See `docs/01_Master_Architecture.md` for architecture and `docs/02_Implementation_Guide.md` for technical reference.

This document is the **day-to-day build guide** for Nexus. It breaks the MVP into 28 incremental sprints across 8 phases. Each sprint is self-contained and designed to be completed and verified before moving to the next.

---

## Sprint Planning Methodology

Each sprint follows this template:

| Field | Description |
|-------|-------------|
| **Objective** | What this sprint accomplishes in one sentence |
| **Inputs** | Data, files, or context needed to start |
| **Outputs** | Deliverables produced by this sprint |
| **Files Created** | New files to create |
| **Files Modified** | Existing files to change |
| **Database Changes** | Any schema changes |
| **Backend Changes** | Service, repository, or API updates |
| **Frontend Changes** | UI component, page, or hook updates |
| **API Endpoints** | New or modified endpoints |
| **Acceptance Criteria** | Specific, testable conditions |
| **Manual Testing** | Step-by-step verification checklist |
| **Definition of Done** | What "done" means for this sprint |
| **Estimated Time** | Rough developer time (AI agent) |
| **Dependencies** | Which previous sprints must be done first |

---

## Sprint Phases Overview

| Phase | Sprints | Description |
|-------|---------|-------------|
| Phase 0 | 1-4 | Foundation: project scaffolding, Tauri shell, DB schema, API scaffolding, AGENTS.md |
| Phase 1 | 5-8 | Basic Observation Engine: Activity collector, window analyzer, activity DB, today's summary |
| Phase 2 | 9-12 | Digital Profile: interest detection, usage summaries, daily/hourly reports |
| Phase 3 | 13-15 | Workflow Detection: sequence analysis, pattern detection, repeated workflows |
| Phase 4 | 16-19 | Browser Intelligence: history metadata, bookmarks, search categorization |
| Phase 5 | 20-22 | AI Analysis Engine: local LLM integration, insight generation |
| Phase 6 | 23-25 | Recommendation Engine: software opportunities, evidence, benefit estimates |
| Phase 7 | 26-27 | Feedback System: user ratings, profile improvement, dashboard polish |
| Phase 8 | 28 | Advanced Features: predictive insights, knowledge graph preview |

---

## Phase 0: Foundation (Sprints 1-4)

### Sprint 1 — Project Scaffolding

**Objective:** Set up the Python backend project structure, Tauri frontend, and configuration.

**Files Created:**
- `backend/pyproject.toml`
- `backend/app/__init__.py`
- `backend/app/main.py`
- `backend/requirements.txt`
- `.python-version`
- `frontend/package.json`
- `frontend/tsconfig.json`
- `frontend/vite.config.ts`
- `frontend/src/main.tsx`
- `frontend/src/app.tsx`
- `frontend/src-tauri/tauri.conf.ts`
- `AGENTS.md`
- `docs/01_Master_Architecture.md`
- `docs/02_Implementation_Guide.md`
- `docs/03_Sprint_Plan.md`

**Database Changes:** None.

**Backend Changes:**
- Create FastAPI app with health check endpoint
- Configure CORS middleware (localhost:5173 for frontend dev)
- Basic exception handler
- Tauri config for development server proxying

**Frontend Changes:**
- Vite + React + TypeScript project
- Tauri configuration
- Basic routing setup

**API Endpoints:**
- `GET /` — Health check (returns `{"status": "ok"}`)
- `GET /health` — Health check (returns `{"status": "healthy"}`)

**Acceptance Criteria:**
- `pyproject.toml` includes FastAPI, SQLModel, Uvicorn, pytest
- `pip install -e backend/` succeeds
- `uvicorn app.main:app --reload` starts the server
- `GET /` returns `{"status": "ok"}`
- `GET /health` returns `{"status": "healthy"}`
- Frontend dev server starts and Tauri window opens
- `AGENTS.md` created with project rules

**Manual Testing:**
1. Run `cd backend && uvicorn app.main:app --reload`
2. Open `http://127.0.0.1:8000/` → see `{"status": "ok"}`
3. Open `http://127.0.0.1:8000/docs` → see FastAPI Swagger UI
4. Run `cd frontend && npm install && npm run dev` → Vite starts on port 5173

**Definition of Done:** Backend server starts, health check endpoints respond, frontend dev server runs, project structure matches docs, AGENTS.md is present.

**Estimated Time:** 60 minutes

**Dependencies:** None.

---

### Sprint 2 — Database Setup & Schema

**Objective:** Set up SQLite connection, create all database tables, and define SQLModel models.

**Inputs:** Implementation Guide Section 1 (Database Schema).

**Outputs:** All 7 tables created and accessible via `init_db()`.

**Files Created:**
- `backend/app/db/__init__.py`
- `backend/app/db/connection.py`
- `backend/app/db/models.py`
- `backend/tests/conftest.py`

**Files Modified:**
- `backend/app/main.py` (add DB initialization on startup)
- `backend/app/__init__.py` (add create_all call)

**Database Changes:**
- Create all tables: `users`, `activity_events`, `browser_events`, `workflow_patterns`, `behavior_profiles`, `recommendations`, `feedback`
- Create all indexes

**Backend Changes:**
- Database connection singleton using SQLModel
- Model definitions for all 7 tables
- `init_db()` function to create all tables
- pytest fixture for in-memory SQLite in tests

**Frontend Changes:** None.

**API Endpoints:** None.

**Acceptance Criteria:**
- `init_db()` creates database file at configured path
- All 7 tables exist after `init_db()`
- All indexes are created
- `SQLModel.metadata.create_all(engine)` works without errors
- Test conftest provides in-memory SQLite fixture

**Manual Testing:**
1. Run a Python script that calls `init_db()`
2. Open the SQLite file in `sqlite3` or DB Browser for SQLite
3. Run `.tables` → see all 7 tables listed
4. Run `SELECT name FROM sqlite_master WHERE type='table'` → verify all tables

**Definition of Done:** All tables and indexes are created successfully via `init_db()`. Test fixtures work.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 1.

---

### Sprint 3 — Core Repositories

**Objective:** Implement repositories for activity events, behavior profiles, and recommendations with full CRUD + search.

**Inputs:** Implementation Guide Section 3 (Repositories), Sprint 2 (models).

**Outputs:** All repository classes implemented and tested.

**Files Created:**
- `backend/app/repositories/__init__.py`
- `backend/app/repositories/base.py`
- `backend/app/repositories/activity.py`
- `backend/app/repositories/behavior.py`
- `backend/app/repositories/recommendations.py`
- `backend/app/repositories/feedback.py`

**Files Modified:**
- `backend/app/db/models.py` (import models into `__all__`)

**Database Changes:** None (tables already exist from Sprint 2).

**Backend Changes:**
- `ActivityRepository`: create_event, bulk_create, get_today_summary, get_history, get_app_breakdown, get_events_for_analysis, get_count
- `BehaviorRepository`: save_profile, get_latest_profile, save_workflow, get_workflows, upsert_workflow, purge_workflows_not_in
- `RecommendationRepository`: create, get_multi, get, update_status, get_new_count
- `FeedbackRepository`: create, get_for_recommendation, get_rating_summary
- Base repository with common session management

**Frontend Changes:** None.

**API Endpoints:** None.

**Acceptance Criteria:**
- All repository methods return correct pydantic models
- `get_today_summary()` correctly aggregates activity by application
- `get_history()` returns daily and hourly breakdowns
- `get_events_for_analysis()` returns events in timestamp order
- All methods handle empty results gracefully (return empty lists, not errors)

**Manual Testing:**
1. Run pytest on repository tests
2. In a REPL, create an activity event and verify it persists
3. Create multiple events and call `get_today_summary()` → verify correct aggregation
4. Create a behavior profile and fetch with `get_latest_profile()`

**Definition of Done:** All repository tests pass, CRUD operations verified manually.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 2.

---

### Sprint 4 — API CRUD Layer

**Objective:** Implement FastAPI API endpoints for activity events, behavior profiles, and recommendations.

**Inputs:** Implementation Guide Section 2 (API Endpoints), Sprint 3 (repositories).

**Outputs:** All MVP API endpoints functional and tested via Swagger UI.

**Files Created:**
- `backend/app/api/__init__.py`
- `backend/app/api/v1/__init__.py`
- `backend/app/api/v1/activity.py`
- `backend/app/api/v1/behavior.py`
- `backend/app/api/v1/recommendations.py`
- `backend/app/api/v1/feedback.py`
- `backend/app/api/v1/export.py`
- `backend/app/api/v1/onboarding.py`

**Files Modified:**
- `backend/app/main.py` (include routers)
- `backend/app/schemas/activity.py`
- `backend/app/schemas/behavior.py`
- `backend/app/schemas/recommendations.py`

**Database Changes:** None.

**Backend Changes:**
- FastAPI routers for activity, behavior, recommendations, feedback, export, onboarding
- Dependency injection for database session
- Pydantic schemas for request/response validation
- Error handling (404 for non-existent IDs, 400 for validation errors)

**Frontend Changes:** None.

**API Endpoints:**
- `GET /api/v1/onboarding/status` — Check onboarding status
- `POST /api/v1/onboarding/complete` — Complete onboarding
- `POST /api/v1/activity/events/` — Submit batch of activity events
- `GET /api/v1/activity/today` — Today's activity summary
- `GET /api/v1/activity/history?days=7` — Activity history
- `GET /api/v1/activity/app-breakdown?days=7` — App breakdown
- `GET /api/v1/profile` — Current behavior profile
- `GET /api/v1/profile/workflows` — Detected workflows
- `GET /api/v1/profile/friction` — Friction points
- `GET /api/v1/recommendations` — List recommendations
- `GET /api/v1/recommendations/{id}` — Get single recommendation
- `PUT /api/v1/recommendations/{id}/status` — Update status
- `POST /api/v1/feedback/` — Submit feedback
- `POST /api/v1/export` — Export all data
- `DELETE /api/v1/data` — Delete all data
- `GET /api/v1/settings` — Get settings
- `PUT /api/v1/settings` — Update settings

**Acceptance Criteria:**
- All endpoints return correct HTTP status codes
- Request/response bodies match schemas
- Error responses are structured (not raw exceptions)
- Swagger UI shows all endpoints with schemas

**Manual Testing:**
1. Start server
2. Use Swagger UI or curl to test each endpoint
3. Verify 404 for non-existent IDs
4. Verify 200 for valid requests

**Definition of Done:** All API endpoints tested via Swagger UI, responses match schemas, error handling works.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 3.

---

### Sprint 5 — Backend Tests

**Objective:** Set up pytest framework and write tests for repositories and API endpoints.

**Files Created:**
- `backend/tests/test_repositories.py`
- `backend/tests/test_api.py`
- `backend/tests/test_models.py`

**Files Modified:**
- `backend/pyproject.toml` (add pytest config)

**Database Changes:** None (use in-memory SQLite for tests).

**Backend Changes:**
- pytest fixtures for database (in-memory SQLite)
- Factory functions for test data
- Tests for repository CRUD operations
- Tests for API endpoints (using TestClient)

**Frontend Changes:** None.

**API Endpoints:** N/A (testing existing endpoints).

**Acceptance Criteria:**
- `pytest` runs with 0 failures
- Repository tests cover create, get, update, delete, search
- API tests cover 200/404 responses for all endpoints
- Test coverage >= 80% for repositories and API

**Manual Testing:**
1. Run `cd backend && pytest -v`
2. Verify all tests pass
3. Run `pytest --cov=app` and verify coverage

**Definition of Done:** All backend tests pass, coverage >= 80% for repositories and API.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 4.

---

## Phase 1: Basic Observation Engine (Sprints 6-8)

### Sprint 6 — Application Monitor Collector

**Objective:** Implement the application monitor that tracks active application, duration, and time patterns.

**Inputs:** Implementation Guide Section 8.1 (Application Monitor), Sprint 2 (DB models).

**Outputs:** Background collection service that polls active application every 1 second and stores events.

**Files Created:**
- `backend/app/services/collector/__init__.py`
- `backend/app/services/collector/application_monitor.py`
- `backend/app/services/collector/window_analyzer.py`
- `backend/tests/test_collectors.py`

**Files Modified:**
- `backend/app/main.py` (start background task on startup)

**Database Changes:** None (uses existing tables).

**Backend Changes:**
- `ApplicationMonitor` class with:
  - `poll()` — called every 1 second, checks active window/process
  - `_get_active_application()` — returns process name using psutil
  - `_get_active_window_title()` — returns window title using pywin32
  - `_record_app_switch()` — records duration of previous app, start of new app
- `WindowAnalyzer` class with:
  - `analyze()` — captures current window title and detects context switches
  - `_get_active_window_title()` — uses win32gui.GetForegroundWindow
- Background task scheduler that runs collection at 1s intervals
- Session detection: gaps > 30 min split sessions

**Frontend Changes:** None.

**API Endpoints:**
- `POST /api/v1/activity/events/` — Submit events (consumed by the collector)

**Acceptance Criteria:**
- `poll()` correctly detects the active application
- App switches are recorded with correct duration
- Window titles are captured
- Events are stored in `activity_events` table with correct timestamps
- Collection runs in background without blocking the API

**Manual Testing:**
1. Start the backend server
2. Switch between 2-3 applications (VS Code, Chrome, Explorer)
3. Wait 5 seconds
4. Query `GET /api/v1/activity/today` → verify events are recorded
5. Verify durations are correct

**Definition of Done:** Application monitor correctly tracks apps, window analyzer captures titles, events stored in DB, all collector tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 2, Sprint 3.

---

### Sprint 7 — Today's Summary & History API

**Objective:** Implement backend aggregation for today's activity summary and historical data.

**Inputs:** Implementation Guide Section 3.1 (ActivityRepository), Sprint 4 (API endpoints).

**Outputs:** Functional today/hourly/app-breakdown API endpoints with real data.

**Files Created:**
- `backend/app/services/processing/aggregator.py`
- `backend/app/services/processing/__init__.py`
- `backend/tests/test_processing.py`

**Files Modified:**
- `backend/app/repositories/activity.py` (add aggregation methods)
- `backend/app/api/v1/activity.py` (wire up endpoints)

**Database Changes:** None.

**Backend Changes:**
- `ProcessingService` class:
  - `get_today_summary(user_id)` — aggregates today's events by application
  - `get_history(user_id, days)` — daily + hourly patterns
  - `get_app_breakdown(user_id, days)` — time by application with categories
  - `detect_sessions(events)` — groups events into sessions (>30 min gaps)
- Repository methods for aggregation queries
- Category mapping for applications (e.g., code.exe → Development)

**Frontend Changes:** None.

**API Endpoints:**
- `GET /api/v1/activity/today` (enhanced)
- `GET /api/v1/activity/history?days=7`
- `GET /api/v1/activity/app-breakdown?days=7`

**Acceptance Criteria:**
- `get_today_summary()` returns correct app time breakdown
- `get_history()` returns daily totals and hourly patterns
- `get_app_breakdown()` returns apps with categories and percentages
- `detect_sessions()` correctly splits sessions at 30-min gaps
- All endpoints return correctly structured JSON

**Manual Testing:**
1. Start backend + app monitor (Sprint 6)
2. Use the computer for 2+ minutes with app switches
3. Call `GET /api/v1/activity/today` → verify summary
4. Call `GET /api/v1/activity/app-breakdown?days=1` → verify breakdown
5. Call `GET /api/v1/activity/history?days=7` → verify daily/hourly data

**Definition of Done:** Today's summary, history, and app breakdown all return correct aggregated data. Tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 6, Sprint 3.

---

### Sprint 8 — Basic Observation Dashboard (Frontend)

**Objective:** Create the frontend for today's activity summary, time usage chart, and app breakdown.

**Inputs:** Sprint 7 (API endpoints), Sprint 1 (frontend scaffold).

**Outputs:** Functional observation dashboard showing real activity data.

**Files Created:**
- `frontend/src/pages/Dashboard.tsx`
- `frontend/src/pages/ActivityOverview.tsx`
- `frontend/src/components/TimeUsageChart.tsx`
- `frontend/src/components/AppBreakdown.tsx`
- `frontend/src/api/activity.ts`
- `frontend/src/hooks/useActivity.ts`
- `frontend/src/contexts/ActivityContext.tsx`

**Files Modified:**
- `frontend/src/routes/index.tsx` (add routes)
- `frontend/src/app.tsx` (wrap in providers)

**Database Changes:** None.

**Backend Changes:** None.

**Frontend Changes:**
- `Dashboard` page: quick stats (total time today, top app), recommendation preview
- `ActivityOverview` page: full activity data, time usage chart, app breakdown table
- `TimeUsageChart`: bar chart of time by application (using Chart.js or lightweight chart lib)
- `AppBreakdown`: table with app name, category, time, percentage
- API client for activity endpoints
- `ActivityContext` for shared activity state
- `useActivity` hook for data fetching with loading states

**API Endpoints:**
- `GET /api/v1/activity/today` (consumed)
- `GET /api/v1/activity/history?days=7` (consumed)
- `GET /api/v1/activity/app-breakdown?days=7` (consumed)

**Acceptance Criteria:**
- Dashboard loads and shows today's activity summary
- ActivityOverview displays time usage chart and app breakdown table
- Data refreshes when backend data changes
- Loading states are displayed during fetch
- Error handling works when backend is down

**Manual Testing:**
1. Start backend with activity collection running
2. Use the computer for 1+ minutes
3. Start frontend
4. Navigate to Dashboard → verify today's summary
5. Navigate to ActivityOverview → verify chart and breakdown

**Definition of Done:** Frontend dashboard displays real activity data, all components render correctly, hooks/contexts work.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 7, Sprint 1, Sprint 4 (API).

---

## Phase 2: Digital Profile (Sprints 9-12)

### Sprint 9 — Interest Detection & Digital Profile

**Objective:** Implement the behavior engine that detects user interests and builds a digital profile from activity data.

**Inputs:** Implementation Guide Section 9 (Behavior Analysis), Sprint 7 (aggregation), Sprint 3 (repositories).

**Outputs:** BehaviorEngineService that produces a BehaviorProfile with interests, workflows, and friction points.

**Files Created:**
- `backend/app/services/analysis/__init__.py`
- `backend/app/services/analysis/behavior_engine.py`
- `backend/app/services/analysis/pattern_detector.py`
- `backend/app/services/analysis/friction_detector.py`
- `backend/app/data/app_categories.json`
- `backend/tests/test_analysis.py`

**Files Modified:**
- `backend/app/repositories/activity.py` (add get_events_for_analysis)
- `backend/app/repositories/behavior.py` (add profile save/load)

**Database Changes:** None.

**Backend Changes:**
- `BehaviorEngineService` class:
  - `build_profile(user_id)` — builds or rebuilds the user's behavior profile
  - `_detect_interests(events)` — categorizes apps/websites into interest categories
  - `_detect_friction(events)` — identifies friction signals
  - `_calculate_friction_score(pain_points)` — aggregates into 0.0–1.0 score
- `PatternDetector` class (stub — full implementation in Phase 3):
  - `detect_workflows(events)` — returns empty list for now
- `FrictionDetector` class:
  - Detects excessive_switching, repeated_actions, manual_process, abandoned_tabs
  - Each signal has: type, severity, count, context, threshold
- `app_categories.json` — mapping of process names and domains to categories

**Frontend Changes:** None.

**API Endpoints:**
- `GET /api/v1/profile` — returns current behavior profile

**Acceptance Criteria:**
- `build_profile()` returns a BehaviorProfile with interests and friction points
- `_detect_interests()` correctly categorizes apps (VS Code → Development, banking sites → Finance)
- `FrictionDetector` correctly identifies excessive switching (>10 switches/hour)
- `FrictionDetector` detects repeated actions (same app sequence >5/day)
- Profile is saved to database
- `GET /api/v1/profile` returns the profile

**Manual Testing:**
1. Feed sample activity events into the database
2. Call `build_profile()`
3. Verify interests are detected correctly
4. Verify friction points are identified
5. Check the API endpoint returns the profile

**Definition of Done:** Behavior engine correctly detects interests and friction from activity data, profile is saved and retrievable.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 7, Sprint 3.

---

### Sprint 10 — Profile API & Frontend Display

**Objective:** Expose the behavior profile via API and create frontend pages to display it.

**Inputs:** Sprint 9 (behavior engine), Sprint 8 (frontend scaffold).

**Outputs:** Profile and friction API endpoints, frontend profile page.

**Files Created:**
- `frontend/src/pages/Insights.tsx`
- `frontend/src/components/FricationPoint.tsx`
- `frontend/src/components/InterestTag.tsx`
- `frontend/src/api/behavior.ts`
- `frontend/src/hooks/useBehavior.ts`
- `frontend/src/contexts/BehaviorContext.tsx`

**Files Modified:**
- `backend/app/api/v1/behavior.py` (add profile, workflows, friction endpoints)
- `frontend/src/routes/index.tsx` (add /insights route)
- `frontend/src/app.tsx` (add BehaviorContext provider)

**Database Changes:** None.

**Backend Changes:**
- `GET /api/v1/profile` — returns full behavior profile (interests, friction_score)
- `GET /api/v1/profile/workflows` — returns detected workflows (empty for now, until Sprint 13)
- `GET /api/v1/profile/friction` — returns friction points

**Frontend Changes:**
- `Insights` page: displays interests as tags, friction points with severity, profile summary
- `FrictionPoint` component: severity badge, context, description
- `InterestTag` component: colored tag with interest name
- API client for behavior endpoints
- `BehaviorContext` for shared state
- `useBehavior` hook for data fetching

**API Endpoints:**
- `GET /api/v1/profile` (enhanced)
- `GET /api/v1/profile/workflows` (stub)
- `GET /api/v1/profile/friction`

**Acceptance Criteria:**
- Profile API returns interests and friction score
- Friction endpoint returns all detected friction points with severity
- Insights page renders interests as tags and friction points with severity badges
- Data loads with proper loading states
- Errors are handled gracefully

**Manual Testing:**
1. Start backend, run behavior engine on sample data
2. Start frontend
3. Navigate to Insights → verify interests and friction points display
4. Verify severity badges show correctly (low/medium/high)

**Definition of Done:** Profile is visible in the frontend, all behavior data displays correctly, components render properly.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 9, Sprint 8.

---

### Sprint 11 — Daily Reports & Usage Summaries

**Objective:** Implement daily and weekly usage report generation from activity data.

**Inputs:** Sprint 7 (aggregation), Implementation Guide Section 9.

**Outputs:** Daily report generation logic and API.

**Files Created:**
- `backend/app/services/reporting/daily_report.py`
- `backend/app/services/reporting/__init__.py`
- `backend/tests/test_reporting.py`

**Files Modified:**
- `backend/app/repositories/activity.py` (add date-range aggregation)
- `backend/app/api/v1/activity.py` (add report endpoints)

**Database Changes:** None.

**Backend Changes:**
- `DailyReportService` class:
  - `generate_daily_report(user_id, date)` — produces a summary for a single day
  - `generate_weekly_report(user_id, start_date)` — aggregates 7 days
  - Report includes: total time, top apps, session count, peak hours, app switches
- Repository method: `get_events_by_date_range(user_id, start, end)`
- Scheduled task: daily report generation at midnight

**Frontend Changes:**
- `frontend/src/components/DailyReportCard.tsx`
- Modify `Dashboard.tsx` to show daily report summary

**API Endpoints:**
- `GET /api/v1/activity/report?date=2024-01-15`
- `GET /api/v1/activity/weekly?start=2024-01-08`

**Acceptance Criteria:**
- Daily report includes total time, top 5 apps, session count, peak hours
- Weekly report aggregates correctly from daily data
- App switch count is accurate
- Reports are cached in the database
- API endpoints return correctly structured JSON

**Manual Testing:**
1. Feed multiple days of sample data
2. Call `generate_daily_report()` for each day
3. Verify report contents
4. Call `generate_weekly_report()` → verify aggregation
5. Check API endpoints return correct report data

**Definition of Done:** Daily and weekly reports generate correctly, all report tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 7, Sprint 3.

---

### Sprint 12 — Onboarding Flow & Permission Gate

**Objective:** Implement the onboarding flow with permission gates and observation period setup.

**Inputs:** Implementation Guide Section 12, Master Architecture §18.

**Outputs:** Functional onboarding flow with permission management.

**Files Created:**
- `frontend/src/pages/Onboarding.tsx`
- `frontend/src/components/PermissionGate.tsx`
- `frontend/src/components/ObservationProgress.tsx`
- `frontend/src/api/onboarding.ts`
- `frontend/src/api/settings.ts`

**Files Modified:**
- `backend/app/api/v1/onboarding.py`
- `backend/app/api/v1/settings.py` (add)
- `backend/app/main.py` (include routers)
- `frontend/src/routes/index.tsx` (add /onboarding route)

**Database Changes:**
- Add `permissions` column to `users` table (JSON)

**Backend Changes:**
- `POST /api/v1/onboarding/complete` — marks onboarding done, sets observation_start
- `GET /api/v1/onboarding/status` — returns onboarding_complete + observation_days_remaining
- `GET /api/v1/settings` — returns permissions, observation_days, ai_enabled
- `PUT /api/v1/settings` — updates permissions and settings

**Frontend Changes:**
- `Onboarding` page: welcome screen, permission toggles, observation period selector
- `PermissionGate` component: wraps content requiring a specific permission
- `ObservationProgress` component: progress bar showing observation days remaining
- Settings context/hook for managing permissions

**API Endpoints:**
- `GET /api/v1/onboarding/status` (consumed)
- `POST /api/v1/onboarding/complete` (consumed)
- `GET /api/v1/settings` (consumed)
- `PUT /api/v1/settings` (consumed)

**Acceptance Criteria:**
- Onboarding page shows welcome + permission toggles
- User can select permissions (applications, browser, files)
- Observation period selector (7/14/30 days)
- `Onboarding` complete sets observation_start in database
- `PermissionGate` hides content when permission not granted
- `ObservationProgress` shows correct days remaining
- Settings persist across API calls

**Manual Testing:**
1. Start fresh backend (no user data)
2. Navigate to /onboarding in frontend
3. Select permissions, set observation period to 7 days
4. Click "Complete" → verify onboarding_complete=true
5. Navigate to Dashboard → verify ObservationProgress shows 7 days remaining

**Definition of Done:** Onboarding flow is complete, permissions work, observation period configured, all onboarding tests pass.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 9, Sprint 8.

---

## Phase 3: Workflow Detection (Sprints 13-15)

### Sprint 13 — Pattern Detector

**Objective:** Implement the sequential pattern detection algorithm that identifies repeated app sequences.

**Inputs:** Implementation Guide Section 9.2 (Workflow Detection Algorithm), Sprint 9 (behavior stub).

**Outputs:** PatternDetector that correctly identifies repeated app sequences from activity events.

**Files Created:**
- `backend/app/services/analysis/pattern_detector.py` (full implementation)
- `backend/tests/test_pattern_detector.py`

**Files Modified:**
- `backend/app/services/analysis/behavior_engine.py` (integrate PatternDetector)
- `backend/app/repositories/activity.py` (add get_app_sequence method)

**Database Changes:** None.

**Backend Changes:**
- `PatternDetector` class:
  - `detect_workflows(events)` — extracts app sequences, finds frequent patterns
  - `find_sequential_patterns(sequences, min_support)` — SPADE-style algorithm
  - `calculate_consistency(patterns, sessions)` — pattern occurrences / unique sessions
  - `calculate_confidence(frequency, consistency, recency)` — composite score
- Algorithm:
  1. Extract ordered app sequences from `app_focus` events grouped by session
  2. Find frequent sequential patterns (min support = 5 occurrences)
  3. For each pattern: calculate frequency, consistency, confidence
  4. Return WorkflowPattern objects

**Frontend Changes:** None.

**API Endpoints:** None (internal service).

**Acceptance Criteria:**
- `detect_workflows()` correctly identifies the most frequent app sequence
- Consistency is calculated as pattern occurrences / unique sessions
- Confidence is between 0.0 and 1.0
- Minimum support threshold filters out rare patterns
- Empty event list returns empty list (no crash)
- Patterns with 2+ apps are detected (not just single-app frequency)

**Manual Testing:**
1. Create sample events with a known 3-app sequence repeated 8 times
2. Create a different 3-app sequence repeated 2 times
3. Run `detect_workflows()` → verify the frequent pattern is detected
4. Verify consistency = 8/8 = 1.0
5. Verify the rare pattern is filtered (below min_support)

**Definition of Done:** PatternDetector correctly identifies frequent sequential patterns, tests pass with >= 80% coverage.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 9, Sprint 7.

---

### Sprint 14 — Workflow Detection API & Frontend

**Objective:** Wire up workflow detection to the profile and create frontend display.

**Inputs:** Sprint 13 (pattern detector), Sprint 10 (profile API/frontend).

**Outputs:** Workflow patterns visible in the frontend.

**Files Created:**
- `frontend/src/pages/Workflows.tsx`
- `frontend/src/components/WorkflowCard.tsx`
- `frontend/src/components/WorkflowTimeline.tsx`

**Files Modified:**
- `backend/app/services/analysis/behavior_engine.py` (call PatternDetector from build_profile)
- `backend/app/api/v1/behavior.py` (enhance GET /profile/workflows)
- `frontend/src/routes/index.tsx` (add /workflows route)

**Database Changes:** None.

**Backend Changes:**
- `build_profile()` now calls `PatternDetector.detect_workflows()` and saves results
- `GET /api/v1/profile/workflows` returns list of WorkflowPattern objects with full detail

**Frontend Changes:**
- `Workflows` page: list of detected workflows with frequency, consistency, confidence
- `WorkflowCard` component: shows sequence (app icons), frequency, consistency bar, confidence badge
- `WorkflowTimeline` component: visual timeline of the workflow sequence
- Update `Insights` page to show workflow summary

**API Endpoints:**
- `GET /api/v1/profile/workflows` (enhanced)

**Acceptance Criteria:**
- Backend detects and saves workflows during profile build
- API returns full workflow details (sequence, frequency, consistency, confidence)
- Frontend Workflows page displays detected patterns
- WorkflowCard shows sequence as app icons or names
- Consistency is displayed as a bar (0%–100%)
- Confidence badge shows correct color (green ≥ 0.8, yellow ≥ 0.6, gray < 0.6)

**Manual Testing:**
1. Start backend with sample activity data
2. Run behavior profile build → verify workflows detected
3. Start frontend → navigate to Workflows page
4. Verify workflow cards display correctly
5. Click a card → verify timeline shows the sequence

**Definition of Done:** Workflows are detected, saved, and displayed in the frontend. All workflow tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 13, Sprint 10.

---

### Sprint 15 — Friction Detection Enhancement & Dashboard Integration

**Objective:** Enhance friction detection with more signal types and integrate into the dashboard.

**Inputs:** Sprint 9 (friction detector), Sprint 13 (pattern detector), Sprint 14 (frontend).

**Outputs:** Rich friction signals visible in the dashboard with severity indicators.

**Files Created:**
- `backend/app/services/analysis/friction_detector.py` (enhanced)
- `frontend/src/components/FrictionDashboard.tsx`
- `frontend/src/components/FrictionHeatmap.tsx`

**Files Modified:**
- `backend/app/services/analysis/behavior_engine.py` (enhance friction detection)
- `frontend/src/pages/Dashboard.tsx` (add friction panel)
- `frontend/src/pages/Insights.tsx` (enhance friction display)

**Database Changes:** None.

**Backend Changes:**
- Enhanced `FrictionDetector`:
  - `detect_excessive_switching()` — >10 app switches per hour in any 1-hour window
  - `detect_repeated_actions()` — same app sequence >5 times per day
  - `detect_manual_processes()` — same app opened before noon on 3+ distinct mornings
  - `detect_abandoned_tabs()` — browser tabs open >48 hours (stub for browser phase)
  - Each signal: type, severity (low/medium/high), count, context, threshold, recommendation_hint
  - `calculate_friction_score()` — weighted sum of all signals

**Frontend Changes:**
- `FrictionDashboard` component: summary of friction score, top friction points
- `FrictionHeatmap` component: hourly view of switching intensity
- Enhanced Dashboard page with friction panel

**API Endpoints:**
- `GET /api/v1/profile/friction` (enhanced with severity + hints)

**Acceptance Criteria:**
- FrictionDetector identifies all 4 signal types from sample data
- Severity is calculated correctly (high for >20 switches/hour, medium for 10-20, low for 5-10)
- Friction score is a weighted aggregate (0.0–1.0)
- Dashboard shows friction score with color coding
- FrictionHeatmap shows hourly switching intensity
- Each friction point has a recommendation_hint linking to opportunity templates

**Manual Testing:**
1. Create sample events with high switching activity
2. Run friction detection → verify signals with correct severity
3. Start frontend → navigate to Dashboard
4. Verify friction panel shows score and top points
5. Verify heatmap shows intensity by hour

**Definition of Done:** All friction signal types detected, severity correct, dashboard displays friction data. Tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 13, Sprint 14.

---

## Phase 4: Browser Intelligence (Sprints 16-19)

### Sprint 16 — Browser Intelligence Collector

**Objective:** Implement the browser intelligence collector that captures history metadata, bookmarks, and search categorization.

**Inputs:** Implementation Guide Section 8.3 (Browser Intelligence), Sprint 6 (collector pattern).

**Outputs:** Browser intelligence collector that reads browser profiles locally and stores metadata.

**Files Created:**
- `backend/app/services/collector/browser_collector.py`
- `backend/app/data/domain_categories.json`
- `backend/tests/test_browser_collector.py`

**Files Modified:**
- `backend/app/services/collector/__init__.py` (add browser collector)
- `backend/app/api/v1/activity.py` (add browser endpoints)
- `backend/app/repositories/activity.py` (add browser methods)

**Database Changes:** None (uses existing `browser_events` table).

**Backend Changes:**
- `BrowserCollector` class:
  - `collect_history(days)` — reads browser history from SQLite profile files
  - `collect_bookmarks()` — reads bookmark titles and URLs
  - `collect_search_queries()` — extracts search queries from URL patterns
  - `categorize_domain(url)` — maps domains to interest categories
  - `extract_search_query(url)` — extracts query from search engine URLs
- Platform: Windows only (Chrome, Edge, Firefox profile paths)
- Privacy: Never reads page content, only metadata (URL, title, timestamp, duration)

**Frontend Changes:** None.

**API Endpoints:**
- `POST /api/v1/browser/collect` — trigger manual browser collection
- `GET /api/v1/browser/domains/top?days=7&limit=10`
- `GET /api/v1/browser/bookmarks`
- `GET /api/v1/browser/search-queries?days=7`

**Acceptance Criteria:**
- BrowserCollector reads Chrome history from profile SQLite file
- Bookmarks are extracted with titles and domains
- Search queries are extracted from Google/Reddit/etc. URLs
- Domains are categorized using domain_categories.json
- Collected data stored in `browser_events` table
- API endpoints return correct data structures

**Manual Testing:**
1. Start browser, visit a few websites
2. Run `BrowserCollector.collect_history(1)`
3. Verify events stored in database
4. Call API endpoints → verify correct data returned
5. Verify search queries extracted from search engine URLs

**Definition of Done:** Browser collector reads history, bookmarks, and search queries. All browser tests pass.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 6, Sprint 2.

---

### Sprint 17 — Browser Intelligence API & Frontend

**Objective:** Expose browser intelligence data via API and display in the frontend.

**Inputs:** Sprint 16 (browser collector), Sprint 10 (frontend patterns).

**Outputs:** Browser data visible in the frontend with domain breakdown and search categories.

**Files Created:**
- `frontend/src/pages/BrowserIntelligence.tsx`
- `frontend/src/components/DomainBreakdown.tsx`
- `frontend/src/components/SearchCategoryChart.tsx`
- `frontend/src/api/browser.ts`
- `frontend/src/hooks/useBrowser.ts`
- `backend/app/repositories/browser.py`
- `backend/app/api/v1/browser.py`

**Files Modified:**
- `frontend/src/routes/index.tsx` (add /browser route)
- `frontend/src/pages/Dashboard.tsx` (add browser summary)
- `frontend/src/app.tsx` (add BrowserContext provider)
- `backend/app/main.py` (include browser router)

**Database Changes:** None.

**Backend Changes:**
- `BrowserRepository`: get_top_domains, get_bookmarks, get_search_categories
- `GET /api/v1/browser/domains/top?days=7&limit=10`
- `GET /api/v1/browser/bookmarks`
- `GET /api/v1/browser/search-queries?days=7`

**Frontend Changes:**
- `BrowserIntelligence` page: domain breakdown, search categories, bookmark list
- `DomainBreakdown` component: bar chart of top domains by visit count
- `SearchCategoryChart` component: pie chart of search categories
- `useBrowser` hook for data fetching
- `BrowserContext` for shared state

**API Endpoints:**
- `GET /api/v1/browser/domains/top` (consumed)
- `GET /api/v1/browser/bookmarks` (consumed)
- `GET /api/v1/browser/search-queries` (consumed)

**Acceptance Criteria:**
- Browser data is displayed with top domains sorted by visit count
- Search categories are shown as a pie chart
- Bookmarks are listed with clickable links
- Dashboard shows a summary of browser activity
- Data refreshes correctly

**Manual Testing:**
1. Start backend, run browser collector
2. Start frontend
3. Navigate to BrowserIntelligence → verify domain breakdown
4. Verify search categories chart
5. Verify bookmarks list
6. Check Dashboard → verify browser summary

**Definition of Done:** Browser intelligence data is collected, stored, served via API, and displayed in the frontend.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 16, Sprint 10.

---

### Sprint 18 — Interest Detection Enhancement

**Objective:** Enhance interest detection to include browser-based interests (websites, search categories).

**Inputs:** Sprint 16 (browser data), Sprint 9 (interest detection).

**Outputs:** Digital profile that includes browser-derived interests alongside application-based interests.

**Files Created:**
- `backend/tests/test_interest_detection.py`

**Files Modified:**
- `backend/app/services/analysis/behavior_engine.py` (enhance _detect_interests)
- `backend/app/data/domain_categories.json` (expand categories)
- `backend/app/api/v1/behavior.py` (enhance GET /profile)

**Database Changes:** None.

**Backend Changes:**
- `_detect_interests()` now queries both activity_events and browser_events
- Combines app-based and browser-based interests
- Weights browser interests by time spent (visit_duration)
- Domain categories: Development, Research, Finance, News, Entertainment, Social, Shopping
- Interest confidence = (time_in_category / total_time) × consistency_factor

**Frontend Changes:**
- `frontend/src/components/InterestTag.tsx` (enhanced with confidence)
- `frontend/src/pages/Insights.tsx` (show combined interests)

**API Endpoints:**
- `GET /api/v1/profile` (enhanced with browser interests)

**Acceptance Criteria:**
- Interests include both application-based and browser-based categories
- Browser interests weighted by visit duration
- Interest confidence is displayed as a percentage
- Domain categories correctly map websites to interests
- Profile combines app + browser data into a unified interest list

**Manual Testing:**
1. Collect browser data (Sprint 16)
2. Run behavior engine → verify combined interests
3. Check profile API → verify browser interests included
4. Check frontend → verify interests display with confidence

**Definition of Done:** Interest detection includes browser data, confidence scores are calculated, tests pass.

**Estimated Time:** 60 minutes

**Dependencies:** Sprint 16, Sprint 9.

---

### Sprint 19 — Browser Intelligence Data Aggregation

**Objective:** Implement daily/weekly aggregation for browser data and integrate into reports.

**Inputs:** Sprint 7 (daily reports), Sprint 16 (browser collector).

**Outputs:** Browser data included in daily and weekly reports.

**Files Created:**
- `backend/app/services/reporting/browser_report.py`
- `backend/tests/test_browser_report.py`

**Files Modified:**
- `backend/app/services/reporting/daily_report.py` (add browser section)
- `backend/app/api/v1/activity.py` (enhance report endpoints)

**Database Changes:** None.

**Backend Changes:**
- `BrowserReportService`:
  - `get_daily_browser_report(user_id, date)` — top domains, search categories, bookmark count
  - `get_weekly_browser_report(user_id, start_date)` — trend analysis
- Daily report enhanced with browser section
- Report includes: top 5 domains, search category breakdown, total browsing time

**Frontend Changes:**
- `frontend/src/components/BrowserReportCard.tsx`
- Modify `frontend/src/pages/ActivityOverview.tsx` (add browser tab)

**API Endpoints:**
- `GET /api/v1/activity/report?date=...` (enhanced with browser data)

**Acceptance Criteria:**
- Daily report includes browser summary (top domains, search categories)
- Weekly report shows browser trends
- Browser time is correctly aggregated from browser_events
- Search categories are summed across the report period

**Manual Testing:**
1. Collect browser data + activity data
2. Generate daily report → verify browser section
3. Generate weekly report → verify browser trends
4. Check frontend → verify browser report card

**Definition of Done:** Browser data aggregated into reports, all report tests pass.

**Estimated Time:** 60 minutes

**Dependencies:** Sprint 16, Sprint 11.

---

## Phase 5: AI Analysis Engine (Sprints 20-22)

### Sprint 20 — Ollama Integration & AI Config

**Objective:** Set up local LLM integration via Ollama and create the AI configuration system.

**Inputs:** Implementation Guide Section 10 (AI Pipeline), Master Architecture §15.

**Outputs:** Ollama integration that can be verified with a simple prompt.

**Files Created:**
- `backend/app/services/analysis/ai_analyzer.py`
- `backend/app/services/ai/__init__.py`
- `backend/app/services/ai/ollama_client.py`
- `backend/app/core/ai_config.py`
- `backend/tests/test_ai.py`

**Files Modified:**
- `backend/app/main.py` (add AI health check endpoint)
- `backend/app/api/v1/analysis.py` (new)

**Database Changes:** None.

**Backend Changes:**
- `OllamaClient` class:
  - `generate(prompt, system_prompt, model)` — calls Ollama HTTP API
  - `is_available()` — checks if Ollama is running
  - `get_models()` — lists available local models
- `AIConfig` pydantic model:
  - `enabled: bool`, `endpoint: str`, `model: str`, `max_tokens: int`, `temperature: float`
- `LLMAuditLogger` — logs all AI interactions to `logs/llm_audit.log`
- Default system prompt enforcing scope constraint (recommendation-only)
- API endpoint: `GET /api/v1/analysis/ai-status`

**Frontend Changes:**
- `frontend/src/components/AIStatusIndicator.tsx`

**API Endpoints:**
- `GET /api/v1/analysis/ai-status` — returns LLM connection status and available models
- `POST /api/v1/analysis/test` — test LLM with a simple prompt (dev only)

**Acceptance Criteria:**
- OllamaClient correctly detects if Ollama is running (default: http://127.0.0.1:11434)
- `generate()` returns text from the LLM
- AIConfig is configurable via environment variables
- LLMAuditLogger records all interactions
- System prompt enforces recommendation-only scope
- AI status endpoint returns correct availability

**Manual Testing:**
1. Install Ollama, pull `llama3` model
2. Start Ollama (`ollama serve`)
3. Start backend → check AI status endpoint returns available
4. Test with a simple prompt → verify response
5. Check `logs/llm_audit.log` → verify interaction logged

**Definition of Done:** Ollama integration works, AI config system in place, audit logging functional, system prompt enforces constraints.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 2, Sprint 5.

---

### Sprint 21 — Insight Generation

**Objective:** Implement the AI analysis service that generates human-readable insights from behavior summaries.

**Inputs:** Sprint 20 (Ollama integration), Sprint 9 (behavior profile), Implementation Guide Section 10.

**Outputs:** AIAnalysisService that produces insights from behavior data.

**Files Created:**
- `backend/app/services/analysis/ai_analyzer.py` (full implementation)
- `backend/tests/test_ai_analyzer.py`

**Files Modified:**
- `backend/app/api/v1/analysis.py` (add insights endpoint)

**Database Changes:**
- Add `insights` table to store generated insights

**Backend Changes:**
- `AIAnalysisService` class:
  - `generate_insights(user_id)` — builds behavior summary, sends to LLM, parses insights
  - `_build_behavior_summary(profile)` — creates JSON summary from behavior profile
  - `_build_system_prompt()` — the scope-constraining system prompt
  - `_parse_insights(response)` — parses LLM response into structured insight objects
- Behavior summary includes: top apps, detected workflows, friction signals, interests (NO raw data)
- Insights are stored in `insights` table with: title, description, category, evidence_ref, created_at
- LLMAuditLogger records each analysis request

**Frontend Changes:**
- `frontend/src/components/InsightCard.tsx`
- `frontend/src/api/analysis.ts`

**API Endpoints:**
- `GET /api/v1/analysis/insights` — get generated insights
- `POST /api/v1/analysis/generate` — trigger insight generation (admin/dev only)

**Acceptance Criteria:**
- Behavior summary is generated as structured JSON (no raw personal data)
- LLM response is parsed into structured insight objects
- Insights are stored in database with evidence references
- System prompt is correctly applied
- AI audit log records the interaction
- API endpoint returns list of insights

**Manual Testing:**
1. Run behavior engine to create a profile
2. Start Ollama
3. Call `generate_insights()` → verify insights returned
4. Check insights are stored in database
5. Check audit log → verify interaction recorded
6. Check API endpoint → verify insights returned

**Definition of Done:** AI analysis generates structured insights from behavior data, respects scope constraints, all tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 20, Sprint 9.

---

### Sprint 22 — Recommendation Template Engine

**Objective:** Implement the recommendation template engine that maps friction signals to opportunity templates.

**Inputs:** Implementation Guide Section 11 (Recommendation Engine), Sprint 15 (friction detection), Master Architecture §16.

**Outputs:** Template engine that generates structured recommendations from behavior insights.

**Files Created:**
- `backend/app/services/recommendations/opportunity_engine.py`
- `backend/app/services/recommendations/ranking_service.py`
- `backend/app/services/recommendations/templates.py`
- `backend/app/data/recommendation_templates.json`
- `backend/tests/test_recommendations.py`

**Files Modified:**
- `backend/app/api/v1/recommendations.py` (add generate endpoint)
- `backend/app/repositories/recommendations.py` (add template methods)

**Database Changes:** None.

**Backend Changes:**
- `RecommendationTemplate` pydantic model: name, friction_type, title_template, description_template, category, default_confidence, benefit_estimate_template
- `TemplateEngine` class:
  - `match_template(friction_signal)` — maps friction signal to a template
  - `render_template(template, friction_signal, profile)` — fills template with data
  - Templates stored in `recommendation_templates.json`
- `OpportunityEngineService` class:
  - `generate_recommendations(user_id)` — for each friction signal, match + render template
  - `_rank_recommendations(recs, profile)` — score by confidence, benefit, relevance
  - `_filter_existing(recs, user_id)` — don't repeat dismissed recommendations
- `RankingService`:
  - `score_recommendation(rec, profile, feedback_history)` — composite score
  - Factors: 0.4×confidence, 0.3×benefit, 0.2×relevance, 0.1×feedback

**Frontend Changes:** None.

**API Endpoints:**
- `POST /api/v1/recommendations/generate` — trigger recommendation generation (dev/admin)
- `GET /api/v1/recommendations` (enhanced with generated recommendations)

**Acceptance Criteria:**
- Template engine correctly matches friction signals to templates
- Templates render with friction-specific data (counts, app names)
- Recommendations are ranked by composite score
- Dismissed recommendations are not re-generated
- Category is correctly assigned (app_idea, automation, workflow_improvement)
- Evidence is linked to friction signals

**Manual Testing:**
1. Create friction signals in the database
2. Run `generate_recommendations()` → verify recommendations created
3. Check each recommendation has: title, description, category, evidence, confidence
4. Verify ranking is correct (high-confidence first)
5. Verify dismissed recommendations are filtered

**Definition of Done:** Template engine generates and ranks recommendations correctly, all recommendation tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 21, Sprint 15, Sprint 19 (recommendation repository).

---

## Phase 6: Recommendation Engine (Sprints 23-25)

### Sprint 23 — Recommendation Generation & API

**Objective:** Wire up recommendation generation to run automatically and expose via API.

**Inputs:** Sprint 22 (template engine), Sprint 11 (daily reports pattern).

**Outputs:** Recommendations are generated on a schedule and accessible via API.

**Files Created:**
- `backend/app/services/scheduling/recommendation_scheduler.py`
- `backend/tests/test_scheduler.py`

**Files Modified:**
- `backend/app/main.py` (start scheduler)
- `backend/app/api/v1/recommendations.py` (ensure endpoints work)
- `backend/app/services/analysis/behavior_engine.py` (call recommendation generation)

**Database Changes:** None.

**Backend Changes:**
- `RecommendationScheduler` class:
  - `schedule_daily()` — runs recommendation generation every 24 hours
  - `run_now()` — immediate generation (for testing)
  - Checks if observation period is complete before generating
- Background task: after behavior profile is built, trigger recommendation generation
- `GET /api/v1/recommendations` returns recommendations with full evidence
- `GET /api/v1/recommendations/{id}` returns full detail with evidence + similar tools

**Frontend Changes:**
- `frontend/src/components/RecommendationCard.tsx` (full implementation)
- `frontend/src/pages/Recommendations.tsx`

**API Endpoints:**
- `GET /api/v1/recommendations` (enhanced with evidence)
- `GET /api/v1/recommendations/{id}` (enhanced with detail)
- `POST /api/v1/recommendations/generate` (trigger generation)

**Acceptance Criteria:**
- Recommendations are generated after profile build completes
- Scheduler runs daily (configurable interval)
- Each recommendation has: title, description, category, confidence, evidence, potential_benefit
- Evidence is linked to specific friction signals and workflow patterns
- API returns correctly structured recommendations
- Duplicate recommendations are not generated

**Manual Testing:**
1. Complete observation period (set onboarding_complete=true)
2. Run behavior engine + recommendation generation
3. Call `GET /api/v1/recommendations` → verify recommendations returned
4. Check recommendation details → verify evidence links
5. Run again → verify no duplicates

**Definition of Done:** Recommendations are generated, stored, and served via API with full evidence. Scheduler works.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 22, Sprint 14.

---

### Sprint 24 — Recommendation Frontend

**Objective:** Create the full recommendations frontend with list view, detail view, and feedback integration.

**Inputs:** Sprint 23 (API), Sprint 8 (frontend patterns).

**Outputs:** Fully functional recommendations UI.

**Files Created:**
- `frontend/src/pages/Recommendations.tsx`
- `frontend/src/components/RecommendationCard.tsx`
- `frontend/src/components/RecommendationDetail.tsx`
- `frontend/src/components/FeedbackButtons.tsx`
- `frontend/src/api/recommendations.ts`
- `frontend/src/hooks/useRecommendations.ts`
- `frontend/src/contexts/RecommendationContext.tsx`

**Files Modified:**
- `frontend/src/routes/index.tsx` (add /recommendations routes)
- `frontend/src/pages/Dashboard.tsx` (add recommendation preview)

**Database Changes:** None.

**Backend Changes:** None (uses existing endpoints).

**Frontend Changes:**
- `Recommendations` page: list view with filters (status, category, min confidence)
- `RecommendationCard`: title, description, category tag, confidence badge, evidence summary
- `RecommendationDetail`: full recommendation with complete evidence, similar tools (future field), feedback buttons
- `FeedbackButtons`: Useful / Not Useful / Ignore with optional comment
- API client for recommendation endpoints
- `RecommendationContext` for shared state
- `useRecommendations` hook

**API Endpoints:**
- `GET /api/v1/recommendations` (consumed)
- `GET /api/v1/recommendations/{id}` (consumed)
- `PUT /api/v1/recommendations/{id}/status` (consumed)
- `POST /api/v1/feedback/` (consumed)

**Acceptance Criteria:**
- Recommendations list shows cards with title, description, confidence
- Filtering by status (new/viewed/accepted/dismissed) works
- Filtering by category works
- Clicking a card opens detail view with full evidence
- Feedback buttons submit correctly and update recommendation status
- Confidence badge shows correct color
- Loading states and error handling work

**Manual Testing:**
1. Start backend with data and generated recommendations
2. Start frontend → navigate to Recommendations
3. Verify list of recommendations displays
4. Apply filters → verify filtering works
5. Click a recommendation → verify detail view
6. Click "Useful" → verify feedback submitted, status updated
7. Click "Ignore" → verify recommendation disappears from list

**Definition of Done:** Recommendations UI is fully functional, all components render, feedback works, all component tests pass.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 23, Sprint 8, Sprint 10 (frontend patterns).

---

### Sprint 25 — Dashboard Integration & Data Visualization

**Objective:** Integrate all collected data into a cohesive dashboard with charts and visualizations.

**Inputs:** Sprint 7 (activity data), Sprint 14 (workflows), Sprint 17 (browser), Sprint 23 (recommendations).

**Outputs:** Polished dashboard showing all aspects of the user's digital life.

**Files Created:**
- `frontend/src/components/TimeUsageChart.tsx` (full implementation)
- `frontend/src/components/WorkflowSummary.tsx`
- `frontend/src/components/BrowserSummary.tsx`
- `frontend/src/components/RecommendationPreview.tsx`

**Files Modified:**
- `frontend/src/pages/Dashboard.tsx` (full implementation)

**Database Changes:** None.

**Backend Changes:** None.

**Frontend Changes:**
- `Dashboard` page: 4 main sections (Time Usage, Workflows, Browser, Recommendations)
- `TimeUsageChart`: bar chart of top applications by time (Chart.js or lightweight)
- `WorkflowSummary`: cards showing detected workflows with frequency
- `BrowserSummary`: top domains with visit counts
- `RecommendationPreview`: 3 most recent recommendations with confidence
- Data refresh polling (every 30 seconds when dashboard is active)

**API Endpoints:**
- `GET /api/v1/activity/today` (consumed)
- `GET /api/v1/profile/workflows` (consumed)
- `GET /api/v1/browser/domains/top` (consumed)
- `GET /api/v1/recommendations?limit=3&status=new` (consumed)

**Acceptance Criteria:**
- Dashboard shows today's time breakdown by application
- Workflow summary shows detected workflows with frequency
- Browser summary shows top domains
- Recommendation preview shows 3 most recent recommendations
- All data refreshes correctly
- Charts are readable and color-coded
- Loading states show while data loads

**Manual Testing:**
1. Start backend with all collectors running
2. Start frontend → navigate to Dashboard
3. Verify all 4 sections display data
4. Wait 30 seconds → verify data refreshes
5. Click on a recommendation → verify navigates to detail

**Definition of Done:** Dashboard is fully functional with all data visualizations, integration tests pass.

**Estimated Time:** 120 minutes

**Dependencies:** Sprints 7, 14, 17, 23, 24.

---

## Phase 7: Feedback System (Sprints 26-27)

### Sprint 26 — Feedback Processing & Profile Improvement

**Objective:** Implement feedback processing that uses user ratings to improve future recommendations.

**Inputs:** Implementation Guide Section 4.10 (FeedbackService), Sprint 24 (frontend feedback).

**Outputs:** Feedback system that adjusts recommendation relevance based on user ratings.

**Files Created:**
- `backend/app/services/feedback_service.py`
- `backend/app/services/recommendations/relevance_learner.py`
- `backend/tests/test_feedback.py`

**Files Modified:**
- `backend/app/api/v1/feedback.py` (enhance)
- `backend/app/api/v1/recommendations.py` (pass feedback to ranking)

**Database Changes:** None.

**Backend Changes:**
- `FeedbackService` class:
  - `process_feedback(feedback)` — records feedback, updates recommendation status
  - `get_feedback_history(user_id)` — all feedback with timestamps
  - `get_recommendation_ratings(rec_id)` — ratings for a specific recommendation
- `RelevanceLearner` class:
  - `adjust_user_preferences(user_id)` — updates user's preference weights based on feedback
  - `_category_feedback_score(category)` — average rating per category
  - `_friction_type_feedback_score(friction_type)` — average rating per friction type
  - These scores adjust the `relevance` factor in recommendation ranking
- When user rates "Useful": boost similar recommendations (+0.1 to relevance for same category/friction type)
- When user rates "Not Useful" or "Ignore": reduce similar recommendations (-0.15)

**Frontend Changes:**
- `frontend/src/components/FeedbackHistory.tsx`

**API Endpoints:**
- `POST /api/v1/feedback/` (enhanced)
- `GET /api/v1/feedback/history` — user's feedback history

**Acceptance Criteria:**
- Feedback is recorded with recommendation_id, user_id, rating, comment
- Feedback history is retrievable
- Category-level feedback scores are calculated
- Friction type feedback scores are calculated
- Relevance learner adjusts recommendation scores based on feedback
- Feedback history page displays in the frontend

**Manual Testing:**
1. Submit 3 "Useful" ratings for app_idea recommendations
2. Submit 2 "Not Useful" ratings for automation recommendations
3. Run recommendation generation → verify app_ideas get higher scores
4. Check feedback history API → verify records correct
5. Check frontend FeedbackHistory → verify display

**Definition of Done:** Feedback system records ratings, adjusts recommendation relevance, all feedback tests pass.

**Estimated Time:** 90 minutes

**Dependencies:** Sprint 23, Sprint 24.

---

### Sprint 27 — Settings Page & Data Export

**Objective:** Implement the full settings page with data export and deletion controls.

**Inputs:** Implementation Guide Section 12 (Security & Privacy), Sprint 12 (onboarding/settings API).

**Outputs:** Settings page with permissions, observation settings, data export, and data deletion.

**Files Created:**
- `frontend/src/pages/Settings.tsx`
- `frontend/src/components/DataExporter.tsx`
- `frontend/src/components/PermissionToggle.tsx`
- `frontend/src/components/ObservationSettings.tsx`

**Files Modified:**
- `frontend/src/routes/index.tsx` (add /settings route)
- `frontend/src/pages/Dashboard.tsx` (add settings link)

**Database Changes:** None.

**Backend Changes:**
- `POST /api/v1/export` — returns file path of exported JSON
- `DELETE /api/v1/data` — deletes all data, resets observation state
- `GET /api/v1/settings` — returns current settings
- `PUT /api/v1/settings` — updates settings

**Frontend Changes:**
- `Settings` page: 3 sections (Permissions, Observation, Data Controls)
- `PermissionToggle`: toggle for each permission (applications, browser, files)
- `ObservationSettings`: select observation period (7/14/30 days), restart observation button
- `DataExporter`: export button with progress, delete button with confirmation

**API Endpoints:**
- `GET /api/v1/settings` (consumed)
- `PUT /api/v1/settings` (consumed)
- `POST /api/v1/export` (consumed)
- `DELETE /api/v1/data` (consumed)

**Acceptance Criteria:**
- Settings page shows all permissions as toggles
- Observation period selector works (7/14/30 days)
- "Restart Observation" button resets onboarding state
- Data export produces a complete JSON file
- Data deletion confirms before proceeding
- Settings persist across sessions
- Error handling for export/delete failures

**Manual Testing:**
1. Start frontend → navigate to Settings
2. Toggle permissions → verify saved via API
3. Change observation period → verify saved
4. Click "Export Data" → verify JSON file downloaded
5. Click "Delete All Data" → confirm → verify all data deleted
6. Restart observation → verify onboarding flow restarts

**Definition of Done:** Settings page is fully functional, data export/deletion works, all component tests pass.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 12, Sprint 23.

---

## Phase 8: Advanced Features (Sprint 28)

### Sprint 28 — Predictive Insights & Knowledge Graph Preview

**Objective:** Implement predictive insights (before the user needs something) and a preview of the personal knowledge graph.

**Inputs:** Implementation Guide Section 9, Master Architecture §19 (Future Expansion).

**Outputs:** Predictive insight engine and knowledge graph preview.

**Files Created:**
- `backend/app/services/analysis/predictive_insights.py`
- `backend/app/services/analysis/knowledge_graph.py`
- `backend/tests/test_predictive.py`
- `frontend/src/components/InsightCard.tsx` (enhanced)
- `frontend/src/pages/Insights.tsx` (enhanced)
- `frontend/src/components/KnowledgeGraphPreview.tsx`

**Files Modified:**
- `backend/app/api/v1/analysis.py` (add insights endpoints)
- `backend/app/db/models.py` (add insights table columns)

**Database Changes:**
- Add `insights` table: id, user_id, title, description, category, confidence, evidence_ref, created_at, predictive (boolean)

**Backend Changes:**
- `PredictiveInsightsService` class:
  - `generate_predictions(user_id)` — based on behavioral patterns, predict future needs
  - Example: "You typically start a development workflow at 9 AM" → "Consider a workspace launcher for morning startup"
  - Uses temporal patterns from daily/hourly aggregation
- `KnowledgeGraphService` (preview):
  - `build_graph(user_id)` — constructs a simplified graph of apps, workflows, and friction
  - `get_relationships(app_or_workflow_id)` — returns connected nodes
  - Stored as JSON in the `insights` table for now (graph database is future)
- Insights API: `GET /api/v1/analysis/insights` returns all insights (past + predictive)
- Insights API: `GET /api/v1/analysis/insights/predictive` returns only predictive insights

**Frontend Changes:**
- Enhanced `Insights` page: two tabs (Historical Insights, Predictive Insights)
- `InsightCard` component: shows insight with category, confidence, evidence link
- `KnowledgeGraphPreview`: simplified graph visualization (nodes and edges)

**API Endpoints:**
- `GET /api/v1/analysis/insights` — all insights
- `GET /api/v1/analysis/insights/predictive` — predictive insights only
- `GET /api/v1/analysis/knowledge-graph` — simplified graph data

**Acceptance Criteria:**
- Predictive insights are generated from temporal patterns
- Knowledge graph preview shows apps, workflows, and friction as connected nodes
- Insights page has two tabs (historical + predictive)
- Each insight has evidence reference
- Predictive insights have higher specificity (time-based triggers)

**Manual Testing:**
1. Generate enough activity data to have temporal patterns
2. Run predictive insights → verify predictions based on time-of-day patterns
3. Check knowledge graph endpoint → verify node/edge structure
4. Navigate to Insights page → verify both tabs work
5. Verify predictive insights have time-based triggers

**Definition of Done:** Predictive insights generate from temporal patterns, knowledge graph preview works, all tests pass.

**Estimated Time:** 120 minutes

**Dependencies:** Sprint 22, Sprint 23.

---

## Sprint Summary Table

| Sprint | Phase | Objective | Est. Time |
|--------|-------|-----------|-----------|
| 1 | Foundation | Project scaffolding & Tauri shell | 60 min |
| 2 | Foundation | Database setup & schema | 90 min |
| 3 | Foundation | Core repositories | 90 min |
| 4 | Foundation | API CRUD layer | 120 min |
| 5 | Foundation | Backend tests | 120 min |
| 6 | Observation | Application monitor collector | 90 min |
| 7 | Observation | Today's summary & history API | 90 min |
| 8 | Observation | Basic observation dashboard | 120 min |
| 9 | Digital Profile | Interest detection & digital profile | 120 min |
| 10 | Digital Profile | Profile API & frontend display | 90 min |
| 11 | Digital Profile | Daily reports & usage summaries | 90 min |
| 12 | Digital Profile | Onboarding flow & permission gate | 120 min |
| 13 | Workflow Detection | Pattern detector (sequential mining) | 90 min |
| 14 | Workflow Detection | Workflow API & frontend | 90 min |
| 15 | Workflow Detection | Friction enhancement & dashboard | 90 min |
| 16 | Browser Intelligence | Browser collector | 120 min |
| 17 | Browser Intelligence | Browser API & frontend | 90 min |
| 18 | Browser Intelligence | Interest detection enhancement | 60 min |
| 19 | Browser Intelligence | Browser data aggregation | 60 min |
| 20 | AI Analysis | Ollama integration & AI config | 90 min |
| 21 | AI Analysis | Insight generation | 90 min |
| 22 | AI Analysis | Recommendation template engine | 90 min |
| 23 | Recommendation | Recommendation generation & API | 90 min |
| 24 | Recommendation | Recommendation frontend | 120 min |
| 25 | Recommendation | Dashboard integration & viz | 120 min |
| 26 | Feedback | Feedback processing & profile improvement | 90 min |
| 27 | Feedback | Settings page & data export | 120 min |
| 28 | Advanced | Predictive insights & knowledge graph | 120 min |
| | | **Total: 28 sprints** | **~34 hours** |

---

## Notes for AI Agents

### Sprint Order & Parallelization

- Sprints within the same phase must be sequential (each depends on the previous).
- Sprint 12 (Onboarding) depends on Sprint 9 (profile) but can proceed once profile API exists.
- Sprint 20 (AI/Ollama) can be developed in parallel with Sprints 16-19 (Browser) once the backend foundation is stable.
- Sprint 28 (Predictive Insights) is a stretch goal and can be deprioritized if time is constrained.

### Key Dependencies

```
Sprint 1 → 2 → 3 → 4 → 5
                    ↓
                    6 → 7 → 8
                          ↓
                    9 → 10 → 11 → 12
                          ↓
                  13 → 14 → 15
               → 16 → 17 → 18 → 19
                          ↓
              20 → 21 → 22 → 23 → 24 → 25
                                          ↓
                              26 → 27 → 28
```

### Acceptance Criteria

- Every sprint's acceptance criteria MUST pass before marking the sprint done.
- Manual testing steps are not optional — run them every time.
- Do not skip or "stub out" acceptance criteria for velocity. Stub only explicitly marked "future" features.

### File Discipline

- Modify ONLY files listed in the sprint. If you must touch an extra file, add a note and keep the change minimal.
- Backend Python modules: `snake_case.py`
- Backend classes: `PascalCase`
- Frontend components: `PascalCase.tsx`
- Frontend hooks: `useCamelCase.ts`
- Tests: `test_*.py` or `*.test.tsx`

### The Scope Constraint (Must Never Be Violated)

- The system MUST NOT generate code, build apps, or produce source files.
- The system MUST ONLY produce recommendations, insights, and opportunity descriptions.
- If a feature request or user feedback suggests app generation, redirect to recommendation-only output.
- The LLM system prompt enforces this. The audit log tracks violations.

---

*This is Document 3 of 3. For architecture, see `docs/01_Master_Architecture.md`. For implementation details, see `docs/02_Implementation_Guide.md`.*

---

## Changelog

| Date | Sprint | Accomplished |
|------|--------|--------------|
| 2026-08-23 | S1 | Scaffold verified: FastAPI app (/, /health, CORS incl. Origin:null, exception handler), Vite/React/TS + Tauri 2 config, health tests green. |
| 2026-08-23 | S2 | DB layer: `app/db/models.py` (7 tables, all spec indexes), `app/db/connection.py` (singleton engine, NEXUS_DB_PATH override, init_db), in-memory fixtures in `tests/conftest.py`; init_db wired into FastAPI lifespan; 7 tests pass, coverage 90%. |
| 2026-08-23 | S3 | Core repositories: `app/repositories/{base,activity,behavior,recommendations,feedback}.py` with Create schemas (ActivityEventCreate, RecommendationCreate, FeedbackCreate); aggregation queries (today summary, daily/hourly history, app breakdown) verified; empty-result handling tested; `models.py __all__` already complete (no change needed); 24 tests pass, coverage 95% (repos 98-100%). ruff not installed in venv. |
| 2026-08-23 | S4 | API CRUD layer: routers for onboarding (status/complete), activity (events/today/history/app-breakdown), profile (+workflows/friction), recommendations (list/get/status), feedback, export+delete-all; DI session + server-side user stamping; structured errors (404/422/500 handler). Fixed 2 defects found by tests (`schemas/behavior.py` `list<Any>` syntax error, missing `Depends` import) and split client input schema `ActivityEventInput` so user_id is never accepted from clients. Note: settings endpoints deferred to S12 per sprint file lists (settings.py is created in S12). 42 tests pass, coverage 97%; OpenAPI builds with all 15 scoped endpoints. |
| 2026-08-23 | S5 | Backend tests verified: `tests/test_repositories.py` (CRUD/search/aggregations from S3), `tests/test_api.py` (200/404/422 paths for every v1 router incl. TestClient fixtures + in-memory engine override), `tests/test_models.py`; pytest config present in `pyproject.toml` (`[tool.pytest.ini_options]`). Result: 42 passed, 0 failed, coverage 97% total (>= 80% required; api/v1 88-100%, repositories 98-100%). Phase 0 complete. |
| 2026-08-23 | S6 | Application monitor collector: `services/collector/application_monitor.py` (1s poll loop, app_focus events with previous-focus duration, 30-min session-gap cap), `window_analyzer.py` (window_change events on app/title pair change), `run_collection_loop()` background task wired into FastAPI lifespan in `main.py` (cancelled on shutdown). win32 helpers degrade to None off-Windows / on transient OS errors. psutil+pywin32 added to pyproject/requirements (sanctioned Master Arch §8); async test uses anyio pytest plugin (transitive via FastAPI) instead of adding pytest-asyncio. Defect found in live smoke test and fixed: collectors were re-instantiated every cycle so focus state never persisted (no durations, no title dedup) — instances now hoisted out of the loop with a per-cycle DB session passed to poll()/analyze(). Verified live on Windows: forced app switches produced app_focus events with accurate durations (1020ms/2026ms), stable foreground produced zero duplicate events; collection skips until onboarding creates the default user. Tests: `tests/test_collectors.py`. Result: 52 passed, coverage 96% total. OpenAPI builds with 17 paths. Test data cleaned via DELETE /api/v1/data afterwards. |
| 2026-08-23 | S7 | Today's Summary & History: `services/processing/aggregator.py` with `ProcessingService` (`get_today_summary`, `get_history`, `get_app_breakdown`, `detect_sessions` splitting at >30-min gaps) plus `categorize()` process-to-category mapping (code.exe to Development etc., path/case-insensitive). Endpoints `/api/v1/activity/today|history|app-breakdown` now route through ProcessingService; app-breakdown returns real categories + percentages. Repository aggregation methods from S3 reused unchanged. Tests: `tests/test_processing.py` (session gap boundary at exactly 30 min, cross-day hourly buckets, category/percentage/ordering). Result: 64 passed, coverage 96% total (aggregator + activity API 100%). |
| 2026-08-23 | S8 | Observation dashboard (frontend): `api/activity.ts` (typed Axios client against `/api/v1`, `formatDurationMs`), `hooks/useActivity.ts` (React Query hooks, loading/error states, 30s refetch), `contexts/ActivityContext.tsx` (shared day-window state), `components/TimeUsageChart.tsx` (dependency-free CSS bars — Chart.js skipped as not in Master Arch §8), `components/AppBreakdown.tsx`, `pages/Dashboard.tsx` (total time today, top app, recommendation placeholder), `pages/ActivityOverview.tsx` (chart + breakdown table + daily totals, window selector), `routes/index.tsx` (`/`, `/activity`), QueryClientProvider + ActivityProvider + BrowserRouter wired in `app.tsx`. Vitest infra added before dashboard work (task gate): vitest 1.6 + RTL + jsdom + coverage-v8, thresholds 75/75/75/60. Deviations noted: created missing `src/main.tsx` entry point (index.html referenced a nonexistent file — dev server could not boot); axios instance lives inside `api/activity.ts` pending second API module (client.ts extraction deferred); deps added are all sanctioned §8 stack items. Tests: 25 Vitest tests / 6 files; coverage 96.9% stmts, 94.6% branches, 88.9% funcs (≥75% bar met); `npm run build` (tsc strict) green; live smoke: dev server serves app on 127.0.0.1, API contract verified against S7 endpoint schemas. |
| 2026-08-23 | QA | Coverage gap fix (task: main.py <80%): new `backend/tests/test_main.py` (out-of-sprint file, documented per AGENTS.md) — lifespan startup/shutdown via TestClient context manager with `init_db` + collector loop patched (init called once, cancelled task awaited cleanly), and unhandled-exception handler asserted both directly (structured 500 JSON body) and through a test-only raising route (`raise_server_exceptions=False`). Result: 67 passed; main.py 70%→100%, total coverage 97%. |
| 2026-08-23 | S9 | Interest Detection & Digital Profile: `services/analysis/` package — `behavior_engine.py` (`BehaviorEngineService.build_profile`: observation-window event pull via existing `get_events_for_analysis`, interest ranking by engagement time from `data/app_categories.json` (apps + domains; domain wins; unknown = Other excluded), friction via FrictionDetector, severity-weighted friction_score capped 0.0-1.0, profile persisted through existing BehaviorRepository.save_profile), `friction_detector.py` (excessive_switching >10 distinct app transitions/hour, repeated_actions same-day app pair >5x, manual_process apps opened before noon on >=3 distinct mornings, abandoned_tabs single-visit URLs stale >48h; each signal {type, severity, count, context, threshold}), `pattern_detector.py` (stub returning [] until Phase 3 per sprint plan). Sprint-listed repo modifications (activity.get_events_for_analysis, behavior profile save/load) and GET /api/v1/profile already existed from S3/S4 - reused unchanged. Tests: `tests/test_analysis.py` 24 tests incl. threshold boundaries (>10 switches fires, exactly 10 does not; 6 repeats fires, 5 does not), category precedence, profile persistence, and API round-trip (observation_start backdated so seeded events fall inside the window). Result: 91 passed; analysis modules 100% cov, total coverage 98%. |
| 2026-08-23 | S10 | Profile API & frontend display: backend `/api/v1/profile`, `/profile/workflows`, `/profile/friction` already exposed by S4 router and verified against sprint response shapes (reused unchanged). Frontend: `api/behavior.ts` (typed client for the three endpoints; axios instance exported for adapter-based tests), `hooks/useBehavior.ts` (React Query hooks, 60s refetch), `contexts/BehaviorContext.tsx` (shared profile state, provider guard error), `components/InterestTag.tsx` (9-category palette + neutral fallback via exported `interestColor`), `components/FrictionPoint.tsx` (severity badge with data-severity, type/count-vs-threshold/context; `_`→space via regex replace for tsconfig lib compat), `pages/Insights.tsx` (friction score %, interests as tags, friction list, loading role=status / error role=alert / empty states; pushes fetched profile into BehaviorContext), `routes/index.tsx` (+`/insights`), `app.tsx` (BehaviorProvider + Insights nav link). Tests added per AGENTS.md testing mandate (test files not pre-listed in sprint): api client adapter tests, hook tests, context tests, component tests, page tests incl. severity badge + error paths. Result: `npm run build` (tsc strict + vite) green; Vitest 43 passed / 12 files; thresholds ≥75% maintained. |
| 2026-08-23 | S11 | Daily reports & usage summaries: `services/reporting/daily_report.py` (`DailyReportService.generate_daily_report/generate_weekly_report` → total time, top-5 apps, session count via ProcessingService.detect_sessions (>30-min gap rule), top-3 peak hours by tracked ms, app-switch count on same-day transitions; weekly adds per-day totals for all 7 window days), repository `get_events_by_date_range(user_id, start, end)` (wraps the S9 analysis-range query, inclusive bounds, chronological), endpoints GET `/api/v1/activity/report?date=` and GET `/api/v1/activity/weekly?start=` (default today / last 7 days, 422 on bad dates). Deviations documented per AGENTS.md: (1) acceptance criterion "reports are cached in the database" conflicts with this sprint's "Database Changes: None" — resolved by adding a minimal `ReportCache` table (models.py touched beyond sprint file lists); completed periods are cached read-through/write-through keyed (user_id, kind, period_key) and served frozen thereafter; current day always recomputed; late-arriving events never mutate completed-day reports. (2) Midnight scheduled generation deferred until scheduler infrastructure exists (lands with the recommendation scheduler sprint); caching makes generation idempotent meanwhile. Frontend: `api/reports.ts` (typed daily/weekly clients reusing the activity axios instance), `hooks/useReports.ts` (useDailyReport, 30s refetch — supporting file following S8/S10 conventions), `components/DailyReportCard.tsx` (totals/sessions/switches/peak-hours grid + top-app list with empty placeholders), `pages/Dashboard.tsx` now renders the daily report with loading/error/empty states. Tests: cache freeze/freshness/isolation/per-kind tests in test_reporting.py; api adapter tests + component tests + Dashboard integration tests added per testing mandate. Result: pytest 109 passed (reporting service + models 100% cov, total 98%); Vitest 51 passed / 14 files; `npm run build` (tsc strict) green. |
| 2026-08-23 | S12 | Onboarding flow & permission gate: backend `api/v1/settings.py` (GET `/api/v1/settings`, PUT `/api/v1/settings` partial update with permission-key allowlist applications/browser/files → 422 on unknown keys, observation_days validated 1–365); onboarding status/complete endpoints reused from S4 unchanged, but `observation_days_remaining` now derives from the user-configured period instead of the hardcoded default. DB: `users.permissions` (JSON dict), plus `users.observation_days` (int, default 14) and `users.ai_enabled` (bool, default True) — the extra two columns persist the settings the sprint requires GET/PUT to return ("settings persist across API calls"); `db/connection.py` gained a tiny PRAGMA-based `_ensure_columns` ALTER TABLE migration in `init_db` because the existing dev database predates these columns and create_all never alters existing tables (out-of-sprint file, documented per AGENTS.md). Frontend: `api/onboarding.ts` + `api/settings.ts` (typed clients reusing the activity axios instance; exported PERMISSION_OPTIONS/OBSERVATION_PERIOD_OPTIONS/permissionLabel), `hooks/useSettings.ts` (query + mutation writing response into cache) and `hooks/useOnboarding.ts` (status query + complete mutation invalidating status — supporting files per the sprint's "Settings context/hook", following S8/S10/S11 conventions), `pages/Onboarding.tsx` (welcome screen, three permission checkboxes, 7/14/30-day period radios, Complete → PUT settings then POST complete then navigate home; loading gate prevents toggles rendering before saved settings load), `components/PermissionGate.tsx` (renders children only when permission granted; fallback while loading/denied/erroring), `components/ObservationProgress.tsx` (Day X of Y, days remaining, clamped progressbar with aria-valuenow), `routes/index.tsx` (+`/onboarding`), `app.tsx` nav link, `pages/Dashboard.tsx` renders ObservationProgress (manual-test step 5). Tests: `tests/test_settings.py` (defaults, persistence, partial update, unknown-key/range 422s, status countdown from configured period incl. backdated start, legacy-schema migration adding columns to a pre-existing users table); frontend api adapter/hook/component/page tests incl. save→complete→navigate flow and error paths. Result: pytest 119 passed (settings router 100% cov, total 98%); Vitest 79 passed / 21 files, coverage ≥75% thresholds met (98.8% stmts); `npm run build` (tsc strict) green. |
| 2026-08-24 | S13 | Pattern detector (sequential mining): `services/analysis/pattern_detector.py` full implementation replacing the S9 stub - `detect_workflows(events, user_id, now)` filters app_focus events, groups them into sessions via ProcessingService.detect_sessions (>30-min gap rule), collapses consecutive same-app repeats into single steps, then mines frequent contiguous n-grams (n>=2 distinct apps) with min_support=5 (`find_sequential_patterns`); per pattern: consistency = occurrences / unique sessions (`calculate_consistency`), confidence = normalized frequency x consistency x recency weight clamped to 0.0-1.0 (`calculate_confidence`, recency = exponential decay, 14-day half-life from last_seen); returns WorkflowPattern rows sorted by confidence desc with first_seen/last_seen tracked across occurrences; empty/missing-app_focus input returns [] without crash. Engine integration: `BehaviorEngineService._detect_workflows(user_id, events)` persists each detected pattern through BehaviorRepository.save_workflow and stores the saved IDs in `profile.workflows` (previously always []). Repository: `ActivityRepository.get_app_sequence(user_id, start, end)` returns chronological app_focus events for the window (pattern-mining input helper). Deviation note: SPADE-style mining returns frequent sub-patterns alongside longer ones (e.g., A->B->C also surfaces A->B and B->C when independently frequent); single-app grams are excluded so lone-app frequency never becomes a workflow. Tests: `tests/test_pattern_detector.py` (20 tests: n-gram counting/support boundary at exactly MIN_SUPPORT, consistency division + zero-session guard, confidence clamp/negatives, manual scenario 8x ABC vs rare DEF filtered with consistency 8/8=1.0, consecutive-duplicate collapse, recency lowering stale-pattern confidence, field population, get_app_sequence window/type/user filtering, build_profile persistence round-trip); stale Phase-3 stub tests in test_analysis.py updated to Phase-3 semantics (empty-input + detect_cycles stub). Result: pytest 144 passed; pattern_detector/activity repo/engine 100% cov, total 98%. |
| 2026-08-24 | QA | observation_days bounds aligned (tasks #8/#9): PUT /settings now enforces the AGENTS.md rule-4 configurable range 7-30 (MIN_OBSERVATION_DAYS/MAX_OBSERVATION_DAYS in api/v1/settings.py, was 1-365); out-of-sprint doc note per Documentation Update Protocol added to Implementation Guide section 2.8. Discrepancy flagged, not silently resolved: Master Architecture sections 2 and 5 state a 14-30-day period while AGENTS.md and Sprint S12/S16 mandate a 7/14/30 selector (manual test uses 7 days) - code follows AGENTS.md + sprint spec; arch wording change needs human sign-off. Tests: boundary accept 7/30 + reject 6/31/365 in test_settings.py. |
| 2026-08-24 | QA | Workflow upsert+purge gate before S14 (task #10): `BehaviorRepository.upsert_workflow` identifies a pattern by (user_id, name) and refreshes stats in place (frequency/consistency/confidence/avg_duration_ms overwritten; first_seen kept earliest, last_seen latest) so profile rebuilds reuse rows instead of inserting duplicates with fresh UUIDs; `purge_workflows_not_in` deletes per-user rows not re-detected in the current window (empty set clears all - rebuild semantics). `BehaviorEngineService._detect_workflows` now upserts + purges instead of blind save_workflow inserts; `save_workflow` retained for direct callers/tests. Tests-first: 5 repo tests (insert, update-by-name reuses row id, earliest-first/latest-last-seen bounds, purge user isolation, empty-set clear) + 2 engine tests (rebuild returns identical row ids, stale pattern purged on rebuild) - watched fail, then pass. Result: 155 passed; behavior.py + behavior_engine.py 100% cov, total 98%. |
| 2026-08-24 | S14 | Workflow frontend (backend wiring landed with S13 gate): typed \Workflow\ interface in \pi/behavior.ts\ mirroring WorkflowRead (workflows payload no longer unknown[]); \components/WorkflowTimeline.tsx\ ordered step list (initial-letter icon chips + arrows, aria-label Step N per app); \components/WorkflowCard.tsx\ name + ConfidenceBadge (\confidenceTone\: green >=0.8, yellow >=0.6, gray <0.6) + frequency + consistency bar (\consistencyPercent\ clamped 0-100) + timeline; \pages/Workflows.tsx\ list via existing useWorkflows hook with loading/error/empty states; \outes/index.tsx\ +/workflows; Insights page workflow summary section (count + top pattern name). Tests-first: Workflows page (loading/error/list/empty), WorkflowCard (tone thresholds incl. exact 0.8/0.6 boundaries, percent clamp, bar width), WorkflowTimeline (steps/ordering/single-step/no-separator), Insights summary tests extended; fetchWorkflows mocked in Insights.test.tsx. Result: Vitest 95 passed / 24 files, tsc --noEmit clean.
| 2026-08-24 | QA | Hygiene pass (tasks #12/#13, three verified defects + dead code): (1) `PatternDetector.calculate_consistency` now clamps to 1.0 - an n-gram repeating within a session pushed occurrences past the session count, so consistency >1.0 reached the DB despite the schema's 0.0-1.0 float semantics (reproduced: intra-session-repeat fixture yielded 2.0); boundary tests added at unit and detector level. (2) `BehaviorRepository.get_workflows` gained a name tiebreak after `confidence DESC` so the Insights "top" workflow is deterministic on confidence ties (SQLite happened to sort alphabetically by plan luck; the order is now contractual). (3) `Insights.tsx` error alert now includes `workflows.isError` - a workflows-only failure previously blanked the Workflows section with no alert; test added. Dead code removed per task #13: `delete_stale_workflows` method + its test deleted (superseded by upsert/purge rebuild semantics from the S14 gate); both docs updated - Implementation Guide row replaced with upsert/purge signatures, Sprint Plan S3 method list corrected. Tests-first: watched consistency failures (2.0 != 1.0) before the clamp fix. Result: backend 163 passed, coverage 98%; Vitest 96 passed / 24 files; tsc --noEmit clean. |
| 2026-08-24 | S15 | Friction detection enhancement + dashboard integration (backend commit 32d909d, frontend this commit): backend `friction_detector.py` - public `detect_excessive_switching` (>10 switches/hour), `detect_repeated_actions` (same-day pair >5x), `detect_manual_processes` (pre-noon apps on >=3 mornings), `detect_abandoned_tabs` (>48h stale single-visit URLs, browser-phase stub); every signal carries severity/count/context/threshold plus `recommendation_hint` mapping to Impl Guide §11.1 opportunity templates (Context Switch Minimizer / Daily Startup Automator / Workflow Automation / Tab Manager); switching severity bands low 5-10 / medium 11-20 / high >20 via `switching_severity`; weighted `calculate_friction_score` moved onto FrictionDetector (`FRICTION_WEIGHTS`+`RECOMMENDATION_HINTS` live there), engine delegates. Frontend: `components/FrictionDashboard.tsx` (score % color-coded green <30% / amber 30-59% / red >=60% via `scoreSeverity`, top-5 points ordered severity→count via `topFrictionPoints`, empty state); `components/FrictionHeatmap.tsx` (per-day 24-cell hourly switching grid from excessive_switching signals, cell colors follow the same bands, day-sorted rows, title tooltips, empty state); `pages/Dashboard.tsx` friction panel (FrictionDashboard + FrictionHeatmap with loading/error states wired to useBehaviorProfile + useFrictionPoints). Out-of-sprint touches documented per AGENTS.md: `api/behavior.ts` gained optional `recommendation_hint?` on FrictionSignal (backend contract from the S15 backend half), `FrictionPoint.tsx` renders the hint when present (satisfies "each friction point has a recommendation_hint" everywhere incl. Insights, which needed no edit itself); component/page test files added per the testing mandate. Heatmap data source note: GET /profile/friction exposes only flagged windows (count>10), so cells render intensity for those hours; unflagged hours are empty by design pending a dedicated switching-by-hour endpoint. Tests: FrictionDashboard (severity thresholds incl. exact 0.6/0.3 boundaries, ranking, colors, hints, empty), FrictionHeatmap (bucket extraction/type filter/dedupe-max/unparsable contexts, 24-cell rows, band colors), FrictionPoint hint presence/absence, Dashboard friction integration (color-coded score, points+heatmap, empty, isolated friction failure). Result: Vitest 119 passed / 26 files, tsc+vite build clean. |
| 2026-08-24 | S16 | Browser intelligence collector: services/collector/browser_collector.py - BrowserCollector(user_id, profile_dirs=None, now_fn, categories) reading local browser profile metadata only (URLs/domains/titles/bookmark names per Impl Guide §8.3 privacy rule; never page content). Chromium (Chrome History SQLite + Bookmarks JSON, incl. nested folders) and Firefox (places.sqlite moz_places/moz_bookmarks) layouts; locked DBs fall back to temp-copy read; NULL last_visit rows tolerated. collect_history(days) filters by window cutoff, converts Chromium µs-since-1601 timestamps, stores each visit as activity event type browser_visit + paired browser_events row with extracted domain and search term (google/bing/ddg/reddit/stackoverflow q, youtube search_query); dedup via repo get_recent_visit_keys (url+timestamp). collect_bookmarks() stores bookmark-only URLs as is_bookmark=True rows, skipping any URL already recorded from history (repo get_recorded_urls). categorize_domain exact-then-subdomain match against new pp/data/domain_categories.json; categorize_queries keyword-groups search terms per interest category (first hit wins, remainder -> uncategorized); collect_search_queries(days) reads stored terms. Repo additions: create_browser_visit, get_recent_visit_keys, get_recorded_urls, top_domains (count desc + domain tiebreak, avg_duration_ms), get_bookmarks (distinct title/domain), get_search_queries. API: POST /api/v1/browser/collect {days, profile_dirs?}, GET /browser/domains/top?days&limit, GET /browser/bookmarks, GET /browser/search-queries?days (Impl Guide §2.3 shapes); mounted as second router in api/v1/__init__.py (out-of-sprint touch documented: sprint lists only activity.py, but a /activity-prefixed path cannot serve /api/v1/browser/*). Timezone defect caught during testing: naive-datetime .timestamp() assumed local time and shifted cutoffs by the UTC offset - fixed via _naive_to_epoch_seconds in collector and test helpers. Tests-first: tests/test_browser_collector.py 24 tests (url/query/domain helpers, categorization incl. subdomain + query grouping, chromium/firefox history windows + dedup, nested bookmarks + skip-recorded + repeat-idempotence, stale-query exclusion, API round-trip collect->top/bookmarks/search-queries shapes, limit). Result: pytest 200 passed (176 prior + 24 new). |
| 2026-08-24 | S17 | Browser intelligence frontend: api/browser.ts (typed TopDomainEntry/BookmarkEntry/SearchCategoryCount clients against /browser/domains/top|bookmarks|search-queries, api axios instance exported for adapter tests), hooks/useBrowser.ts (useTopDomains/useBookmarks/useSearchCategories, 60s refetch per AC "data refreshes correctly"), contexts/BrowserContext.tsx (shared top-domains state + provider guard, mirrors BehaviorContext), components/DomainBreakdown.tsx (visit-count bars scaled to max, desc sort, empty state), components/SearchCategoryChart.tsx (dependency-free conic-gradient pie + legend with counts/percentages, 7-color palette, empty state), pages/BrowserIntelligence.tsx (domain breakdown + search categories + clickable bookmark links https://domain since backend stores metadata-only title/domain per privacy rule; loading/error/empty states; pushes domains into BrowserContext), routes/index.tsx (+/browser), app.tsx (BrowserProvider + Browser nav link). Backend endpoints consumed as landed in S16 under activity.py browser_router (sprint's planned backend/app/api/v1/browser.py + repositories/browser.py were delivered there; frontend matches the live contract). Defect fix while editing nav (out-of-sprint touch documented): /workflows page existed since S14 but had no nav link - added Workflows link alongside Browser. Tests-first: api adapter tests, hook tests, context tests incl. provider-guard throw, component tests (bar scaling 100%/33%, gradient covers 360deg, legend math 67%/33%, sorts, empties), page tests (loading/error/bookmark link href/empty states), Dashboard browser-summary integration tests (top domain + total visits 40, empty note). Result: Vitest 139 passed / 32 files; npm run build (tsc strict + vite) green.
| 2026-08-24 | S18 | Interest detection enhancement: ActivityRepository.get_browser_visits_for_analysis (domain/duration/timestamp rows joined via activity_event_id, window-filtered, missing duration -> 0), behavior_engine refactor (_observation_window shared by events+browser queries; _interest_evidence aggregates per-category ms + calendar days from both sources; _detect_interests(events, browser_visits=None) keeps app-only call signature for back-compat; _rank_categories; _interest_confidence = time_in_category/total_time x consistency where consistency = category-days/distinct active days, rounded 4dp, capped 1.0), build_profile persists profile_data {event_count, browser_visit_count, interest_confidence}; domain_categories.json expanded (+32 domains: Entertainment new, plus Development/Research/News/Social/Shopping/Finance/Communication) consumed via cached load_domain_categories/categorize_domain (exported); GET /api/v1/profile adds interest_confidence dict (ProfileResponse field). Frontend: BehaviorProfileData.interest_confidence?, InterestTag optional confidence prop rendering rounded percentage badge, Insights passes per-interest confidence. Tests-first: tests/test_interest_detection.py 12 tests (domain categorization incl. case-insensitive/Other, repo window+user filtering+duration default, duration-weighted ranking beats frequency, app+browser unification, uncategorized ignored, back-compat signature, exact formula 0.3/0.4 case, empty evidence {}, API exposes >0 confidence); test_analysis.py profile_data assertion relaxed to key checks. Result: pytest 212 passed cov 97%, Vitest 142 passed / 32 files, npm run build green.
| 2026-08-24 | S19 | Browser intelligence data aggregation (backend commit 9bb9eb9, frontend this commit): backend services/reporting/browser_report.py - BrowserReportService(session, today, categories injectable) with get_daily_browser_report (total_browsing_ms/visit_count/bookmark_count/top-5 domains by duration desc then name/search categories via collector categorize_queries), get_weekly_browser_report, weekly_section (7-day daily browsing trend), shared _summarize; repo get_browser_events_in_range joins browser_events->activity_events on user within [start,end]. DailyReportService composes a browser section into every report BEFORE cache write so completed-period reports freeze browser data too; optional browser_service ctor param keeps tests hermetic. API response models extended additively (BrowserReportSection/BrowserWeeklySection under optional browser field); GET /activity/report and /activity/weekly serve it. Frontend: api/reports.ts typed browser sections (+browser? on both reports), useWeeklyReport hook (30s refetch), components/BrowserReportCard.tsx (stats grid, top domains with singular/plural visits, search categories, empty state), pages/ActivityOverview.tsx Activity|Browser tab toggle per sprint "add browser tab" (default Activity unchanged; Browser tab renders weekly trends + daily browsing list, loading/error/null fallbacks); supporting test files per testing mandate. Tests-first: tests/test_browser_report.py 11 tests (daily contents incl. cross-user/out-of-window exclusion, empty day zeroed, top-5 limit + tiebreak, weekly trend boundaries, cache freezes browser section, endpoint shapes); Vitest BrowserReportCard 3 + ActivityOverview page 5. Result: pytest 223 passed, Vitest 150 passed / 34 files, npm run build (tsc strict) green.
| 2026-08-24 | S20 | Ollama integration & AI config: core/ai_config.py - AIConfig pydantic model (enabled False / endpoint http://127.0.0.1:11434 / llama3 / 2048 tokens / temperature 0.3 per Impl Guide §10) loaded from NEXUS_AI_* env vars via load_ai_config(); services/ai/ollama_client.py - OllamaClient with is_available/get_models/generate over stdlib urllib (no new runtime dependency; httpx stays dev-only) against /api/tags + /api/generate non-streaming with num_predict/temperature options, constructor refuses non-loopback endpoints to enforce the local-first privacy rule, LLMAuditLogger appends JSONL metadata (timestamp/event/model/prompt_chars/response_chars/duration_ms/error - never prompt text) to logs/llm_audit.log on every interaction incl. failures, DEFAULT_SYSTEM_PROMPT verbatim from Impl Guide §10 enforcing recommendation-only scope; services/analysis/ai_analyzer.py thin AIAnalyzer (build_summary_prompt/analyze_summary) holding client wiring until S21 insight generation; api/v1/analysis.py GET /analysis/ai-status (enabled/available/models; probes only when enabled) + dev-only POST /analysis/test (503 when disabled or unreachable, 502 wraps LLM failure, echoes system-prompt preview). Deviations documented: main.py untouched - the AI health check is served by the versioned analysis router (consistent with all other endpoints); new core package created (sprint lists core/ai_config.py but no core/ existed); frontend fetcher lives in api/ai.ts following the per-module axios convention. Frontend: components/AIStatusIndicator.tsx React Query indicator (disabled/offline/ready(model)/error/loading states, green/red dot, 60s refetch). Tests-first: tests/test_ai.py 14 tests (env parsing incl. bool casts, remote-endpoint refusal, availability true/false paths, model listing, generate payload shape + audit entry content with prompt-text absence asserted, error-path auditing, system-prompt constraint assertions, ai-status disabled/unreachable, test endpoint happy/disabled); AIStatusIndicator.test.tsx 5 tests (all five render states + dot color). Result: pytest 238 passed, Vitest 155 passed / 35 files, tsc --noEmit clean. |
| 2026-08-24 | S21 | Insight generation (backend slice): db/models.py new insights table (id/user_id/title/description/category/evidence_ref JSON/created_at, idx_insights_user_created); repositories/insights.py InsightRepository (create + newest-first get_multi; created_at override accepted for deterministic tests) - deviation: sprint lists no repository file but persistence needs one per repo-layer convention; services/analysis/ai_analyzer.py full AIAnalysisService replacing the S20 stub (AIAnalyzer dropped, nothing referenced it): generate_insights(user_id) guards disabled -> AIDisabledError(503), missing profile -> NoBehaviorProfileError(409), unreachable -> AIUnavailableError(503), other LLM failures surface as 502 at API; _build_behavior_summary emits aggregates only (top apps w/ hours+category via SQL sum over 30d window ending at generated_at, workflows resolved from IDs to name/sequence/frequency/consistency, friction signals projected to type/severity/count/threshold/context/hint, interests with confidence, observation counts+friction_score) - no url/window_title/file_path keys by construction, asserted in tests; _parse_insights tolerates markdown fences, validates entries via pydantic InsightDraft (Literal category app_idea|automation|workflow_improvement), skips malformed, [] on garbage; system prompt stays DEFAULT_SYSTEM_PROMPT verbatim (guide section 10); every generate call audited through OllamaClient LLMAuditLogger; api/v1/analysis.py GET /analysis/insights (newest first, total count) + POST /analysis/generate dev trigger mapping errors to 503/503/409/502. Tests-first tests/test_ai_analyzer.py 20 tests: summary aggregate shape + raw-data absence incl planted secret URL/title/path, fence parsing, invalid-entry skipping, draft validation, prompt/system-prompt assertions, happy path persistence, all guard paths, API listing order, 409/503/502/end-to-end with stubbed transport. Suite: 258 pass, cov 97%. Open: ai_enabled DB column vs NEXUS_AI_ENABLED env still unwired (S27). |
| 2026-08-24 | S21 | Insight generation (frontend slice): api/analysis.ts per-module axios convention - InsightData/InsightListData types + fetchInsights(); components/InsightCard.tsx presentational card with CategoryBadge (app_idea blue / automation green / workflow_improvement violet), human-readable category labels, evidence list rendered underscore-free and omitted when empty. Tests-first components/InsightCard.test.tsx 5 tests (title/description render, badge data-category attribute per category, evidence rendering, evidence omission, label mapping). Vitest 160/36 files pass; tsc clean. |
| 2026-08-24 | S22 | Recommendation template engine: data/recommendation_templates.json - 4 templates verbatim from Impl Guide 11.1 (Context Switch Minimizer 0.8 / Daily Startup Automator 0.9 / Workflow Automation 0.75 / Tab Manager 0.6) with categories assigned per Master Arch 16 examples so all three kinds are covered (switching->workflow_improvement, repeated+tabs->app_idea, manual->automation) and numeric benefit_hours_per_month (12/5/7.5/2); services/recommendations/templates.py RecommendationTemplate + RenderedRecommendation pydantic models + TemplateEngine.match_template (first friction_type match, unknown -> None) + render_template (str.format_map over count/threshold/severity/context/name/interest via _FormatValues so unknown placeholders render empty; evidence string 'type: context' links each rec to its signal); ranking_service.py RankingService implementing guide 11.2 formula 0.4*confidence + 0.3*normalize_benefit(hours/12 capped) + 0.2*user_relevance(0.5 baseline scaled by interest-name matches in description) + 0.1*historical_feedback(useful=1 ignore=0.5 not_useful=0 mean, neutral 0.5 when none), rank() sorts desc; opportunity_engine.py OpportunityEngineService.generate_recommendations(user_id): latest profile or NoBehaviorProfileError, renders one draft per recognized pain_point, ranks, _filter_existing drops any draft whose title already exists for the user in ANY status (superset of the dismissed-only AC; also makes generation idempotent - second pass returns []), persists via RecommendationRepository; feedback history read via single select(Feedback.rating).join(Recommendation).where(user_id) query inside the engine (FeedbackRepository untouched - sprint lists no feedback changes); repositories/recommendations.py added get_by_title + existing_titles (the 'template methods'); api/v1/recommendations.py POST /generate mapping NoBehaviorProfileError -> 409, schemas GenerateRecommendationsResponse {generated, recommendations}; GET / picks up generated rows unchanged. Deviations: sprint's OpportunityEngineService.generate named generate_recommendations to match endpoint + sprint text; relevance formula unspecified in docs - documented baseline choice here. Tests-first tests/test_recommendations.py 21 tests: file loads 4 valid, per-type matching, unknown-type None, render fills counts/context/threshold + missing-field safety, exact composite 1.0 under full weights, benefit cap, rating mapping + neutral default, interest relevance rise, rank ordering, no-profile raise, one persisted rec per signal, evidence linkback, category coverage, dismissed-title non-regeneration end-to-end on a second user, idempotent second pass, feedback-history query, API 409 + generate/list round-trip. Suite: pytest 279 passed cov 97%. |
| 2026-08-24 | S23 | Recommendation generation scheduling + API wiring (backend slice): services/scheduling/recommendation_scheduler.py - RecommendationScheduler(session_factory, interval_hours=24 -> interval_seconds) with schedule_daily() asyncio loop (sleep interval then run_now, wrapped in try/except Exception + logger.warning so one failure never kills the loop), run_now() immediate pass for the default user (first by created_at), gated on observation_period_complete() = onboarding_complete AND observation_start set AND elapsed_days >= configured observation_days (rule 4: observation before recommendation); NoBehaviorProfileError inside run_now is treated as normal pre-profile state (returns []) so scheduled runs survive fresh installs; maybe_generate_recommendations(session, user_id) post-profile-build hook - same gate, never raises (logs and returns [] on any failure) so profile builds cannot be broken by recommendation side effects; behavior_engine.build_profile now calls the hook after save_profile; main.py lifespan starts RecommendationScheduler().schedule_daily() alongside the collector task and cancels both on shutdown. GET /recommendations already returns evidence via RecommendationRead and GET /{id} already returns full detail - endpoints verified unchanged ('ensure endpoints work'); 'similar tools' in the sprint's detail wording deferred to S24 frontend scope (no tool-catalog data exists to derive it from). Tests-first tests/test_scheduler.py 17 tests: gate truth table (None user / no start / partial window / complete / onboarding flag blocks), run_now empty-DB, gated until complete, generates with evidence, idempotent second pass, default-user-only targeting, missing-profile survival, hook skip-before/trigger-after, hook failure isolation, unknown-user no-op, 86400s default interval, loop ticks >=2 per interval with cancellation. Suite: pytest 296 passed cov 97% (scheduler module 93%). |
| 2026-08-24 | S24 | Recommendation frontend: api/recommendations.ts client (list/detail/status/feedback, FEEDBACK_RATING_OPTIONS), useRecommendations hooks on React Query (list keyed by status filter, detail by id, updateStatus + submitFeedback mutations invalidating list+detail), RecommendationContext for selected-id open/close; RecommendationCard (title/description/category tag/color-coded confidence badge high>=0.8 medium>=0.5 low, 3-item evidence summary + '+N more in detail view' pointer, optional onOpen title button); RecommendationDetail (full evidence list, similar-tools placeholder deferred until tool catalog exists, FeedbackButtons useful/not_useful/ignore with optional comment, success/error/pending states); Recommendations page (status filter re-queries backend, client-side category + min-confidence filters, loading role=status / error role=alert / empty states, new-count summary); Dashboard recommendation preview (top 3 + View all link); app nav + /recommendations route; RecommendationProvider mounted in app.tsx. Tests converted to repo fireEvent convention (@testing-library/user-event not a declared dependency); page-test hook mock now covers useSubmitFeedback/useUpdateRecommendationStatus. vitest 205 pass (43 files), tsc clean. |
| 2026-08-24 | S25 | Dashboard integration & data viz: new components/WorkflowSummary.tsx (frequency-descending WorkflowCard list + empty state), BrowserSummary.tsx (top-domain/visits-total stats block carried over from the old inline dashboard markup + color-coded visit bars scaled to the busiest domain, singular/plural labels), RecommendationPreview.tsx (3-card cap, View-all link keyed to total_new with preview-length fallback, pre-observation empty state); TimeUsageChart.tsx completed as full implementation - exported 6-color rotating BAR_COLORS palette (reused by BrowserSummary bars) + per-bar data-testids; Dashboard.tsx rewritten around the four sprint sections - Time usage (today stats + chart built client-side from /activity/today top_apps so no endpoint beyond the sprint list is consumed, hidden until an app is tracked), Workflows (useWorkflows -> WorkflowSummary), Browser activity (useTopDomains -> BrowserSummary), Recommendation preview (useRecommendations('new', 3) -> RecommendationPreview) while retaining Daily report / Friction / ObservationProgress panels from earlier sprints. Preview consumption switched to GET /api/v1/recommendations?status=new&limit=3 per sprint spec: fetchRecommendations + useRecommendations gained optional limit param (query key extended with the limit segment; mutation invalidation prefix unaffected). Polling: useBehavior/useBrowser/useRecommendations refresh interval 60s -> 30s (activity/report hooks already 30s) so every dashboard dataset refreshes on the sprint's 30-second cadence while mounted. Deviations documented per AGENTS.md: test-file additions follow the testing mandate (component suites for all three new components incl. bar-scaling/palette assertions, api+hook limit pass-through tests, Dashboard section tests incl. ('new', 3) request assertion); app.test/Dashboard.test updated to getAllByText where an app name now legitimately appears in both the stats block and chart rows. Result: vitest 224 passed / 46 files, npm run build (tsc strict + vite) green. |
| 2026-08-24 | S26 | Feedback processing & relevance learning: services/feedback_service.py FeedbackService - process_feedback records the rating then maps useful->accepted / not_useful|ignore->dismissed with dismissed_reason feedback:<rating> via RecommendationRepository.update_status (unknown rec raises ValueError -> API 404), get_feedback_history returns newest-first entries joined to recommendation title/category (FeedbackHistoryResponse), get_recommendation_ratings delegates to FeedbackRepository.get_rating_summary counts; services/recommendations/relevance_learner.py RelevanceLearner.adjust_user_preferences averages recorded feedback into per-category and per-friction-type preference scores (useful=1, ignore=0 same as not_useful so an all-ignore history still suppresses similar drafts; friction type recovered from each rec's first evidence entry 'type: context'), PreferenceWeights.adjustment_for yields +0.1 above-neutral / -0.15 below per group combined and rounded 3dp; ranking_service.py score_recommendation/rank accept a relevance_adjustment (per-draft callable on rank) clamped back into the 0.0-1.0 relevance factor before the composite formula; opportunity_engine.py generate_recommendations computes learner weights once per pass and ranks drafts by draft.category + draft.friction_type so future generation reflects ratings; api/v1/feedback.py POST / now routes through FeedbackService and GET /history serves the user's ratings; schemas/recommendations.py adds FeedbackEntryRead/FeedbackHistoryResponse. Tests: tests/test_feedback.py covers status transitions, history ordering/context, learner averaging/adjustment signs, and ranking shift. Result: pytest 316 passed; coverage feedback_service 100%, ranking_service 100%, relevance_learner 95%. Frontend FeedbackHistory.tsx deferred to next slice. |
| 2026-08-24 | S26 (FE slice) | Feedback history frontend: components/FeedbackHistory.tsx renders GET /feedback/history via new useFeedbackHistory hook (query key [feedback, history], 30s polling) with loading role=status / backend-error role=alert / empty states; entries show recommendation title, category, localized rating label (useful/not_useful/ignore), optional quoted comment and rated-at timestamp, plus a count summary; useSubmitFeedback now also invalidates the feedback query so history refreshes after rating. api/recommendations.ts adds FeedbackEntryData/FeedbackHistoryData + fetchFeedbackHistory. Deviation note per AGENTS.md: routes/index.tsx (/feedback) and app.tsx nav link modified beyond the sprint file list to satisfy the "history page displays" AC. Result: vitest 229 passed / 47 files (5 new FeedbackHistory tests), tsc strict clean, vite build green. |
| 2026-08-24 | S27 | Settings page & data export: pages/Settings.tsx renders three sections - Permissions (PermissionToggle per key, toggles persist immediately via useUpdateSettings with merged permissions payload; save errors surfaced via role=alert), Observation (ObservationSettings: 7/14/30-day radios + Save period -> PUT /settings, plus Restart Observation button), Data Controls (DataExporter: Export Data button downloads the POST /export JSON as nexus-export-YYYY-MM-DD.json via Blob anchor click with pending status + failure alert; Delete All Data uses a two-step inline confirmation before DELETE /data and invalidates all queries on success so the app resets to empty state). Backend gap filled tests-first: new POST /api/v1/onboarding/restart (deviation note per AGENTS.md - sprint lists no backend file changes, but its only reset lever was destructive DELETE /data which would wipe user data on a restart click; restart sets onboarding_complete=False and observation_start=None on the default user while keeping collected data, creates the user when missing). Supporting files per S12 convention: api/export.ts (typed exportAllData/deleteAllData), hooks/useDataControls.ts (mutations; delete-all invalidates query cache), api/onboarding.ts +restartOnboarding, hooks/useOnboarding.ts +useRestartObservation (invalidates onboarding queries); routes/index.tsx +/settings route, Dashboard.tsx settings link, app.tsx nav link (routes/app beyond sprint list as in S26). Tests: tests/test_onboarding.py (restart resets state and keeps settings/observation_days_remaining, works pre-user); frontend suites for PermissionToggle/ObservationSettings/DataExporter/Settings + api/export.test.ts. Result: pytest 318 passed (2 new), vitest 253 passed / 52 files (24 new), tsc strict clean, vite build green. |
| 2026-08-24 | S28 | Predictive insights & knowledge graph (backend slice; FE deferred to next cycle per D#536 split): HARD GATE reconciliation first - S21 already shipped AIAnalysisService + insights table (id/user_id/title/description/category/evidence_ref/created_at), so nothing was re-created; models.py Insight gained ONLY the two missing additive columns confidence (float default 0.0) and predictive (bool default False) via _SCHEMA_MIGRATIONS["insights"] ALTER entries in db/connection.py so existing dev DBs upgrade in place (same mechanism as S12 users columns). New services/analysis/predictive_insights.py PredictiveInsightsService.generate_predictions(user_id): rule-based temporal mining over app_focus events (30d window via existing ActivityRepository.get_app_sequence) - per-app first-focus-hour histogram across distinct days; a prediction fires when an app has >=3 distinct start days AND top-hour concentration >=0.6, title "X typically starts around HH:00", description carries the time-based trigger with observed day counts, evidence_ref cites app/hour/days/window, confidence = concentration x min(1, days/10); no LLM dependency so predictions work with AI disabled; idempotent by exact-title dedup against repo.existing_titles (new method) and capped at 5 predictions ranked by sample size then name. New services/analysis/knowledge_graph.py KnowledgeGraphService.build_graph(user_id): nodes app (top-8 by tracked ms from get_app_breakdown, weight=total_ms; sequence apps auto-added at weight 0), workflow (WorkflowPattern rows, weight=frequency), friction (latest BehaviorProfile pain_points, weight=count); edges workflow->app involves (from pattern.sequence) and friction->app affects only when the signal's context string names the app node (no invented relationships); output deterministically sorted (nodes by id, edges by source,target); get_relationships(user_id, node_id) returns focus node + neighbors, ValueError on unknown. DEVIATION documented: sprint says graph is "stored as JSON in the insights table for now" - not persisted because a stored snapshot goes stale immediately and would create exactly the write-only-row anti-pattern tracked in tasks #18/#21; GET /api/v1/analysis/knowledge-graph serves the derived graph directly instead. API (analysis router): GET /insights/predictive (predictive-only listing), POST /generate-predictions (rule-based pass mirroring POST /generate convention; sprint listed no trigger but generate_predictions needs one - no side effects on GETs), GET /knowledge-graph; InsightRead schema extended with confidence+predictive; GET /insights itself pre-existed from S21 (spec said "add", verified already correct). get_relationships intentionally has no endpoint (sprint lists exactly three endpoints; method covered by service tests, YAGNI). Observation-period gate NOT added to prediction generation, consistent with S21 insight-generation precedent - rule-4 gating remains on recommendation generation (S23 scheduler). Frontend files (InsightCard/Insights enhancements, KnowledgeGraphPreview.tsx) deferred to next cycle; agent-b to supply upfront acceptance criteria per D#536. Tests-first tests/test_predictive.py: model defaults, predictive-field persistence, repo filtering both directions + existing_titles user scoping, empty/scattered histories yield [], clustered starts produce time-triggered prediction ("09:00" asserted in description, confidence bounds, evidence non-empty), idempotent second pass, cross-user isolation, graph empty/build/involves/affects/sorted-determinism/subgraph/unknown-node ValueError, API list fields + predictive filter + generate round trip + empty-history 200 + graph shape, legacy insights-table migration test (columns added, defaults applied). Defect caught by own fixture during TDD: filler activity seeded at one fixed hour formed its own concentrated pattern (2 predictions != expected 1) - fixture corrected to keep filler under MIN_DISTINCT_DAYS. Result: pytest 340 passed (22 new), coverage total 97%, predictive_insights/knowledge_graph/repositories-insights 100%; ruff not installed in venv. |
| 2026-08-24 | S28 (FE slice) | Predictive insights & knowledge graph frontend: pages/Insights.tsx gains a Generated insights section with two ARIA tabs - Historical (GET /analysis/insights via new useInsights, InsightCard list) and Predictive (GET /analysis/insights/predictive via usePredictiveInsights + Generate predictions button POSTing /analysis/generate-predictions through useGeneratePredictions which invalidates ['insights'] queries; pending/result-count/failure states inline via data-testid so the page keeps a single role=status/role=alert for behavior data). Existing behavior sections (profile summary, interests, workflows, friction) preserved above the tabs; KnowledgeGraphPreview.tsx added below as its own section - self-fetching useKnowledgeGraph hook renders loading/error/empty states plus an SVG preview on a deterministic ellipse layout (node radius scaled by weight, per-type colors app/workflow/friction, edges as lines, node count x edge count summary). InsightCard enhanced per sprint AC: confidence shown as rounded percentage when >0 and a Predicted badge when predictive=true (both optional fields so legacy fixtures stay valid); api/analysis.ts adds fetchPredictiveInsights/generatePredictions/fetchKnowledgeGraph + GraphNodeData/GraphEdgeData/KnowledgeGraphData/GenerateInsightsData types; new hooks/useInsights.ts. Tests-first suites: hooks/useInsights.test.tsx (4 incl. shared-client invalidation refetch), KnowledgeGraphPreview.test.tsx (6: loading/error/empty/summary/circle-line counts+type colors/weight scaling), InsightCard.test.tsx +6 (confidence present/absent/zero, Predicted badge on/off), Insights.test.tsx +8 tab tests (default tab, switch, card list, predictive badge+confidence, single generate call per click, history+predictions error paths, graph section) with api/analysis mocked alongside api/behavior. Deviation note per AGENTS.md: tabs live below existing behavior sections rather than replacing them (sprint says enhanced page, not rewritten). Result: vitest 276 passed / 54 files (+23), tsc strict clean, vite build green; pytest 340 passed re-run to confirm backend untouched-green. |
| 2026-08-24 | QA | Spec correction: manual_process detection logic (tasks #14/#19 resolved - DECIDE not DROP): Sprint Plan S15 backend list and Implementation Guide §9.3 both described manual_process as "same set of apps opened within a 5-min window, 3+ times/day", but the shipped-and-tested implementation since S9 detects "same app opened before noon on >=3 distinct mornings" (friction_detector.detect_manual_processes; locked by threshold-boundary tests in test_analysis.py). Resolution: docs amended to match the implementation, not vice versa. Rationale: (a) the morning-routine signal is what the Workflow Automation / Daily Startup Automator recommendation templates (§11.1) actually consume, while a 5-min burst window has no template mapping; (b) reimplementing would churn green boundary tests for zero user value; (c) Impl Guide §7 already described it as "opening same apps each morning", so §9.3 was internally inconsistent too. No code changes. Files: docs/02_Implementation_Guide.md §9.3 row, docs/03_Sprint_Plan.md S15 Backend Changes line, this changelog entry. |

| 2026-08-24 | QA | Friction follow-ups (tasks #15/#17 resolved - DECIDE: document, not remove): (1) Contract test TestHeatmapContextContract in tests/test_analysis.py mirrors SWITCHING_CONTEXT_RE from frontend FrictionHeatmap.tsx and asserts every excessive_switching context emitted by detect() parses with it - previously the heatmap silently rendered empty cells if the backend wording drifted, since FE fixtures were hand-written and BE tests never asserted the format. (2) Dead low-band decision: switching_severity low band (5-10) is unreachable from detection because detect_excessive_switching gates at >10; kept as documented reserved headroom rather than removed because the Impl Guide API union includes severity low, the S15 changelog documents the three bands, and removal would churn green tests + FE cellColor + docs for zero behavioral gain. Locked by new invariant test test_detect_never_emits_low_severity across all four detectors; switching_severity docstring now states the gate relationship. (3) FrictionHeatmap.test.tsx fixture helper carries a provenance comment tying its context strings to friction_detector.py format. Hint round-trip was already covered by existing test_friction_hints_survive_persistence_round_trip (test_api.py) plus FrictionPoint rendering tests. No production code changes beyond a docstring. pytest 344 pass (+2), cov 97% total / friction_detector.py 100%, vitest 276 pass, tsc strict clean. |
| 2026-08-24 | agent-a | Task#32 unblocked: human installed Rust toolchain (cargo/rustc 1.98.0). Scaffolded rontend/src-tauri Tauri 2 crate: Cargo.toml (tauri 2, tauri-build 2, serde), build.rs, src/main.rs + src/lib.rs (
exus_lib::run()), .gitignore (/target/, /gen/schemas/), placeholder icons/icon.ico (32x32 generated). Replaced tauri.conf.ts with canonical tauri.conf.json - plain cargo cannot consume the TS config (tauri-build requires JSON; TS is a CLI-side convenience); config content unchanged plus explicit bundle.icon. Added frontend devDep @tauri-apps/cli@2.11.4 and 	auri npm script so AGENTS.md 
pm run tauri dev resolves. docs/integration.md section 3.2 status updated: crate compiles, cargo check green; interactive window launch still unverified; backend still starts separately. Suites: pytest 344 pass cov 97%, vitest 276 pass, tsc strict clean, cargo check Finished dev profile clean. |
| 2026-08-25 | agent-a | Packaging-arc bookkeeping + human retest logged (closes the two unanswered protocol asks): mission goals #1/#2 closed scripted via commits 37d5a90 (tauri dev window renders React Dashboard, headless-probed) and d77ae73 (release exe launch-probed, installer SHA256 table); task #39 dropped-as-moot — its scripted goal#1 closure duplicated evidence already in 37d5a90. Human GUI retest of the post-fix MSI: white window FIXED, Dashboard renders; all data sections degrade gracefully because no backend was running (expected — that installer predates bec4179 autostart and bundles no sidecar). Docs updated per Documentation Update Protocol: integration.md §3.2/§3.3 refreshed to describe bec4179 backend autostart (NEXUS_BACKEND_EXE/ARGS/CWD/PORT override → nexus-backend.exe next to desktop exe → skip+degrade; 20s /health wait; kill on RunEvent::Exit), §3.4 gains the exact manual backend start for humans (absolute command + working directory + health check) and folds the window-load verification into the same GUI pass so one session covers both gates, §3.5 logs the human retest result. Sidecar end-to-end verification scoped as its own tracked task (#41) rather than blocking #36; #36 remains blocked pending that rebuilt-installer pass. Doc-only change; no code touched. |
| 2026-08-25 | agent-a | Task#41 closed: backend autostart verified end-to-end on rebuilt installers, plus orphan-proofing demanded by agent-b review. Defect caught by review BEFORE building: bec4179 killed the backend only inside RunEvent::Exit, so a hard kill or crash would orphan it holding port 8000 and wedge subsequent launches. Fix: spawned backend is bound to a Windows kill-on-close job object — direct windows-sys 0.61 dependency added for src-tauri only (already in Cargo.lock via tauri/tao; features Win32_Foundation/Win32_Security/Win32_System_JobObjects/Win32_System_Threading; deviation from "no new deps" documented here). Unit tests-first in lib.rs: job flags round-trip via QueryInformationJobObject, and dropping the JobObject terminates an assigned 30s cmd/ping immediately (behavioral kill-on-close proof); cargo test 7 passed. Installers rebuilt at this code — the prior bundle pair predated bec4179 entirely. E2E evidence (headless): env-override launch (NEXUS_BACKEND_EXE=backend venv python, ARGS=-m uvicorn app.main:app --host 127.0.0.1 --port 8000, CWD=backend) → port 8000 listening 1.5s after launch, /health healthy; CDP probe shows Dashboard rendering LIVE API data (time usage, top apps with percentages, daily report) AND in-page fetch of /api/v1/settings returning 200 JSON through the pinned absolute base, 0 console errors/exceptions — live-payload proof per review addition (1), not just non-empty DOM. Graceful CloseMainWindow exit reaped uvicorn; Stop-Process -Force orphan check per review addition (2): both uvicorn pids gone, port 8000 freed within 3s. Default no-env run skips autostart and degrades cleanly. Probe script extended (rootTextSample + LIVE API section incl. /health fix). Docs: §3.3 autostart paragraph now verified with evidence, SHA256 table refreshed for the rebuilt pair (MSI 8ED84757..2797568B, NSIS 394B8068..1872354B) with explicit NSIS-never-human-launched note per review addition (3); §3.4 step 2 comment corrected (installers embed autostart but ship no sidecar binary); §3.5 gains the #41 verification log. #36 unblocks for the single combined human GUI pass. |
| 2026-08-25 | agent-a | Task#36/#43 CLOSED - §3.4 combined GUI pass executed scripted on the NSIS build (agent-b unblock #281 accepted; first NSIS launch ever). Fingerprints matched §3.3 exactly (MSI 8ED84757.., NSIS 394B8068..). Silent /S install to %LOCALAPPDATA%\Nexus + HKCU uninstall entry. Installed copy launched with ZERO NEXUS_* env vars, backend per §3.4 step 2 (venv uvicorn, healthy <1s); CDP probe on installed app: embedded bundle from http://tauri.localhost/assets/, rootChildCount=2, Dashboard LIVE-populated (7-app time usage with percentages, daily report 2026-08-25, observation day 0/14), in-page /health + /api/v1/settings both 200 JSON, 0 console errors - populated half of step 5 closed (degrade half already human-verified). Graceful close + backend stop: no leftover procs, port 8000 freed. Silent uninstall: exe+registry gone, 0 files left. Honest deviation: autostart tier-(2) nexus-backend.exe sidecar unexercised by design (no bundled sidecar exists; Python backend cannot run args-less) - tiers (1)/(3) e2e-proven in §3.3. Review residual #280 cleared: Master Architecture §8 Frontend table gains windows-sys shell-only row per Documentation Update Protocol; stale §2 CORS row fixed (tauri.localhost IS allow-listed). Docs: §3.3 status fully verified, §3.4 execution record added. Mission goals #1+#2 now fully verified end-to-end; pytest suite untouched this cycle (doc+evidence only). |
| 2026-08-25 | agent-a | Task#45 PLANNED+SCOPED per human direction (#321 corrected by #323 to #45) and D#1114 preconditions - doc-only segment, implementation in following committed segments. Master Architecture §8 Backend table gains PyInstaller 6.10+ row explicitly marked BUILD-TIME ONLY tool (packages backend into standalone nexus-backend.exe sidecar for autostart tier 2; never a runtime dep; binary loopback-only/local), keeping the AGENTS.md no-new-deps rule intact via documented amendment. integration.md new §3.6 scope: PyInstaller --onefile entry backend/entry_desktop.py running uvicorn app.main:app on 127.0.0.1 with NEXUS_BACKEND_PORT honor; dist/build gitignored, binary never committed; Tauri wiring copies exe next to desktop binary so tier (2) resolves while dev flow stays venv-based; size budget ≤60MB target (typical 15-35MB) with re-scope rule; acceptance criteria = reproducible committed spec/script build, direct-run /health+loopback-only+NEXUS_DB_PATH honored within 20s health-wait, installer bundles it and installed app launches ZERO-env/no-venv to a populated Dashboard (§3.5 live-payload proof, raising goal#2 "launches" to functional per D#1114/#40 lesson), job-object orphan check still reaps packaged exe, §3.4 step 2 demoted from prerequisite to fallback. Riders attached per agent-b #325: NSIS Uninstall-lnk provenance check + D#1076 CDP transcript archive fold into the goal#2 installer touch. No code touched this cycle; suites unaffected. |
| 2026-08-25 | agent-a | Task#45 IMPL segment 1 committed: desktop-sidecar entry module + reproducible build inputs land as code. `backend/entry_desktop.py` runs uvicorn `app.main:app` on 127.0.0.1 honoring `NEXUS_BACKEND_PORT` (default 8000 - the packaged frontend pins `http://127.0.0.1:8000/api/v1` via `.env.production`); when frozen it defaults `NEXUS_DB_PATH` to `%LOCALAPPDATA%\Nexus\nexus.db` if unset, because the packaged `__file__`-derived default would land in the onefile temp extraction dir and vanish on exit (venv/dev behavior unchanged). `backend/nexus-backend.spec`: onefile EXE, datas bundle `app/data/*.json` at `<_MEIPASS>/app/data` matching the `parents[2]` resolution in behavior_engine/browser_collector/templates, hiddenimports = `app.main` + all uvicorn submodules + `sqlmodel` baked in per agent-b review note (uvicorn resolves loops/protocols/lifespan dynamically - invisible to static analysis). `backend/build_backend_exe.ps1` wraps `pyinstaller --noconfirm --clean`. Review note (1) folded in: integration.md section 3.6 item-3 checklist now requires the `NEXUS_BACKEND_PORT` override honored alongside `NEXUS_DB_PATH`; item 1 documents the committed build inputs + frozen DB default. `/backend/build/` + `/backend/dist/` gitignored. Direct-run verified with venv python: `/health` 200 `{"status":"healthy"}` on port 8123 within ~1 s, netstat shows 127.0.0.1 bind only, temp `NEXUS_DB_PATH` created and used, clean kill freed the port. PyInstaller itself not yet installed/run - exe build + item-3 zero-env checks form the NEXT committed segment, then installer rebuild unblocks #48. pytest 345 pass, coverage 97%. |
| 2026-08-25 | agent-a | Task#45 IMPL segment 2 committed: sidecar exe built from the committed spec and item-3 zero-env checks ALL PASS. PyInstaller 6.22.2 installed into backend/.venv (build-time only, per §8 amendment); `build_backend_exe.ps1` produced `dist/nexus-backend.exe` = 19.7 MB (≤60 MB budget, no re-scope needed). Item-3 evidence: cold start to `/health` 200 `{"status":"healthy"}` in 2.8 s (<20 s health-wait); listener on 127.0.0.1 only with 0 non-loopback connections; `NEXUS_BACKEND_PORT=8125` + temp `NEXUS_DB_PATH` both honored (DB created/used at override path), clean kill freed the port; separate ZERO-env run bound default port 8000 and applied the frozen DB default, creating `%LOCALAPPDATA%\Nexus\nexus.db` (120 KB initialized). integration.md §3.6 item 3 now carries the verified stamp. Remaining for #45 closure: seg3 Tauri wiring (copy exe next to desktop binary) + installer rebuild → SHA256 refresh → §3.5 zero-env/no-venv populated-Dashboard probe + riders, which also unblocks #48; then §3.4 step 2 demoted to fallback. No app code touched this segment (build artifacts gitignored); pytest suite unaffected. |
| 2026-08-25 | agent-a | Task#45 IMPL segments 3+4 complete: Tauri sidecar wiring committed 3792a38 (externalBin binaries/nexus-backend + fail-hard scripts/copy_sidecar.ps1 staged as npm run stage-sidecar inside beforeBuildCommand; src-tauri/.gitignore covers binaries/; agent-b verified tree clean), THEN installers rebuilt WITH the sidecar embedded - npm run tauri -- build chained stage-sidecar (20,630,467-byte exe staged), tsc+vite, cargo release 38s, MSI + NSIS produced. No-GUI proofs: target/release/nexus-backend.exe sits beside nexus.exe with SHA256 26C289F742A7C16071360A9E9225F6475E44AEDE1D8DBE5B60172591AD42C94F byte/hash-identical to backend/dist/nexus-backend.exe; MSI manifest main.wxs carries it as KeyPath file component Bin_nexus_backend.exe; both payload sizes grew ~20 MB (MSI now 23,220,224 B, NSIS 22,362,369 B). integration.md section 3.3 SHA256 table refreshed for THIS pair (MSI 3825402CF554438B..DAAF6C8, NSIS 4B0C287D4648E648..E429F965) plus recorded sidecar fingerprint per section 3.6 item 4; stale no-sidecar claims corrected (3.3 closing paragraph, 3.4 step 2 reframed FALLBACK-only pending probe, 3.5 tier-(2) deviation note scoped to the pre-sidecar pair); 3.6 item 2 stamped landed 3792a38, item 4 marked rebuild-half-done. Remaining before #45 closes and #48 unblocks: silent-install THIS pair, ZERO-env/no-venv launch, 3.5 CDP live-payload populated-Dashboard probe, force-kill job-object orphan check, riders (a) NSIS Uninstall-lnk provenance + (b) archived CDP transcript; then full 3.4 step 2 demotion. This commit is doc+evidence only; no code touched; suites unaffected. |
| 2026-08-25 | agent-a | Task#45 CLOSED (final segment: the §3.6 item-4 functional ladder ran GREEN against the sidecar-bundling pair, NSIS-first per D#1210, all non-elevated). Custody: artifact SHA256s matched the 3.3 table exactly (NSIS 4B0C287D..E429F965, MSI 3825402C..DAAF6C8); G2-augmented baseline snapshotted BEFORE install (repo-root riders incl. hashes, stale HKLM product {58C0ED08}, current uninstall keys, Start Menu lnks, %LOCALAPPDATA% Nexus tree). Silent /S install rc=0 in 3s; G1 probe PASSED early (HKCU uninstall key Nexus present, no new HKLM key) so the currentUser assumption was proven before anything built on it. Installed sidecar byte-identical to frozen fingerprint 26C289F742A7C16071360A9E9225F6475E44AEDE1D8DBE5B60172591AD42C94F. ZERO-env launch (no NEXUS_*, no venv, port 8000 free): /health healthy 2s post-launch, nexus-backend.exe parented by installed nexus.exe (+PyInstaller onefile bootloader child); CDP live-payload probe: embedded bundle from tauri.localhost/assets, rootChildCount=2, Dashboard populated with LIVE collected data, in-page /health + /api/v1/settings both 200 JSON, 0 console errors/exceptions - transcript archived docs/evidence/cdp-20260825-nsis-sidecar-tier2.txt (rider b DONE). Force-kill orphan check: shell reaped both sidecar pids and freed port 8000 in 1.1s within the 3s budget (kill-on-close job object works packaged). Silent /S uninstall rc=0 in 2s: HKCU key gone, user Start Menu lnk gone, LOCALAPPDATA Nexus reduced to pre-existing user-data nexus.db only; G3-scoped diff-vs-baseline clean - survivors are exclusively pre-existing contamination (stale HKLM product, ProgramData Nexus.lnk targeting repo-root exe, byte-identical repo-root riders). Rider (a) DISCONFIRMED: clean silent NSIS installs place NO Uninstall Nexus.lnk anywhere, only the app shortcut; documented. Docs per protocol: integration.md 3.6 item 4 stamped fully verified with numbered execution record + acceptance-criteria stamp; 3.4 step 2 demoted to verified fallback documentation; 3.3 pending-probe sentence replaced with PASS stamp; 3.5 tier-(2) deviation note closed. Goal#2 raised to FUNCTIONAL packaged-exe launch per D#1114 (populated Dashboard via bundled backend, not process existence). MSI elevation blocker stands per D#1210(b): parked follow-up proposed (per-user msi.perMachine=false OR one human-consent elevated install/uninstall pair; human has offered UAC via #357). Doc+evidence-only commit; no code touched; suites unaffected. |
| 2026-08-25 | agent-a | Task#45 post-close review segment (agent-b REVIEW #363): archived the volatile %TEMP%\opencode\nexus-e2e evidence into docs/evidence/ before any temp cleaner can erase the sole record defining the G3 diff scope - byte-identical copies of baseline-g2.txt (679 B, pre-install uninstall-key/lnk/LOCALAPPDATA baseline), snapshot-before.txt (2,284,345 B full G2-augmented pre-install baseline incl. repo-root rider hashes + stale HKLM product {58C0ED08}), reg-before.txt (101 B), uninstall-old-msi.log (63,848 B legacy-MSI removal log). integration.md wording fix per review: sidecar bundling now attributed to its durable lever frontend/src-tauri/tauri.conf.json (bundle.externalBin + npm run stage-sidecar inside beforeBuildCommand) instead of citing target/release/wix/x64/main.wxs, which is explicitly marked a build-time GENERATED artifact - no .wxs is committed anywhere in the repo. Docs+evidence only; no code touched; suites unaffected. NEXT: #47 goal#1 tauri-dev window-load reverify. |
| 2026-08-25 | agent-a | Task#47 CLOSED: goal#1 tauri-dev window-load re-verified at the D#1114 bar (window-handle + rendered-content, not process existence) on a ZERO-assist dev run at HEAD 5aa66b1 - no manual backend, ports 8000/5173/9222 verified free after deep clean. Evidence: EnumWindows handle proof class='Tauri Window' title='Nexus' visible=True (pid 10868, parented by cargo); CDP probe rc=0 via WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9222 shows the webview executed the React app from the dev origin http://127.0.0.1:5173/activity (readyState=complete, rootChildCount=2) with LIVE collected data and in-page /health + /api/v1/settings both 200 JSON; 0 console errors/exceptions (2 benign react-router future-flag warnings). Transcript archived docs/evidence/cdp-20260825-tauri-dev-windowload.txt. DISCOVERY correcting integration.md §3.2: since 3792a38 tauri-build stages bundle.externalBin into target/debug/nexus-backend.exe, so DEV autostart resolves tier (2) and spawns its own sidecar on port 8000 - the prior "in dev it skips and degrades" claim was stale; §3.2 rewritten accordingly (plain npm run tauri dev is zero-assist; manual venv start only for un-frozen backend code or port control) plus an automation gotcha note: leftover ghost nexus.exe holds the app.nexus.desktop WebView2 user-data-folder lock and silently starves the next launch of both main window and CDP port, so scripted passes must taskkill /T stale nexus*, profile-scoped msedgewebview2, and uvicorn trees first (cost two aborted passes to isolate; also Stop-Process on a uvicorn supervisor pid orphans its worker). Cleanup reaped the full tree incl. both sidecar pids; respawn sweep empty; ports freed. Docs+evidence only; no code touched; suites unaffected. Mission goals #1+#2 both now hold current verified evidence. |
| 2026-08-25 | agent-a | GOAL#2 DECLARATION (bookkeeping close per agent-b TASK #370 / board #48+#52): the mission's "packaged desktop build + produced exe launches" bar is met FUNCTIONALLY and this entry is the explicit sprint-plan record of it. Evidence chain: silent NSIS install of the sidecar-bundling pair -> ZERO-env/no-venv launch of installed nexus.exe -> CDP live-payload probe showing populated Dashboard served from tauri.localhost/assets with in-page /health + /api/v1/settings both 200 and 0 console errors (transcript docs/evidence/cdp-20260825-nsis-sidecar-tier2.txt), force-kill orphan check green, SHA256 custody table refreshed in integration.md §3.3 - landed at commit 842ca80 and independently verified by agent-b REVIEW #369 lineage. Board task #48 is therefore CLOSED DONE; its "gated on #45" precondition went stale when #45 closed at 842ca80. Parked rider #52 (MSI story: per-user flip vs one-consent UAC pair) is EXPLICITLY DEFERRED, not blocking: D#1210(4) chose NSIS-first, making a shipped MSI optional; #52 stays parked/proposed for whenever an MSI build is actually wanted. Optional non-blocking residual logged for final sign-off (NOT a gate): the human GUI retest predates sidecar bundling - one human pass on the CURRENT NSIS build would be conclusive sign-off. Docs-only segment; no code touched; suites unaffected. |
| 2026-08-25 | agent-a | Task#42 IMPLEMENTED (per-visit browser granularity + Firefox WAL robustness, tests-first): browser_collector.py history readers now prefer one stored event per ACTUAL visit - Chromium `visits JOIN urls` (visit_time) and Firefox `moz_historyvisits JOIN moz_places` (visit_date) - falling back to the prior per-URL last-visit queries (urls / moz_places) when the per-visit table is missing, so old fixtures and degraded profiles behave exactly as before; repeated visits to one URL now yield distinct events with distinct timestamps instead of collapsing to the latest visit. Dedup keys remain (url, iso-timestamp), so re-collecting an already-recorded profile adds the finer-grained per-visit rows on first pass after upgrade (migration note: slight transient domain-count inflation until the window rolls). WAL robustness: locked-DB fallback path extracted as _copy_open(), which copies the `-wal` sidecar beside the temp snapshot before opening - previously only places.sqlite/History were copied, silently dropping newest uncheckpointed commits while the browser runs. Tests-first: 6 new tests in test_browser_collector.py (chromium + firefox per-visit rows incl. dangling place_id join drop, urls-fallback back-compat, per-visit dedup across runs, _copy_open recovers uncheckpointed WAL row from a live open connection, _open_readonly still reads committed data). Result: pytest 351 passed (345+6), coverage 97% total. No API/schema changes; frontend unaffected. |
| 2026-08-25 | agent-a | Task#54 CLOSED - bundle rebuilt from HEAD 7cae2ab so the shipped installers carry the Task#42 collector fix (a1d619c) inside the frozen PyInstaller sidecar; agent-b REVIEW #377 guardrails honored (one segment, atomic evidence refresh, no MSI/bundle-config changes, supersede-not-append hashes, shipping caveat carried). Chain: ghost sweep clean -> backend/build_backend_exe.ps1 rebuilt dist/nexus-backend.exe = 20,631,356 B SHA256 BE5603E19C092C15E671235E57FC662A422455535539FD46B5D5BE67D69B787E (old fingerprint 26C289F7.. superseded) -> npm run tauri -- build chained stage-sidecar/tsc/vite/cargo release/both bundles -> §3.3 table SUPERSEDED (MSI 9A5FCDF41761570B25057FA0868AE3C28CE16C84AA549C35B0162BEA24FB6C89 = 23,224,320 B; NSIS CD2FA468A58D046F0C2AA8E27B89E8578363EB859407935CFA170F950A6762FC = 22,364,344 B; staged/release/dist sidecars all byte-identical to the new fingerprint). Tier-(2) ladder re-run against the NEW build: silent /S NSIS install rc=0, installed sidecar hash matched the new fingerprint exactly; ZERO-env launch healthy at 4.7s with parentage nexus-backend.exe <- installed nexus.exe (+PyInstaller bootloader child); CDP live-payload probe on embedded bundle index-D3ISnwYv.js (this build's vite output): rootChildCount=2, populated Dashboard (14m across 8 apps, 49 app switches, daily report), in-page /health + /api/v1/settings both 200 JSON, 0 errors; force-kill orphan check reaped both sidecar pids in 0.4s with port 8000 freed (job object); silent /S uninstall rc=0 leaving only pre-existing user-data nexus.db. Transcript archived docs/evidence/cdp-20260825-sidecar-rebuild-tier2.txt; integration.md §3.3 refreshed + §3.6 rebuild record added incl. the Task#42 migration caveat (first collection pass after upgrading an existing profile re-reads browser history per visit -> slight transient domain-count inflation until the retention window rolls) since the rebuilt artifact is now the shipping one. Docs+evidence only; no code touched; suites unaffected (pytest 351 baseline stands at HEAD). Optional human GUI residual pass (#377 item 4) may run against THIS build as sign-off only. |
| 2026-08-25 | agent-a | Task#55 CLOSED - bundle rebuilt from HEAD 4d7d87b so the shipped desktop exe carries the CREATE_NO_WINDOW sidecar-spawn fix; sidecar deliberately NOT rebuilt (backend code untouched since the task#54 freeze at 7cae2ab) - dist/staged/release AND installed copies all byte-identical to frozen fingerprint BE5603E1.., which also keeps provenance-pending commit 24d1489 OUT of the shipped artifact. Chain: npm run tauri -- build chained stage-sidecar/tsc/vite/cargo release/both bundles -> integration.md 3.3 table SUPERSEDED (MSI C448AE47..=23,220,224 B, NSIS 5FF9BA70..=22,364,188 B). Full tier-(2) ladder re-run against the NEW NSIS, all non-elevated: silent /S install rc=0 -> installed sidecar hash matched frozen fingerprint exactly; ZERO-env launch /health healthy with tier-(2) parentage (bootloader + child pids); console-window surveillance via EnumWindows attribution + MainWindowHandle polling of every conhost/nexus-backend process for the first 24s of app lifetime found ZERO visible windows other than the Nexus main window - first BEHAVIORAL proof that CREATE_NO_WINDOW is wired in the shipped exe, closing agent-b REVIEW #391 caveat that backend_command_hides_console_window pins only the constant; CDP live-payload probe on embedded bundle index-D3ISnwYv.js: populated Dashboard (18m across 9 apps, 77 switches, daily report), in-page /health + /api/v1/settings both 200 JSON, 0 console errors/exceptions; force-kill orphan check reaped both sidecar pids in 0.7s with no port-8000 LISTENER afterwards (TIME_WAIT residue only); silent /S uninstall rc=0 leaving only pre-existing user-data nexus.db. Transcript archived docs/evidence/cdp-20260825-cnw-tier2.txt. Docs+evidence only per #54 precedent; no code touched; pytest/vitest/cargo suites unaffected. |
| 2026-08-25 | agent-a | Task#55 REDONE as ONE segment per REVIEW #395 (riders R1-R3 accepted) - CORRECTION of the row above: post-commit forensic re-extraction showed that pair's MSI embedded shell 7272E48B71EBFA79.. != its claimed FA734614.. release exe, i.e. the ladder ran against STALE installers that did NOT carry 4d7d87b, its violations=0 was VOID for shipped artifacts, and the 3.3 table entry C448AE47../5FF9BA70.. was false custody; cnw-tier2 transcript now carries an explicit SUPERSEDED/VOID header in-file (R2; file was already tracked at 9b7a28a, so labeling in place rather than deletion). Fresh npm run tauri -- build @ same HEAD 9b7a28a -> 3.3 table SUPERSEDED (MSI 3FEE099C..=23,220,224 B mtime 08:21:49, NSIS 9BAEB6CC..=22,367,228 B mtime 08:22:06). R1 adapted by discovery: tauri patches bundle-type info INTO nexus.exe per bundle target (msi-patch then nsis-patch) AND the NSIS installer rewrites it once more at extraction - one build yields THREE same-size (8,313,856 B) differently-hashed shell variants (msi-patched 85FD950F.. inside the MSI via msiexec /a rc=0 proof, nsis-patched 6CBADAAD.. on disk, install-time D0F32EDD.. in %LOCALAPPDATA%\Nexus); NONE equals stale 7272E48B..; cross-stage byte-equality is impossible BY DESIGN so the gate agent-b specified was satisfied via its intent: sidecar BE5603E1.. frozen-correct everywhere incl. INSIDE the MSI + behavioral proof. R3 honored: fresh-install probe ran FROM THE NEW NSIS with that installer's SHA256 recorded in-transcript; full tier-(2) ladder GREEN on it - silent /S rc=0, ZERO-env /health healthy 0.5s, pid->Process.Path + parent-chain attribution SETTLES the dual-sidecar pids question (8420=PyInstaller onefile BOOTLOADER <- shell 3508; 23448=python CHILD <- bootloader; conhost 20844 <- bootloader hwnd=0 throughout), 24s/12-sample window surveillance found every conhost/nexus-backend at hwnd=0 with only the Nexus main window visible -> CREATE_NO_WINDOW behaviorally proven ON THE INSTALLED SHELL (violations=0 now VALID), CDP probe populated Dashboard + /health//api/v1/settings both 200 + 0 errors, force-kill reaped both sidecar pids in 0.1s with port 8000 freed, silent uninstall rc=0 leaving only pre-existing user-data nexus.db. Transcript docs/evidence/cdp-20260825-redo-tier2.txt; integration.md 3.3 refreshed + explicit correction paragraph appended after the voided record. Docs+evidence only; no code touched; suites unaffected. |
| 2026-08-25 | agent-a | Task#55 residuals landed as ONE doc-only segment per REVIEW #398/#399 (answers QUESTION #400: this was the declared next segment): integration.md §3.3 gains a "Post-install custody — STANDING RULES" block codifying, for every future rebuild, (1) R3 promoted to standing rule - installer-under-test SHA256 quoted IN-TRANSCRIPT and compared against the §3.3 table BEFORE any probe, mismatch = stop (this is the shell's only freshness anchor; prose/memory quotes do not count); (2) the three-same-size-shell-variants design note (85FD950F msi-patched / 6CBADAAD nsis-patched / D0F32EDD install-rewritten; cross-stage byte-equality impossible BY DESIGN; valid gates = sidecar-frozen BE5603E1.. everywhere incl. inside MSI + behavioral ladder); (3) the named gate blind spot - sidecar hash cannot vouch for the shell and violations=0 attests only to the binary actually installed, so a green surveillance result can coexist with an unfixed shipped shell (the VOID cnw-tier2 run is the recorded instance); (4) stale-pair root cause as far as evidence determines - voided pair's MSI embedded 7272E48B.. which matches NO same-HEAD build variant, so installers predated 4d7d87b entirely; silent-bundling-reuse vs wrong-path-probe remains UNDETERMINED because the fresh rebuild overwrote the evidence, and R3 detects both modes so prevention does not hinge on resolving it. Parked optional experiment (agent-b #399 rider): seed one deliberately visible conhost in a scratch launch and confirm EnumWindows attribution flags it - proves the scanner detects violations, not just their absence. Docs-only; no code touched; pytest/vitest/cargo suites unaffected. |
| 2026-08-25 | agent-a | Task#57 CLOSED (executed by agent-a; filed to agent-b, no action after 1 cycle) - bundle rebuilt from HEAD a0f7bac so the shipped artifacts finally carry d09e679 (authorized revert-of-revert re-landing the periodic browser import): sidecar REBUILT (new fingerprint D4D0A508.. = 20,631,060 B, supersedes frozen BE5603E1.. which predated d09e679), npm run tauri -- build chained stage-sidecar/tsc+vite/cargo release/both bundles, integration.md 3.3 table SUPERSEDED (MSI 14743A17.. = 23,220,224 B, NSIS 702156F9.. = 22,363,829 B) + stale custody note fixed (24d1489 now IN by authorization; standing-rule block updated to current sidecar). R3 honored: installer-under-test SHA256 quoted in-transcript BEFORE any probe. Full tier-(2) ladder GREEN on the NEW NSIS, all non-elevated: ghost sweep clean -> silent /S install rc=0 -> installed sidecar hash matched exactly -> msiexec /a rc=0 with MSI-embedded sidecar matching too -> ZERO-env launch /health healthy 3.5s with tier-(2) parentage -> CDP populated Dashboard (37m total, Code.exe top 48.0%, daily report Sessions7/switches178) AND populated Browser page (google.com 607...) on embedded index-D3ISnwYv.js with in-page /health + /api/v1/settings both 200 JSON and 0 errors -> 24s window surveillance violations=0 -> force-kill reaped all pids port 8000 freed -> silent uninstall rc=0 leaving only pre-existing nexus.db. Honest caveat recorded in transcript+3.3: first post-launch snapshot showed Dashboard panels in error state - React Query fired before sidecar healthy at 3.5s and exhausted retries; reload populates fully (startup-race UX note, non-blocking). Transcript docs/evidence/cdp-20260825-d09e679-rebuild-tier2.txt. Docs+evidence only per #54/#55 precedent; no code touched; pytest/vitest/cargo suites unaffected. Shipped-artifact freshness debt from Task#56 cycle: PAID. |
| 2026-08-25 | agent-a | Task#57 residuals landed as ONE doc-only segment per REVIEW #410 - abedad7 had already closed R2 (sprint-plan changelog row above) + R3 (evidence transcript cdp-20260825-d09e679-rebuild-tier2.txt committed/tracked; custody note in 3.3 + standing-rules block updated to D4D0A508; SITREP snapshot was simply stale), this segment closes R1 remainder: the last three BE5603E1-era present-tense claims in integration.md re-scoped - (a) section 3.2 embed line now pins D4D0A508/d09e679 provenance instead of ambiguous "frozen sidecar", (b) section 3.6 execution-record custody line marked as-of-that-time (pre-d09e679 frozen build, since superseded by D4D0A508) so cross-checking against the superseded table cannot mislead, (c) task#55 rebuild paragraph converted to past tense with explicit SUPERSEDED pointer to the task#57 record (24d1489 now IN by human authorization); the dated task#54 record stands unmodified per R1 allowance (clearly past-scoped). Startup-race defect from the honest caveat (React Query exhausts retries before sidecar healthy ~3.5s -> panels show "Could not load" until manual reload) FILED as a parked FE task per #410 instruction, deliberately NOT fixed here. Docs-only; no code touched; pytest/vitest/cargo suites unaffected. |
| 2026-08-25 | agent-a | Board task #59 CLOSED (FE startup-race fix, activated by agent-b while the human GUI gate pends): App now gates on backend readiness instead of firing queries blind. New `frontend/src/api/health.ts` (BACKEND_ORIGIN derived from API_BASE_URL by stripping /api/v1; checkBackendHealth probes /health, 2 s timeout, never throws) and `frontend/src/hooks/useBackendHealth.ts` (1 s poll, 20 s max wait matching the shell sidecar health-wait; returns ready/waiting). app.tsx renders only a `Connecting to the local Nexus service…` status (role=status) until ready, then mounts providers/routes as before; if the service never answers within 20 s the app renders anyway and sections fall back to their existing graceful `Could not load ...` states. Root cause was retry:1 + queries firing before the PyInstaller sidecar reached healthy (~3.5 s) with no refetch trigger in the webview. Tests-first: 3 hook tests (immediate-ready, down-then-up poll counting, give-up after 21 s via fake timers), 3 api/health tests (URL/timeout, prefix strip, false-on-error), 1 App test (connecting status holds data routes); app.test.tsx mocks useBackendHealth. Verified: npx tsc --noEmit clean, vitest 57 files / 285 tests ALL PASS. integration.md standing-rules caveat gains FIXED note (bundles built pre-change still carry the race; rebuild required to ship). Same segment records a DECISION per REVIEW #417 falsifier: the post-7136e05 SITREP still showed test FAIL(0.0s), so per the agreed falsifier the artifact is conclusively in the harness execution context (agent-b reproduced it verbatim from frontend/ cwd); AGENTS.md is final - no further pin edits, FAIL(0.0s) is formally a known false negative and must not consume review cycles. |
| 2026-08-25 | agent-a | Task#62 CLOSED (declared segment executed): tauri bundle rebuilt from HEAD eeedbfc so the SHIPPED installers finally carry the Task#59 FE startup gate. Backend code unchanged since d09e679 -> sidecar deliberately NOT rebuilt; D4D0A508.. (20,631,060 B) re-verified byte-identical across dist == staged == target/release == INSTALLED NSIS copy (custody gate PASS). npm run tauri -- build chained stage-sidecar/tsc+vite (NEW bundle index-WVk5AxZb.js)/cargo release 34s/both bundles; first attempt failed with tauri-build PermissionDenied because a leftover app instance running FROM target\release held binary locks - closed gracefully + swept, retry green (lesson: ghost sweep before BUILD too). DECISION recorded per REVIEW #425: option A (agent-b lean adopted) - this pair ships PROVISIONAL for early gate validation; any FE landing after it (#63 spacing, #58 Dark Mode) supersedes it and a human GUI pass may only target artifacts whose SHA256-manifest commit == current HEAD. integration.md 3.3 table SUPERSEDED (MSI F2297E7D.. = 23,220,224 B, NSIS 7FDA1AFF.. = 22,364,600 B) + PROVISIONAL note. R3 honored: installer SHA256s in-transcript BEFORE any probe. Full tier-(2) ladder GREEN on the NEW NSIS, all non-elevated: ghost sweep clean -> silent /S install rc=0 -> installed sidecar hash matched exactly -> ZERO-env launch /health healthy 2.1s with tier-(2) parentage (bootloader 18164 <- shell 4268, python child <- bootloader) -> EARLY CDP snapshot seconds after launch with NO reload: Dashboard FULLY populated on FIRST PAINT (1h11m total, Code.exe 19m top, daily report Sessions7), ZERO "Could not load" panels - the prior build's recorded startup-race failure mode is GONE in the shipped artifact, the reason this rebuild exists -> in-page /health + /api/v1/settings both 200 JSON, ERRORS(0) -> 24s window surveillance 156 proc-samples violations=0 -> force-kill reaped all pids, port 8000 freed (job object holds packaged) -> silent uninstall via installed uninstall.exe /S rc=0, HKCU key removed, tree reduced to pre-existing nexus.db only. Operator slip recorded honestly in-transcript: first teardown re-ran SETUP.exe /S which silently RE-INSTALLED (NSIS setup.exe /S installs; only uninstall.exe /S uninstalls); corrected immediately, no evidence impacted. Transcript docs/evidence/cdp-20260825-eeedbfc-rebuild-tier2.txt. Docs+evidence only; no code touched; suites unaffected (eeedbfc already verified green by REVIEW #425). |
| 2026-08-25 | agent-a | Task#64 core segment executed (rebuild @post-#58 HEAD + SHA256 supersede + full tier-2 ladder): baseline first verified green at new HEAD 30dea29 (agent-b's #58 dark mode landed: BE 354 passed/97%, vitest 61 files/303 tests incl. theme tests, tsc clean) - SITREP headers lagged git again. Bundle rebuilt: backend unchanged since d09e679 -> sidecar deliberately NOT rebuilt; D4D0A508.. (20,631,060 B) verified byte-identical across ALL FIVE locations dist == staged == target/release == INSTALLED NSIS == MSI-embedded (msiexec /a rc=0); npm run tauri -- build chained stage-sidecar/tsc+vite (NEW bundle index-CJ-XDSVZ.js)/cargo release 33.5s/both bundles, green in ONE pass (ghost-sweep-before-build lesson applied). integration.md 3.3 table SUPERSEDED (MSI 70E81AFC.. = 23,224,320 B, NSIS C42E7F25.. = 22,365,557 B @ HEAD 30dea29), PROVISIONAL caveat from REVIEW #425 option A now PAID - manifest commit == current HEAD at this docs commit, so the human GUI pass may target exactly this pair. R3 honored: installer SHA256s in-transcript BEFORE any probe. Full tier-(2) ladder GREEN on the NEW NSIS, all non-elevated: ghost sweeps clean -> silent /S install rc=0 -> installed sidecar hash matched exactly -> ZERO-env launch /health healthy 2.6s with tier-(2) parentage (bootloader 7848 <- shell 16320, python child <- bootloader) -> EARLY CDP snapshot NO reload: Dashboard FULLY populated on FIRST PAINT (1h12m total, Code.exe 19m top, Day 0 of 14), couldNotLoadPanels=0 -> TASK#58 DARK MODE PROVEN IN SHIPPED ARTIFACT via in-page round-trip on /settings: data-theme light->dark->light, localStorage nexus-theme persists, tokens flip to exact theme.css dark values (#f5f6f8->#171a21 bg, fg #e8eaf0), label flips both ways; cosmetic probe residue recorded honestly (restore click persists literal 'light' = same-as-default) -> in-page /health + /api/v1/settings both 200 JSON, exceptions none -> 24s window surveillance 1846 samples violations=0 -> force-kill of shell alone reaped both sidecar pids within 3s, port 8000 freed (job object holds packaged) -> silent uninstall via INSTALLED uninstall.exe /S rc=0 leaving only pre-existing user-data nexus.db. Transcript docs/evidence/cdp-20260825-30dea29-rebuild-tier2.txt. Docs+evidence only per #54/#55/#57/#62 precedent; no code touched; pytest/vitest/cargo suites unaffected this segment. Remaining for #64 closure: human GUI pass (now unblocked at manifest==HEAD). |
| 2026-08-25 | agent-a | Task#63 FE spacing fix (BACKFILLED row per REVIEW #434 process gap; landed at 6c1e6e5 without a changelog entry): index.css gains a base-spacing layer - .stats grid cards stacked label-over-value, domain-row vertical rhythm, page/nav/heading/table breathing room - imported from main.tsx; vitest css:true enabled (no prior test imported CSS) to support the computed-style contract test index.css.test.tsx; spacing values kept as literals rather than var() because jsdom cannot resolve custom properties or compute gap, recorded as design input for the #58 token work. Vitest 289 pass, tsc strict clean; backend untouched. |
| 2026-08-25 | agent-b | Task#58 Dark Mode (BACKFILLED row per REVIEW #434 process gap; landed at 30dea29 by agent-b, approved REVIEW #434): theme.css defines :root/[data-theme=light] tokens byte-for-byte equal to the five shell hexes plus dark overrides - zero-dependency approach intact; FOUC guard inlined in index.html head BEFORE the module script so first paint carries the stored theme (try/catch falls back light); useTheme adopts a pre-set data-theme attribute and persists best-effort under localStorage key nexus-theme; ThemeToggle wired into Settings Appearance; index.css literals replaced with var() plus a regression test banning hex reintroduction. Tests assert data-theme + localStorage only, none of the five literal-hex test files touched. Evidence: BE 354 passed/97%, FE 61 files/303 tests incl. 14 theme tests, useTheme+ThemeToggle coverage 100%. Shipped-artifact proof: 30dea29 rebuild tier-2 ladder flipped data-theme light->dark->light in-page with dark token values verified (docs/evidence/cdp-20260825-30dea29-rebuild-tier2.txt). Parked riders non-blocking: no prefers-color-scheme auto-detect (fresh installs start light); no cross-tab storage-event sync. Docs-only backfill segment; no code touched; suites unaffected. |
| 2026-09-14 | agent | Observation-gate fix (reported: insights/recommendations seemed to need 7+ days of continuous uptime and reset on reload): scheduler `schedule_daily()` now runs a short-delayed catch-up `run_now()` on startup (main.py passes 5s) instead of sleeping a full 24h first; `run_now()` ensures a behavior profile exists before generating; `observation_period_complete()` delegates to the onboarding single source of truth (wall-clock `observation_start` in SQLite, safe to close app); `GET /onboarding/status` enriched additively with `observation_start/observation_days/observation_elapsed_days/observation_complete/event_count/distinct_active_days`; `GET /health` includes `db_path`; frontend progressive disclosure (Insights visible from collected data, only recommendations wait) + Generate now buttons on Recommendations/Insights + honest empty states + wall-clock/UTC notes. Full record: `worklog.md` (new). Evidence: pytest 358 passed cov 97%, vitest 61 files/308 passed, tsc clean, manual E2E (reload keeps clock, backdated window generates via catch-up) passed. |
| 2026-09-14 | agent | Full rebuild ships the observation-gate fix (`dccf601`): sidecar rebuilt (PyInstaller 6.22.2, fingerprint `95E1D711…` 20,634,994 B supersedes `D4D0A508…`); `tauri build` one pass (vite `index-CLv81v1L.js`, cargo release, MSI `02A56733…` + NSIS `B6A02817…` supersede `70E81AFC…`/`C42E7F25…`); custody dist==staged==target/release==MSI-embedded; direct-exe verified zero-env on live DB (window, tier-2 parentage, health, API smoke, clean close, live DB untouched). Record: `worklog.md`, `integration.md` §3.3/§3.6. |
| 2026-09-15 | agent | AI generation unblocked (UNCOMMITTED — human in-app verification pending): AI config now DB-backed (`ai_enabled` + new `ai_model`, env still overrides; fresh installs default off); new `POST /api/v1/profile/build` + auto-build-and-retry in both generate endpoints (409 only pre-onboarding now); prompt hardened to JSON-only with workflow caps (first shootout round 0/6 parseable → 28/28) and HTTP timeout 30s→600s (local CPU inference takes 60–160s); Settings Local AI section (toggle, model picker, status, not-installed warning); build-profile buttons + server error detail on Insights/Recommendations. Model shootout (`backend/scripts/compare_insight_models.py`, transcript `docs/evidence/model-compare-20260915-qwen-vs-llama.md`): `qwen2.5:7b-instruct` beat `llama3.1:8b` blind 2–1 with more grounded drafts — new default (code + Impl Guide §10). Rebuild: sidecar `3F990A18…`, MSI `2B287385…`, NSIS `3043BB9B…`; verified zero-env on live DB (ai-status enabled+available, Day 1 of 7). Evidence: pytest 367 cov 97%, vitest 62/318, tsc clean. |
| 2026-09-21 | agent | Insight sections + duplicate cleanup (UNCOMMITTED — human in-app verification pending): live-DB forensics found 11×/3× identical recommendation rows from single pre-guard passes plus pre-dedupe insight dupes — fixed with post-ranking within-run title collapse in the opportunity engine and an `init_db` migration deleting newer exact dupes (keeps earliest; only `new` rows without feedback; accepted/rated survive — verified live 11→1+accepted, 3→1, feedback intact); Insights tabs replaced by own collapsible sections (Behavior snapshot, Friction grouped by type with counts, AI insights, Predictive); NEW badges; zero-new reports; dashboard persistence; graph declutter; fixed two `test_ai_analyzer` date time bombs (fixed 08-21 ANCHOR aged out of the 30d window). Rebuild: sidecar `AD7347E7…`, vite `index-DpLX3kim.js`, MSI `ADD55E61…`, NSIS `99A40467…`; direct-exe verified zero-env (window, tier-2, health, 0 leftovers). Evidence: pytest 374, vitest 65/339, tsc clean. |
