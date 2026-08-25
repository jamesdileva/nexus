# Nexus — Master Architecture

> **Version:** 1.0
> **Status:** Draft — Sprint 0 (Pre-MVP)
> **Audience:** Developers, AI coding agents, project maintainers
> **Project Name:** Nexus (working name; considering Pulse/Prism/Nexus)
>
> This is the single source of truth for what Nexus is and how it is structured. Every future document — the Implementation Guide, the Sprint Plan, API references — derives from and references this document. Read this first.

---

## Table of Contents

1. Vision
   - 1.1 The Nexus Pipeline
2. Design Philosophy
3. Project Rules
   - 3.1 Scope Constraint (Critical)
4. Goals
5. Non-Goals
6. MVP Definition
7. High-Level Architecture
   - 7.1 Layered Architecture
8. Technology Stack
9. Folder Structure
10. Backend Architecture
11. Frontend Architecture
12. Data Architecture
    - 12.1 Database Schema Overview
13. Activity Collector
    - 13.1 Application Monitor
    - 13.2 Window Analyzer
    - 13.3 Browser Intelligence
    - 13.4 File System Intelligence
14. Behavior Intelligence Engine
    - 14.1 User Digital Profile
    - 14.2 Workflow Detection
    - 14.3 Friction Detection
15. AI Intelligence Layer
16. Recommendation Engine
17. Privacy Architecture
18. User Experience
19. Future Expansion
20. Agent Development Guidelines
21. Testing Strategy
22. Changelog

---

## 1. Vision

> **North Star:** Nexus is a privacy-first personal intelligence system that observes digital behavior, identifies workflow patterns and friction, and recommends software solutions tailored to the user's actual life.

### 1.1 The Nexus Pipeline

```
User's Digital Behavior
    |
    v
Activity Collector
    |  (captures app usage, window titles, browser metadata, file access)
    v
Data Processing Engine
    |  (normalizes, deduplicates, timestamps)
    v
User Behavior Model
    |  (builds user profile, detects workflows, finds friction)
    v
AI Analysis Engine
    |  (local LLM processes behavior summaries, not raw data)
    v
Opportunity Recommendation Engine
    |  (generates actionable software opportunity recommendations)
    v
Insight Dashboard
```

Most productivity software is designed generically. Users adapt their workflows to fit the software, not the other way around. People use computers inefficiently without knowing it and have workflow problems they cannot identify.

Nexus flips this: the software adapts to the user. It observes how the user actually works, builds a behavioral model, and surfaces **actionable recommendations** — "You manually open 7 apps every morning; here's an app concept that would automate that startup sequence."

**The system recommends, never generates.** Nexus outputs ideas, insights, and opportunity descriptions. The user themselves builds the apps (or uses a coding agent like Claude/ChatGPT). The system is smart about understanding *people*, not about software engineering.

---

## 2. Design Philosophy

| Principle | Description |
|-----------|-------------|
| **Local-first** | All data lives on the user's device. No cloud sync by default. No third-party servers. |
| **Privacy-first** | The user owns their data. Raw personal content is never transmitted or stored externally. |
| **Observation before recommendation** | The system observes for 14–30 days before producing any recommendations. No premature suggestions. |
| **Intelligence before automation** | Insights and understanding come before any suggestion. The system earns trust through accurate observations. |
| **Recommendations before generation** | The system outputs *ideas* and *recommendations*. It never auto-generates or builds apps for the user. |
| **Evidence-backed** | Every recommendation traces back to observed behavioral evidence (usage patterns, friction signals, workflow data). |
| **Transparency** | The user can see exactly what data was collected, how insights were derived, and why a recommendation was made. |

---

## 3. Project Rules

These are the "constitution" of Nexus. They must be upheld in every decision.

### 3.1 Scope Constraint (Critical)

1. **The system recommends, never generates.** Nexus outputs insights, opportunities, and app ideas. It does NOT build, compile, or auto-generate source code for applications. The user (or a separate coding agent) builds the apps from the recommendations.
2. **Every recommendation must be evidence-backed.** Every insight traces back to observed behavioral data. No speculation.
3. **All data processing is local.** No user data leaves the device unless the user explicitly opts into a sync feature (future).
4. **Raw content is never transmitted.** The AI layer receives processed behavior summaries, not raw documents, emails, or chat messages.
5. **Observation before recommendation.** A minimum observation period (14–30 days) must complete before any recommendation is produced.
6. **The user controls data lifecycle.** Users can inspect, export, and delete all collected data at any time.
7. **Every feature must be testable independently.** No feature is deployed without unit or integration tests.
8. **Business logic belongs in backend services.** The frontend is a thin presentation layer. All analysis logic lives in Python services.
9. **One responsibility per module.** Each module, service, and component does exactly one thing.
10. **User-owned data.** The database is the user's property. They can copy it, inspect it, or delete it at any time.

---

## 4. Goals

### Must-Have (MVP)

- Desktop application (Tauri) that runs on Windows with a local backend
- Activity collection: application usage tracking, window title analysis, browser metadata capture, file system access patterns
- Local SQLite database storing all activity events, behavior profiles, and recommendations
- Digital Profile: automatic categorization of the user's interests and workflows from observed behavior
- Workflow Detection: identification of repeated action sequences (e.g., "research → code → test" cycles)
- Friction Detection: identification of repetitive actions, excessive context switching, manual processes
- AI Analysis: local LLM (Ollama) integration that processes behavior summaries to generate insights
- Recommendation Engine: software opportunity recommendations with evidence and potential benefit estimates
- Insight Dashboard: UI showing time usage, detected workflows, friction points, and recommendations
- Feedback System: user can rate recommendations (accurate / useful / ignore) to improve future output
- Privacy controls: permission management, data inspection, export, and deletion

### Should-Have (Post-MVP)

- macOS and Linux support
- Browser extension for deeper browser intelligence
- Notification system for high-confidence recommendations
- Cross-device learning (if user opts into encrypted sync)

### Could-Have (Future)

- Personal knowledge graph
- Predictive suggestions (before the user needs something)
- Integration with task management tools
- Personal app ecosystem (user's own apps, built from recommendations)

---

## 5. Non-Goals

- **Not an autonomous app generation system.** Nexus does not write, compile, or generate source code for applications. It suggests ideas; the user builds the apps.
- **Not a cloud service.** All processing and storage is local. No hosted deployment in MVP.
- **Not a full computer control agent.** The system observes, it does not automate or control the user's computer.
- **No raw content processing without permission.** Reading emails, chat messages, or documents requires explicit per-application permission.
- **Not a real-time dashboard.** The system produces periodic insights (daily/weekly), not live monitoring.
- **No multi-user support.** This is a personal, single-user tool.
- **No mobile app.** Desktop-first. Mobile is future work.

---

## 6. MVP Definition

The MVP is the minimal set of features that demonstrates the core value proposition: **observe the user's digital behavior locally, build a behavioral model, and surface actionable software opportunity recommendations.**

### In Scope

| Component | Status |
|-----------|--------|
| Tauri desktop application shell | Core |
| Electron fallback for development | Core |
| SQLite local database | Core |
| Activity Collector (app monitor, window analyzer) | Core |
| Browser Intelligence (history metadata, bookmarks) | Core |
| File System Intelligence (file access patterns) | Core |
| Digital Profile (interests, workflows, pain points) | Core |
| Workflow Detection (sequence analysis) | Core |
| Friction Detection (repeated actions, context switching) | Core |
| AI Analysis Engine (Ollama local LLM on summaries) | Core |
| Recommendation Engine (software opportunities) | Core |
| Insight Dashboard (UI) | Core |
| Feedback System (recommendation ratings) | Core |
| Privacy Architecture (permissions, encryption, export, deletion) | Core |

### Out of Scope (MVP)

- macOS/Linux ports
- Browser extension (beyond native browser metadata)
- Cross-device sync
- Personal knowledge graph
- Predictive suggestions
- Notification system
- Multi-user support

### Success Criteria

The MVP is complete when a user can:

1. Install Nexus on Windows and complete a 14-day observation period
2. View a dashboard showing their top 5 applications by usage time
3. See 3+ detected workflows (e.g., "Research → Code → Test")
4. See 5+ friction points (e.g., "switches between 12 apps per hour")
5. Receive 3+ software opportunity recommendations with evidence and benefit estimates
6. Rate each recommendation (useful / not useful / ignore)
7. Export all their data as a JSON file
8. Delete all collected data with one click

---

## 7. High-Level Architecture

### 7.1 Layered Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    USER (Desktop Application)                   │
│                    ┌─────────────────────────────────┐           │
│                    │       Frontend (React/Tauri)    │           │
│                    │  Dashboard, Insights, Settings  │           │
│                    └────────────┬────────────────────┘           │
└─────────────────────────────────┼──────────────────────────────┘
                                  │ HTTP / Local API
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                Backend (Python/FastAPI, local server)           │
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │
│  │  Activity     │  │  Behavior    │  │  AI Analysis │            │
│  │  Collector    │  │  Intelligence│  │  Engine       │            │
│  │               │  │  Engine      │  │              │            │
│  └──────────────┘  └──────────────┘  └──────────────┘            │
│        │                 │                  │                     │
│        ▼                 ▼                  ▼                     │
│  ┌────────────────────────────────────────────────────────┐     │
│  │              Data Processing Engine                    │     │
│  │  Normalizes, deduplicates, timestamps events           │     │
│  └────────────────────────────────────────────────────────┘     │
│        │                                                        │
│        ▼                                                        │
│  ┌────────────────────────────────────────────────────────┐     │
│  │              User Behavior Model                       │     │
│  │  Digital Profile • Workflow Patterns • Friction        │     │
│  └────────────────────────────────────────────────────────┘     │
│        │                                                        │
│        ▼                                                        │
│  ┌────────────────────────────────────────────────────────┐     │
│  │              Opportunity Engine                        │     │
│  │  Generates, ranks, and scores recommendations          │     │
│  └────────────────────────────────────────────────────────┘     │
│        │                                                        │
│        ▼                                                        │
│  ┌────────────────────────────────────────────────────────┐     │
│  │              SQLite Database                           │     │
│  │  activity_events | workflow_patterns | behavior_profiles│     │
│  │  recommendations | feedback | browser_events            │     │
│  └────────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│           Optional: Local LLM Service (Ollama / LM Studio)     │
│  Processes behavior summaries for insight generation            │
│  NEVER receives raw personal content                            │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow Summary

1. **Collect**: Activity Collector captures digital behavior events → Data Processing Engine normalizes → SQLite
2. **Analyze**: Behavior Intelligence Engine builds profile, detects workflows and friction → AI Analysis Engine (local LLM) generates insights from summaries → Opportunity Engine produces recommendations
3. **Present**: Frontend displays dashboard, recommendations, and insights via REST API
4. **Learn**: User provides feedback on recommendations → Behavior model improves → Better future recommendations

---

## 8. Technology Stack

### Frontend

| Technology | Version | Purpose |
|------------|---------|---------|
| Tauri | 2.0+ | Desktop app shell (Rust-based, lightweight) |
| React | 18+ | UI library |
| TypeScript | 5.3+ | Type safety |
| Vite | 5.0+ | Build tool |
| React Router | 6.14+ | Client-side routing |
| shadcn/ui | 0.6+ | Component library |
| Tailwind CSS | 3.4+ | Styling |
| React Query | 5.0+ | Server state management |
| Axios | 1.6+ | HTTP client |
| Vitest | 1.2+ | Frontend testing |
| windows-sys | 0.61+ | Win32 job-object API used by the src-tauri shell only (kill-on-close backend reaping); not a frontend or backend-app dependency |

### Backend

| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11+ | Runtime |
| FastAPI | 0.110+ | Web framework, local API server |
| SQLModel | 0.0.14+ | SQLite ORM with pydantic integration |
| pydantic | 2.5+ | Data validation and serialization |
| pytest | 8.0+ | Backend testing |
| uvicorn | 0.29+ | ASGI server |
| PyInstaller | 6.10+ | BUILD-TIME ONLY tool: packages the backend into a standalone `nexus-backend.exe` Windows sidecar so installers can bundle it (autostart tier 2). Not a runtime dependency; the produced binary stays fully local (loopback bind, no external calls), preserving the local-first rule |

### AI / Local LLM

| Technology | Version | Purpose |
|------------|---------|---------|
| Ollama | 0.1.40+ | Local LLM serving |
| Supported Models | — | Llama 3, Qwen 2, Mistral, Gemma 2 (7B class, CPU-friendly) |

### Infrastructure

| Technology | Purpose |
|------------|---------|
| SQLite | Local database (embedded, single file) |
| Tauri CLI | Desktop app packaging |
| Rust (via Tauri) | Desktop shell |
| Ollama | Local LLM service |

### Why This Stack

- **Tauri**: Significantly smaller distributable than Electron, Rust-based security sandbox, native OS integration for file system monitoring and app lifecycle.
- **React + TypeScript**: Industry standard for desktop app UIs. TypeScript catches errors early in the dashboard and recommendation views.
- **Python + FastAPI**: Excellent ecosystem for system-level monitoring (psutil, pywin32 on Windows), clean async support for background collection tasks, and FastAPI's auto-generated OpenAPI docs.
- **SQLite**: Single-file, zero-config, perfect for a personal local database.
- **Ollama**: Runs LLMs locally with a clean HTTP API. No data leaves the device.

---

## 9. Folder Structure

```
nexus/
├── docs/
│   ├── 01_Master_Architecture.md    ← This file
│   ├── 02_Implementation_Guide.md
│   ├── 03_Sprint_Plan.md
│   └── resources/                    # Diagrams, assets
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI app entry point
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── activity.py       # Activity collector endpoints
│   │   │   │   ├── analysis.py       # AI analysis endpoints
│   │   │   │   ├── behavior.py       # Behavior profile endpoints
│   │   │   │   ├── recommendations.py # Recommendation endpoints
│   │   │   │   ├── feedback.py       # Feedback endpoints
│   │   │   │   └── export.py         # Data export endpoints
│   │   ├── core/
│   │   │   ├── config.py             # Settings, env vars
│   │   │   ├── logging.py            # Logger setup
│   │   │   └── exceptions.py         # Custom exceptions
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── connection.py         # SQLite connection
│   │   │   └── models.py             # SQLModel table definitions
│   │   ├── schemas/                  # Pydantic schemas (domain models)
│   │   │   ├── activity.py
│   │   │   ├── behavior.py
│   │   │   ├── recommendations.py
│   │   │   └── feedback.py
│   │   ├── repositories/             # Data access layer
│   │   │   ├── base.py
│   │   │   ├── activity.py
│   │   │   ├── behavior.py
│   │   │   ├── recommendations.py
│   │   │   └── feedback.py
│   │   ├── services/                 # Business logic layer
│   │   │   ├── collector/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── application_monitor.py
│   │   │   │   ├── window_analyzer.py
│   │   │   │   ├── browser_collector.py
│   │   │   │   └── filesystem_collector.py
│   │   │   ├── processing/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── normalizer.py
│   │   │   │   └── aggregator.py
│   │   │   ├── analysis/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── behavior_engine.py
│   │   │   │   ├── pattern_detector.py
│   │   │   │   ├── friction_detector.py
│   │   │   │   └── ai_analyzer.py
│   │   │   ├── recommendations/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── opportunity_engine.py
│   │   │   │   └── ranking_service.py
│   │   │   ├── feedback_service.py
│   │   │   └── export_service.py
│   │   └── tests/                    # Backend tests
│   │       ├── conftest.py
│   │       ├── test_repositories.py
│   │       ├── test_services.py
│   │       ├── test_collectors.py
│   │       ├── test_analysis.py
│   │       └── test_e2e.py
│   ├── scripts/
│   │   └── run.sh                    # Start backend server
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── main.tsx                  # React entry point (Tauri)
│   │   ├── app.tsx                   # Root component
│   │   ├── api/                      # Axios client + typed hooks
│   │   │   ├── client.ts
│   │   │   ├── activity.ts
│   │   │   ├── behavior.ts
│   │   │   ├── recommendations.ts
│   │   │   └── feedback.ts
│   │   ├── components/
│   │   │   ├── DashboardCard.tsx
│   │   │   ├── TimeUsageChart.tsx
│   │   │   ├── WorkflowCard.tsx
│   │   │   ├── FrictionPoint.tsx
│   │   │   ├── RecommendationCard.tsx
│   │   │   ├── FeedbackButtons.tsx
│   │   │   ├── PermissionGate.tsx
│   │   │   └── DataExporter.tsx
│   │   ├── contexts/
│   │   │   ├── ActivityContext.tsx
│   │   │   ├── BehaviorContext.tsx
│   │   │   └── UIContext.tsx
│   │   ├── hooks/
│   │   │   ├── useActivity.ts
│   │   │   ├── useBehavior.ts
│   │   │   ├── useRecommendations.ts
│   │   │   └── useFeedback.ts
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── ActivityOverview.tsx
│   │   │   ├── Workflows.tsx
│   │   │   ├── Recommendations.tsx
│   │   │   ├── Insights.tsx
│   │   │   └── Settings.tsx
│   │   ├── routes/
│   │   │   └── index.tsx
│   │   ├── styles/
│   │   └── lib/
│   │       └── utils.ts
│   ├── public/
│   ├── src-tauri/
│   │   ├── tauri.conf.ts
│   │   └── capabilities/
│   ├── vite.config.ts
│   ├── package.json
│   └── tsconfig.json
├── scripts/
│   ├── dev.py                         # Run both backend + frontend
│   └── build.py                       # Build all artifacts
├── AGENTS.md                          # Project rules for AI agents
├── .python-version
├── pyproject.toml                     # Root pyproject (workspace)
└── README.md
```

---

## 10. Backend Architecture

### Purpose

The backend is the analytical brain of Nexus. It runs a local HTTP server (FastAPI/uvicorn) that the Tauri frontend communicates with. It handles all data collection, processing, behavioral analysis, AI processing, recommendation generation, and data export. The frontend is a thin presentation layer that visualizes results.

### Responsibilities

- Run a local FastAPI server (localhost only, no external exposure)
- Manage SQLite connection and database access
- Collect activity events from Windows system monitoring (psutil, pywin32)
- Process and aggregate raw activity data into behavior summaries
- Run pattern detection and friction analysis on aggregated data
- Integrate with local LLM (Ollama) for insight generation from behavior summaries
- Generate, rank, and score software opportunity recommendations
- Handle user feedback to improve recommendation quality
- Handle data export and deletion for privacy controls

### Layer Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         API Layer                               │
│  FastAPI Routers (v1: activity, analysis, behavior,            │
│  recommendations, feedback, export) — thin controllers,         │
│  delegate to services                                              │
├─────────────────────────────────────────────────────────────────┤
│                      Service Layer                              │
│  ActivityCollectorService, ProcessingService,                    │
│  BehaviorEngineService, AIAnalysisService,                       │
│  OpportunityEngineService, FeedbackService, ExportService        │
├─────────────────────────────────────────────────────────────────┤
│                    Repository Layer                             │
│  ActivityRepository, BehaviorRepository,                         │
│  RecommendationRepository, FeedbackRepository                  │
├─────────────────────────────────────────────────────────────────┤
│                      Database Layer                             │
│  SQLite via SQLModel — tables, indexes                            │
└─────────────────────────────────────────────────────────────────┘
```

### Internal Components

| Component | Module Path | Description |
|-----------|-------------|-------------|
| FastAPI App | `app/main.py` | Application factory, middleware, dependency injection |
| API Routers | `app/api/v1/` | REST endpoints grouped by resource |
| Core Config | `app/core/config.py` | Pydantic settings, environment variables |
| Core Exceptions | `app/core/exceptions.py` | Custom exception hierarchy |
| Database | `app/db/` | Connection management, SQLModel models |
| Schemas | `app/schemas/` | Pydantic models for API request/response |
| Repositories | `app/repositories/` | CRUD operations, query building |
| Collector Services | `app/services/collector/` | Activity collection from system |
| Processing Services | `app/services/processing/` | Data normalization and aggregation |
| Analysis Services | `app/services/analysis/` | Pattern detection, friction detection, AI analysis |
| Recommendation Services | `app/services/recommendations/` | Opportunity generation and ranking |
| Feedback Service | `app/services/feedback_service.py` | User feedback processing |
| Export Service | `app/services/export_service.py` | Data export and deletion |

### Notes

- The backend starts as a single FastAPI app. Services are plain Python classes for simplicity.
- The API runs on `http://127.0.0.1:8000` in development. In production, Tauri proxies API requests or the backend is bundled with the Tauri binary.
- All business logic must live in services. API routers should only handle request/response mapping and dependency injection.
- The API listens on localhost only — never bind to an external interface for the MVP.

---

## 11. Frontend Architecture

### Purpose

The frontend is a thin, reactive presentation layer that runs inside a Tauri desktop shell. It communicates with the backend via HTTP REST API and invokes Tauri commands for filesystem access (file dialogs, saving exported data).

### Responsibilities

- Dashboard: overview of activity, workflows, friction, recommendations
- Activity Overview: time usage charts, application breakdown
- Workflows: detected workflow patterns with timeline views
- Recommendations: software opportunity recommendations with evidence
- Insights: AI-generated behavioral insights
- Settings: permissions, observation period, data export/deletion

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    State Management                            │
│  React Context: ActivityContext, BehaviorContext,               │
│  UIContext — shared state for activity access, behavior data,   │
│  and UI preferences                                              │
├─────────────────────────────────────────────────────────────────┤
│                    API Client Layer                             │
│  Axios-based client with typed request/response, React Query    │
│  for caching and background sync                                 │
├─────────────────────────────────────────────────────────────────┤
│                    Component Layer                              │
│  Reusable components (shadcn/ui), page components, hooks       │
├─────────────────────────────────────────────────────────────────┤
│                    Routing Layer                                │
│  React Router v6 — declarative client-side routing               │
└─────────────────────────────────────────────────────────────────┘
```

### Internal Components

| Component | Module Path | Description |
|-----------|-------------|-------------|
| App Root | `src/app.tsx` | Root component, providers, router outlet |
| API Client | `src/api/client.ts` | Axios instance with interceptors |
| API Hooks | `src/api/` | Typed query/mutation hooks per resource |
| Contexts | `src/contexts/` | ActivityContext, BehaviorContext, UIContext |
| Custom Hooks | `src/hooks/` | useActivity, useBehavior, useRecommendations, useFeedback |
| Pages | `src/pages/` | Dashboard, ActivityOverview, Workflows, Recommendations, Insights, Settings |
| Components | `src/components/` | Reusable UI and domain-specific components |
| Utils | `src/lib/utils.ts` | Utility functions |

### Notes

- The frontend uses React Query to manage server state. No Redux or Zustand needed.
- Tauri commands are used only for file system operations (open/save dialogs for data export). All other data flows through the REST API.
- Components are built with shadcn/ui for consistency. Domain-specific components extend the base.

---

## 12. Data Architecture

### 12.1 Database Schema Overview

```
users
    └── (single user profile, system info, permissions)

activity_events
    └── (every captured event: app focus, window change, browser visit, file access)

browser_events
    └── (browser history, bookmarks, tab patterns, search queries metadata only)

workflow_patterns
    └── (detected workflows: ordered app sequences with frequency, timing)

behavior_profiles
    └── (user interests, workflows, pain points, friction scores)

recommendations
    └── (software opportunities with confidence, evidence, benefit estimate)

feedback
    └── (user ratings on recommendations: useful/ignore/not-useful + optional comment)
```

### Database Tables

#### users

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| name | TEXT | User's display name |
| onboarding_complete | BOOLEAN | Whether the observation period has completed |
| observation_start | TIMESTAMP | When observation began |
| created_at | TIMESTAMP | |
| updated_at | TIMESTAMP | |

#### activity_events

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| user_id | TEXT (FK) | → users |
| event_type | TEXT | "app_focus", "window_change", "browser_visit", "file_access" |
| application | TEXT | Process name (e.g., "code.exe", "chrome.exe") |
| window_title | TEXT | Full window title |
| url | TEXT | URL (for browser events only) |
| file_path | TEXT | File path (for file events only) |
| duration_ms | INTEGER | Duration this app/window was active (for app_focus events) |
| timestamp | TIMESTAMP | When the event occurred |
| sequence_id | INTEGER | Ordering within a session |

#### browser_events

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| activity_event_id | TEXT (FK) | → activity_events |
| url | TEXT | Full URL |
| domain | TEXT | Base domain (e.g., "stackoverflow.com") |
| title | TEXT | Page title |
| visit_duration_ms | INTEGER | How long the tab was active |
| referrer_domain | TEXT | Where they came from |
| is_bookmark | BOOLEAN | Whether this URL was bookmarked |
| search_query | TEXT | Search term if from a search engine |
| timestamp | TIMESTAMP | |

#### workflow_patterns

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| user_id | TEXT (FK) | → users |
| name | TEXT | Auto-generated or user-assigned name (e.g., "Development Loop") |
| sequence | JSON | Ordered list of applications/windows in the sequence |
| frequency | INTEGER | How many times this sequence was observed |
| confidence | REAL | 0.0 – 1.0, based on frequency and consistency |
| first_seen | TIMESTAMP | |
| last_seen | TIMESTAMP | |
| avg_duration_ms | INTEGER | Average time to complete the workflow |

#### behavior_profiles

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| user_id | TEXT (FK) | → users |
| interests | JSON | List of detected interests (e.g., ["Programming", "Finance"]) |
| workflows | JSON | List of workflow IDs from workflow_patterns |
| pain_points | JSON | List of friction points from friction detection |
| friction_score | REAL | 0.0 – 1.0, aggregate friction level |
| profile_data | JSON | Additional structured profile data |
| generated_at | TIMESTAMP | When this profile snapshot was created |
| active | BOOLEAN | Whether this is the current profile |

#### recommendations

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| user_id | TEXT (FK) | → users |
| title | TEXT | Recommendation title (e.g., "Daily Startup Automator") |
| description | TEXT | Detailed description of the opportunity |
| category | TEXT | "app_idea", "automation", "workflow_improvement" |
| evidence | JSON | List of evidence items supporting this recommendation |
| confidence | REAL | 0.0 – 1.0 |
| potential_benefit | TEXT | Estimated time saved (e.g., "5 hours/month") |
| status | TEXT | "new", "viewed", "accepted", "dismissed" |
| dismissed_reason | TEXT | If dismissed, user's reason |
| created_at | TIMESTAMP | |
| updated_at | TIMESTAMP | |

#### feedback

| Column | Type | Description |
|--------|------|-------------|
| id | TEXT (PK) | UUID |
| recommendation_id | TEXT (FK) | → recommendations |
| user_id | TEXT (FK) | → users |
| rating | TEXT | "useful", "not_useful", "ignore" |
| comment | TEXT | Optional user comment |
| created_at | TIMESTAMP | |

### Future Expansion

- Vector embeddings column for semantic search over recommendations
- Encrypted storage at rest for sensitive fields

### Notes

- All foreign keys enforce referential integrity.
- The `metadata` JSON columns store semi-structured data without requiring schema migrations for new fields.
- Activity events grow quickly; an archival strategy (rolling 90-day window with summary aggregation) is future work.

---

## 13. Activity Collector

The Activity Collector is the subsystem responsible for observing the user's digital behavior. It runs as a background process in the Python backend and captures data from multiple sources. All collection requires explicit user permission at installation.

### Data Sources

The collector captures four categories of data:

1. **Application Monitor** — Active application, duration, frequency, time patterns
2. **Window Analyzer** — Window titles, context, window switching patterns
3. **Browser Intelligence** (optional, requires separate permission) — History metadata, bookmarks, tab patterns, search categories
4. **File System Intelligence** — File access frequency, folder patterns, file types

### 13.1 Application Monitor

Tracks:

- Active application (process name)
- Duration (how long the app was in focus)
- Frequency (how often it's opened)
- Time patterns (when it's typically used)

Example:

```
Application: VS Code
Duration: 3 hours
Time: Morning (8–11 AM)
Frequency: Daily
```

### 13.2 Window Analyzer

Tracks:

- Window titles (full title text)
- Context (what the user is doing in each window)
- Window switching patterns (how often they switch between windows)

Example:

```
Chrome: stackoverflow.com/questions/how-to-parse-json-python
Chrome: github.com/user/project/issues
Chrome: docs.python.org/3/library/json.html
```

### 13.3 Browser Intelligence

Optional module (separate permission gate).

Sources:

- Browser history metadata (titles, domains, visit duration)
- Bookmarks (titles, URLs, folder structure)
- Tab patterns (how long tabs stay open, how often they're revisited)
- Search categories (what topics the user searches for, derived from search engine queries)

Privacy:

- Local processing only
- User permission required
- No raw browsing data is transmitted or processed by the LLM

### 13.4 File System Intelligence

Tracks:

- File access frequency (which files are opened, how often)
- Folder patterns (which directories the user works in)
- File types (what kinds of files are accessed)

Example:

```
Documents/Projects/nexus/  ← high access frequency
Documents/Taxes/           ← opened once/month
Documents/Resumes/         ← opened during job search periods
```

---

## 14. Behavior Intelligence Engine

The Behavior Intelligence Engine transforms raw activity data into a structured understanding of the user's digital behavior.

### 14.1 User Digital Profile

Creates:

- **User Profile**: structured representation of the user's digital habits
- **Interests**: detected from application and website usage (e.g., Programming, Finance, Gaming)
- **Workflows**: detected action sequences (e.g., Development → Documentation → Research)
- **Pain Points**: friction signals (e.g., Repetitive setup, Data organization)

Example Profile:

```
Interests:
    - Programming (VS Code 3h/day, GitHub 45min/day)
    - Finance (spreadsheet apps, banking websites)
    - Gaming (Steam, Discord)

Workflows:
    - Development Loop (GitHub → VS Code → Terminal → Browser Docs)
    - Research Loop (Browser → PDF → Notes app → Browser)

Pain Points:
    - 15 daily app switches during development
    - 5 min spent on daily setup (opening same apps each morning)
```

### 14.2 Workflow Detection

Detects:

- Repeated sequences of application usage
- Temporal patterns (same sequence at the same time each day)
- Context switches that indicate workflow boundaries

Example:

```
Detected: "Development Workflow"
Sequence: Chrome (docs) → VS Code → Terminal → Chrome (StackOverflow)
Frequency: 52 times
Consistency: 87% (same order in 45/52 instances)
```

### 14.3 Friction Detection

Friction signals:

- **Repeated actions**: same setup performed multiple times per day
- **Excessive switching**: more than 10 app switches per hour in a category
- **Manual processes**: repetitive data entry, file copying, context switching
- **Frequent searches**: repeated searches for the same information
- **Abandoned tabs**: tabs left open for > 24 hours without interaction

---

## 15. AI Intelligence Layer

### Purpose

The AI Intelligence Layer transforms processed behavior summaries into human-readable insights. It uses a local LLM (via Ollama) to perform summarization, classification, and recommendation generation.

### Responsibilities

- **Summarization**: Condense raw activity data into behavior summaries
- **Classification**: Categorize user interests, workflows, and pain points
- **Recommendation**: Generate software opportunity recommendations from behavior patterns
- **Explanation**: Explain why each recommendation was made (transparency)

### Local LLM Support

Potential models (all CPU-friendly, 7B class):

| Model | Strength | Use Case |
|-------|----------|----------|
| Llama 3 | General reasoning | Insight generation |
| Qwen 2 | Multilingual | (future) non-English users |
| Mistral | Efficiency | Fast analysis on low-end hardware |
| Gemma 2 | Instruction following | Recommendation formatting |

### What the AI Receives

The AI receives **processed behavior summaries**, not raw personal data. Example:

```json
{
  "observation_period": "14 days",
  "top_applications": [
    {"app": "VS Code", "hours": 28, "category": "Development"},
    {"app": "Chrome", "hours": 22, "category": "Research"}
  ],
  "detected_workflows": [
    {"name": "Development Loop", "frequency": 52, "apps": ["Chrome", "VS Code", "Terminal"]}
  ],
  "friction_signals": [
    {"type": "excessive_switching", "count": 15, "per_hour": 12, "context": "Development"}
  ]
}
```

### What the AI Does NOT Receive

- Raw email content
- Raw chat messages
- Raw document text
- Passwords, credentials, or sensitive form data
- File contents (only file access metadata)

### System Prompt Constraint

The AI system prompt strictly enforces the scope constraint:

```
You are Nexus, a personal productivity insight assistant. You help users discover
workflow improvements and software opportunities based on their observed behavior.

STRICT RULES:
1. You may only suggest software tools, app ideas, or workflow improvements.
2. You may NEVER suggest building or generating code, applications, or scripts.
3. Every recommendation must be traceable to observed behavior patterns.
4. All analysis is based on behavior summaries, never raw personal content.
5. Be transparent about why each recommendation was made.
```

### Future Expansion

- Personal knowledge graph construction from behavior data
- Cross-device behavior correlation (with encrypted sync)

---

## 16. Recommendation Engine

### Purpose

The Opportunity Recommendation Engine transforms behavior insights into actionable software opportunity recommendations. Each recommendation describes a concept for an app or automation that would reduce the user's observed friction.

### Responsibilities

- Analyze behavior profiles and friction signals
- Match friction patterns to known opportunity templates
- Score and rank recommendations by potential impact
- Provide transparent evidence for each recommendation

### Recommendation Output

```
Recommendation: Daily Startup Automator

Category: App Idea

Evidence:
- 52 repeated startup sequences detected (Chrome → VS Code → Terminal → Slack)
- 15 minutes wasted daily on manual setup
- Consistent pattern observed across 14 days

Potential Benefit:
- Save 5 hours/month
- One-click workspace restoration
```

### Recommendation Categories

| Category | Description | Example |
|----------|-------------|---------|
| App Idea | A new application concept | "Workspace Launcher" |
| Automation | An existing tool or script | "Use Raycast/Spotlight for app launching" |
| Workflow Improvement | A behavior change suggestion | "Batch similar tasks to reduce context switching" |

### Ranking Factors

- **Confidence**: How strong the behavioral evidence is (frequency × consistency)
- **Potential benefit**: Estimated time savings
- **Feasibility**: How easy it would be to implement the suggestion
- **User relevance**: How well the recommendation matches the user's interests

---

## 17. Privacy Architecture

Privacy is the foundational constraint of Nexus. Every design decision starts from the assumption that user data must remain private and under the user's control.

### Design Principles

- **Local database**: All data stored in a local SQLite file on the user's device
- **Encryption**: Database encryption at rest (SQLCipher) for future phases
- **Permission system**: Explicit per-source permissions (apps, browser, files)
- **Data deletion**: One-click deletion of all collected data
- **Export ability**: Full data export as JSON at any time
- **Local-only LLM**: AI processing happens entirely on-device via Ollama

### Permission Model

| Permission | What It Covers | Default |
|------------|----------------|---------|
| Application Usage | Process names, window titles, durations | Granted on install |
| Window Titles | Full window title text | Granted on install |
| Browser History | URLs, domains, page titles, bookmarks | Opt-in |
| File System | File paths, access times, file types | Opt-in |
| LLM Processing | Behavior summaries (not raw data) | Granted after observation period |

### Data Lifecycle

```
Collected (on device)
    ↓
Processed (local aggregation)
    ↓
Analyzed (local LLM)
    ↓
Insights Generated (local)
    ↓
Recommendations Shown (local UI)
    ↓
Feedback Recorded (local)
```

At no point does data leave the device.

### Data Controls

- Users can see exactly what data was collected (Activity Overview page)
- Users can export all data as JSON
- Users can delete all data with one click (resets to fresh observation state)
- Users can toggle individual collection sources on/off
- The LLM receives only behavior summaries, never raw personal content

---

## 18. User Experience

### First Launch

```
Welcome to Nexus

I will learn your digital habits.

Observation Period: 14 days

Everything stays local. No data leaves your device.
[Get Started]
```

The user is presented with a permission consent screen, then the system begins passive observation.

### Permission Consent

```
Nexus needs permission to observe:

[x] Application Usage (what apps you use, for how long)
[ ] Browser History (what websites you visit)
[ ] File Access (what files you open)

These run locally. No data is sent anywhere.

[Continue with selected permissions]
```

### Observation Period

During the 14-day observation period:

- The dashboard shows a progress indicator
- No recommendations are generated
- The system passively collects and processes data
- The user can see a live counter of events collected

### Dashboard (Post-Observation)

```
Your Digital Life
─────────────────

Time Usage
[Bar chart: VS Code 28h, Chrome 22h, Terminal 8h, ...]

Detected Workflows
• Development Loop (52 repetitions)
• Research Cycle (18 repetitions)

Friction Points
• 15 daily context switches during development
• 5 min spent on daily setup
• 3 tabs open > 48 hours

Recommended Apps
• Daily Startup Automator (Save 5 hrs/month)
• Context Switch Minimizer (Reduce 3 hrs/week)
```

### Individual Recommendation View

Each recommendation has a detail page showing:

- Full description and rationale
- Evidence (the observed patterns that led to this recommendation)
- Potential benefit (time saved)
- Similar tools that exist today (for automation/workflow improvements)
- Feedback buttons (Useful / Not Useful / Ignore)

---

## 19. Future Expansion

Nexus is designed to grow. The following systems are **not** in the v1 MVP but are architected for future addition:

### Phase Future 1: Automation Suggestions

- Integration with existing automation tools (Raycast, Keyboard Maestro, AutoHotKey)
- Ready-made automation templates based on detected patterns
- One-click setup for common automations

### Phase Future 2: Integrations

- Task management tool integration (Todoist, Notion, Linear)
- Calendar analysis for meeting-heavy workflow detection
- IDE extensions for development workflow analysis

### Phase Future 3: Personal Knowledge Graph

- Cross-application knowledge graph of the user's projects, files, and interests
- Semantic search over the user's digital footprint
- Relationship mapping between tools, files, and workflows

### Phase Future 4: Personal App Ecosystem

- A framework for building small, focused apps from recommendations
- App templates that the user can customize
- A marketplace of community-built app templates
- Integration with external coding agents (Claude, ChatGPT) for app generation

### Reserved Architecture

| System | Reserved Architecture | Document Reference |
|--------|-----------------------|--------------------|
| Cross-Device Sync | Encrypted sync via a self-hosted server (optional) | §17, §19 |
| Semantic Search | Vector embeddings over behavior data | §12, §19 |
| Plugin System | Python plugin architecture for custom collectors | §13, §10 |
| Notification System | System tray notifications for high-confidence recommendations | §16, §18 |
| Advanced AI | Fine-tuned local models, multi-model reasoning | §15, §19 |

---

## 20. Agent Development Guidelines

### Operating Contract

These guidelines prevent architectural drift and ensure the local-first, privacy-first, recommendation-only design is preserved.

1. **Read the docs first.** Always read `docs/01_Master_Architecture.md` and the relevant section of `docs/02_Implementation_Guide.md` before writing any code.

2. **Complete only the current sprint's scope.** Do not add features, refactor, or "improve" code outside the current sprint's acceptance criteria.

3. **Preserve the scope constraint.** The system MUST NOT generate code or build apps. If a feature request drifts toward app generation, push back and redirect to recommendation-only output.

4. **Privacy is non-negotiable.** No feature may transmit data externally. If a feature requires cloud processing, it is out of scope and must be redesigned for local execution.

5. **One responsibility per module.** If a service exceeds 400 lines, split it. If a component exceeds 300 lines, split it.

6. **Test before merging.** Every feature must have tests. Acceptance criteria must pass.

7. **Run linting and type checking** before considering a sprint done.

8. **Keep changes localized.** Modify only the files listed in the current sprint.

---

## 21. Testing Strategy

### Backend Tests (pytest)

| Test Module | Focus |
|------------|-------|
| `test_collectors.py` | Activity collection, parsing, event accuracy |
| `test_processing.py` | Normalization, aggregation, deduplication |
| `test_analysis.py` | Pattern detection, friction detection |
| `test_repositories.py` | CRUD, edge cases, FTS5 search |
| `test_services.py` | AI analysis, recommendation generation |
| `test_e2e.py` | Full collect → process → analyze → recommend flow |

### Frontend Tests (Vitest)

| Test Module | Focus |
|------------|-------|
| `RecommendationCard.test.tsx` | Rendering, confidence display, evidence links |
| `Dashboard.test.tsx` | Data fetching, chart rendering, workflow display |
| `FeedbackButtons.test.tsx` | Click behavior, API calls |
| `WorkflowCard.test.tsx` | Timeline display, frequency indicators |

### Test Fixtures

Location: `backend/tests/fixtures/`

| File | Purpose |
|------|---------|
| `sample_activity.json` | Sample activity events from a 3-day observation period |
| `sample_browser_events.json` | Browser metadata for testing browser intelligence |
| `sample_workflow_sequence.json` | Known workflow pattern for testing detection |

### E2E Test Flow

1. Feed sample activity events into the processing pipeline
2. Verify behavior profile is generated correctly
3. Verify 3+ workflows are detected from the sample data
4. Verify 2+ friction points are identified
5. Run AI analysis on the behavior summary
6. Verify 2+ recommendations are generated with evidence
7. Submit feedback (useful/ignore) and verify it's recorded
8. Export all data as JSON and verify completeness

---

## 22. Changelog

### v1.0 (Initial Draft)

- Created initial Master Architecture document from idea.md
- Defined Vision, Design Philosophy, and Project Rules
- Specified Technology Stack (Tauri + React/TS, Python/FastAPI, SQLite, Ollama)
- Defined MVP scope: local observation → behavioral analysis → recommendations only
- Established Privacy Architecture (local-first, permission-gated, export/deletion)
- Outlined Future Expansion phases (automation, integrations, knowledge graph, app ecosystem)
- Created Agent Development Guidelines with scope constraint as Rule #1

---

*This is Document 1 of 3. For the sprint roadmap, see `docs/03_Sprint_Plan.md`. For technical implementation details, see `docs/02_Implementation_Guide.md`.*
