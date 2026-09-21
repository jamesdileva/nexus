# Nexus — Implementation Guide

> **Version:** 1.0
> **Status:** Draft — Sprint 0 (Pre-MVP)
> **Audience:** Developers, AI coding agents
> **Related:** See `docs/01_Master_Architecture.md` for architecture overview

This document is the **technical reference** for implementing Nexus. It provides concrete specifications — database schemas, API contracts, service interfaces, and component hierarchies — that map directly to code. Every sprint in `docs/03_Sprint_Plan.md` references sections from this guide.

---

## Table of Contents

1. Database Schema
2. API Endpoints
3. Repositories
4. Services
5. Frontend State Management
6. Pages
7. Components
8. Activity Collectors
9. Behavior Analysis
10. AI Pipeline
11. Recommendation Engine
12. Security & Privacy
13. Testing Strategy

---

## 1. Database Schema

All tables use SQLite with SQLModel. Key tables: `users`, `activity_events`, `browser_events`, `workflow_patterns`, `behavior_profiles`, `recommendations`, `feedback`.

### SQLModel Models (Python)

```python
class User(SQLModel, table=True):
    id: str = Field(primary_key=True)  # UUID
    name: str
    onboarding_complete: bool = False
    observation_start: datetime | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ActivityEvent(SQLModel, table=True):
    id: str = Field(primary_key=True)  # UUID
    user_id: str = Field(foreign_key="users.id")
    event_type: str  # "app_focus", "window_change", "browser_visit", "file_access"
    application: str  # Process name (e.g., "code.exe")
    window_title: str | None
    url: str | None  # For browser events
    file_path: str | None  # For file events
    domain: str | None  # For browser events (extracted domain)
    duration_ms: int | None  # For app_focus events
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    sequence_id: int  # Ordering within a session
    metadata_: dict = Field(default={}, sa_column_kwargs={"name": "metadata"})

class BrowserEvent(SQLModel, table=True):
    id: str = Field(primary_key=True)
    activity_event_id: str = Field(foreign_key="activity_events.id")
    url: str
    domain: str
    title: str | None
    visit_duration_ms: int | None
    referrer_domain: str | None
    is_bookmark: bool = False
    search_query: str | None
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class WorkflowPattern(SQLModel, table=True):
    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    name: str
    sequence: dict = Field(sa_column_kwargs={"type_": "JSON"})  # Ordered list of apps
    frequency: int
    consistency: float  # 0.0 - 1.0
    confidence: float  # 0.0 - 1.0
    first_seen: datetime = Field(default_factory=datetime.utcnow)
    last_seen: datetime = Field(default_factory=datetime.utcnow)
    avg_duration_ms: int | None
    description: str | None  # AI-generated description

class BehaviorProfile(SQLModel, table=True):
    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    interests: dict = Field(sa_column_kwargs={"type_": "JSON"})  # List of interest strings
    workflows: dict = Field(sa_column_kwargs={"type_": "JSON"})  # List of workflow IDs
    pain_points: dict = Field(sa_column_kwargs={"type_": "JSON"})  # List of friction signals
    friction_score: float  # 0.0 - 1.0
    profile_data: dict = Field(sa_column_kwargs={"type_": "JSON"})
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    active: bool = True

class Recommendation(SQLModel, table=True):
    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    title: str
    description: str
    category: str  # "app_idea", "automation", "workflow_improvement"
    evidence: dict = Field(sa_column_kwargs={"type_": "JSON"})  # List of evidence references
    confidence: float  # 0.0 - 1.0
    potential_benefit: str  # Human-readable (e.g., "5 hours/month")
    status: str = "new"  # "new", "viewed", "accepted", "dismissed"
    dismissed_reason: str | None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Feedback(SQLModel, table=True):
    id: str = Field(primary_key=True)
    recommendation_id: str = Field(foreign_key="recommendations.id")
    user_id: str = Field(foreign_key="users.id")
    rating: str  # "useful", "not_useful", "ignore"
    comment: str | None
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### Indexes

```sql
CREATE INDEX idx_activity_timestamp ON activity_events(timestamp);
CREATE INDEX idx_activity_user_type ON activity_events(user_id, event_type);
CREATE INDEX idx_activity_app ON activity_events(application);
CREATE INDEX idx_browser_domain ON browser_events(domain);
CREATE INDEX idx_recommendations_user_status ON recommendations(user_id, status);
CREATE INDEX idx_feedback_rec ON feedback(recommendation_id);
CREATE INDEX idx_workflow_user_confidence ON workflow_patterns(user_id, confidence);
```

---

## 2. API Endpoints

All endpoints under `http://127.0.0.1:8000/api/v1/`. Listens on localhost only.

### 2.1. User & Onboarding

**GET `/onboarding/status`** — Check if onboarding is complete
- Returns: `{"onboarding_complete": false, "observation_days_remaining": 7}`

**POST `/onboarding/complete`** — Mark onboarding as complete
- Returns: `{"onboarding_complete": true}`

**PUT `/onboarding/profile`** — Update user profile
- Body: `{name, permissions: ["applications", "browser", "files"]}`

### 2.2. Activity Events

**POST `/activity/events/`** — Submit batch of activity events
- Body: `{"events": [{event_type, application, window_title, duration_ms, timestamp, ...}]}`
- Returns: `{"accepted": 15, "rejected": 0}`

**GET `/activity/today`** — Today's activity summary
- Returns: `{"total_duration_ms": 28800000, "top_apps": [{"app": "VS Code", "duration_ms": 10800000}, ...]}`

**GET `/activity/history?days=7`** — Activity history for the past N days
- Returns: `{"daily_totals": [{"date": "2024-01-15", "duration_ms": 28800000}, ...], "hourly_pattern": [24 entries]}`

**GET `/activity/app-breakdown?days=7`** — Time breakdown by application
- Returns: `{"breakdown": [{"application": "VS Code", "category": "Development", "total_ms": 75600000, "percentage": 45.6}, ...]}`

### 2.3. Browser Intelligence

**GET `/browser/domains/top?days=7&limit=10`** — Top visited domains
- Returns: `{"domains": [{"domain": "stackoverflow.com", "visit_count": 45, "avg_duration_ms": 600000}, ...]}`

**GET `/browser/bookmarks`** — User's bookmarks (titles and domains only)
- Returns: `{"bookmarks": [{"title": "Python JSON Docs", "domain": "docs.python.org"}, ...]}`

**GET `/browser/search-queries?days=7`** — Search query categories
- Returns: `{"categories": [{"category": "python", "count": 12}, {"category": "docker", "count": 8}, ...]}`

### 2.4. Behavior Profile

**GET `/profile`** — Current behavior profile
- Returns: `{"interests": [...], "workflows": [...], "pain_points": [...], "friction_score": 0.65, "generated_at": "..."}`

**GET `/profile/workflows`** — Detected workflow patterns
- Returns: `{"workflows": [{"id": "...", "name": "Development Loop", "sequence": [...], "frequency": 52, "consistency": 0.87, "confidence": 0.91, "first_seen": "...", "last_seen": "..."}, ...]}`

**GET `/profile/friction`** — Detected friction points
- Returns: `{"friction_points": [{"type": "excessive_switching", "severity": "high", "count": 15, "per_hour": 12, "context": "Development", "recommendation_hint": "batch similar tasks"}, ...]}`

### 2.5. Recommendations

**GET `/recommendations`** — List all recommendations
- Query: `?status=new&limit=20`
- Returns: `{"recommendations": [{id, title, description, category, confidence, potential_benefit, status, evidence}, ...]}`

**GET `/recommendations/{id}`** — Get a single recommendation with full evidence
- Returns: `{id, title, description, category, confidence, potential_benefit, evidence, status, created_at}`

**PUT `/recommendations/{id}/status`** — Update recommendation status
- Body: `{"status": "viewed", "feedback": null}` or `{"status": "dismissed", "reason": "not relevant"}`
- Returns: updated recommendation

### 2.6. Feedback

**POST `/feedback/`** — Submit feedback on a recommendation
- Body: `{"recommendation_id": "<id>", "rating": "useful", "comment": "This helped a lot!"}`
- Returns: `{"id": "<feedback_id>", "created_at": "..."}`

### 2.7. Data Export / Deletion

**POST `/export`** — Export all user data as JSON
- Returns: `{"file_path": "/path/to/export.json", "size_bytes": 102400}`

**DELETE `/data`** — Delete all collected data
- Returns: `{"deleted": true, "message": "All data has been deleted. Observation will restart."}`

### 2.8. Settings & Permissions

**GET `/settings`** — Get current settings and permissions
- Returns: `{"permissions": {"applications": true, "browser": false, "files": false}, "observation_days": 14, "ai_enabled": false}`

**PUT `/settings`** — Update settings
- Body: `{"permissions": {...}, "observation_days": 14, "ai_enabled": true}`
- `observation_days` must be within the configurable range **7–30** (AGENTS.md rule 4); values outside return `422`.

---

## 3. Repositories

### 3.1. ActivityRepository

File: `backend/app/repositories/activity.py`

| Method | Signature | Description |
|--------|-----------|-------------|
| `create_event` | `(event: ActivityEventCreate) -> ActivityEvent` | Insert single event |
| `bulk_create` | `(events: list[ActivityEventCreate]) -> list[ActivityEvent]` | Batch insert |
| `get_today_summary` | `(user_id: str) -> dict` | Today's time breakdown by app |
| `get_history` | `(user_id: str, days: int) -> dict` | Daily + hourly patterns |
| `get_app_breakdown` | `(user_id: str, days: int) -> list[dict]` | Time by application |
| `get_events_for_analysis` | `(user_id: str, start: datetime, end: datetime) -> list[ActivityEvent]` | Events for behavior analysis |
| `get_count` | `(user_id: str) -> int` | Total event count |

### 3.2. BrowserRepository

File: `backend/app/repositories/browser.py`

| Method | Signature | Description |
|--------|-----------|-------------|
| `get_top_domains` | `(user_id: str, days: int, limit: int) -> list[dict]` | Most visited domains |
| `get_bookmarks` | `(user_id: str) -> list[dict]` | Bookmark titles and domains |
| `get_search_categories` | `(user_id: str, days: int) -> list[dict]` | Search query categories |
| `get_total_visits` | `(user_id: str, days: int) -> int` | Total browser events |

### 3.3. BehaviorRepository

File: `backend/app/repositories/behavior.py`

| Method | Signature | Description |
|--------|-----------|-------------|
| `save_profile` | `(profile: BehaviorProfile) -> BehaviorProfile` | Save behavior profile |
| `get_latest_profile` | `(user_id: str) -> BehaviorProfile` | Most recent active profile |
| `save_workflow` | `(workflow: WorkflowPattern) -> WorkflowPattern` | Save detected workflow |
| `get_workflows` | `(user_id: str) -> list[WorkflowPattern]` | All workflows for user |
| `upsert_workflow` | `(workflow: WorkflowPattern) -> WorkflowPattern` | Insert or refresh stats by (user_id, name) |
| `purge_workflows_not_in` | `(user_id: str, names: set[str]) -> None` | Delete workflows not re-detected |

### 3.4. RecommendationRepository

File: `backend/app/repositories/recommendations.py`

| Method | Signature | Description |
|--------|-----------|-------------|
| `create` | `(rec: RecommendationCreate) -> Recommendation` | Insert recommendation |
| `get_multi` | `(user_id: str, status: str, limit: int) -> list[Recommendation]` | Paginated list |
| `get` | `(id: str) -> Recommendation` | Fetch by ID |
| `update_status` | `(id: str, status: str, dismissed_reason: str) -> Recommendation` | Update status |
| `get_new_count` | `(user_id: str) -> int` | Count unread recommendations |

### 3.5. FeedbackRepository

File: `backend/app/repositories/feedback.py`

| Method | Signature | Description |
|--------|-----------|-------------|
| `create` | `(feedback: FeedbackCreate) -> Feedback` | Insert feedback |
| `get_for_recommendation` | `(recommendation_id: str) -> list[Feedback]` | All feedback for a recommendation |
| `get_rating_summary` | `(recommendation_id: str) -> dict` | Aggregated ratings |

---

## 4. Services

### 4.1. ActivityCollectorService

File: `backend/app/services/collector/application_monitor.py`

```python
class ApplicationMonitor:
    def __init__(self, db_session, user_id):
        self.db = db_session
        self.user_id = user_id
        self._last_active_app: str | None = None
        self._last_focus_time: datetime | None = None

    def poll(self) -> None:
        """Called every 1 second. Checks active window/process."""
        active_app = self._get_active_application()
        if active_app != self._last_active_app:
            self._record_app_switch(active_app)
            self._last_active_app = active_app
            self._last_focus_time = datetime.now()

    def _get_active_application(self) -> str:
        """Returns process name of the active window."""
        # Uses psutil + pywin32 on Windows
        ...

    def _record_app_switch(self, app: str) -> None:
        """Records duration of previous app and start of new app."""
        if self._last_focus_time:
            duration_ms = int((datetime.now() - self._last_focus_time).total_seconds() * 1000)
            event = ActivityEventCreate(
                user_id=self.user_id,
                event_type="app_focus",
                application=self._last_active_app,
                duration_ms=duration_ms,
                timestamp=self._last_focus_time,
            )
            self.db.add(ActivityEvent(**event.model_dump()))
            self.db.commit()
```

### 4.2. WindowAnalyzerService

File: `backend/app/services/collector/window_analyzer.py`

```python
class WindowAnalyzer:
    def __init__(self, db_session, user_id):
        self.db = db_session
        self.user_id = user_id

    def analyze(self) -> None:
        """Captures current window title and detects context switches."""
        title = self._get_active_window_title()
        app = self._get_active_application()
        event = ActivityEventCreate(
            user_id=self.user_id,
            event_type="window_change",
            application=app,
            window_title=title,
            timestamp=datetime.now(),
        )
        self.db.add(ActivityEvent(**event.model_dump()))
        self.db.commit()

    def _get_active_window_title(self) -> str:
        """Returns the title of the currently active window."""
        # Uses pywin32 GetWindowText on Windows
        ...
```

### 4.3. ProcessingService

File: `backend/app/services/processing/aggregator.py`

```python
class ProcessingService:
    def normalize_and_store(self, raw_events: list[dict]) -> int:
        """Normalize raw events and store in activity_events table."""
        ...

    def aggregate_daily(self, user_id: str, date: datetime) -> dict:
        """Aggregate events into daily summary."""
        ...

    def detect_sessions(self, events: list[ActivityEvent]) -> list[Session]:
        """Group activity events into sessions (inactive gaps > 30 min)."""
        ...
```

### 4.4. BehaviorEngineService

File: `backend/app/services/analysis/behavior_engine.py`

```python
class BehaviorEngineService:
    def build_profile(self, user_id: str) -> BehaviorProfile:
        """Build or rebuild the user's behavior profile."""
        events = ActivityRepository.get_events_for_analysis(
            user_id, start=observation_start, end=now
        )
        interests = self._detect_interests(events)
        workflows = self._detect_workflows(events)
        pain_points = self._detect_friction(events)
        friction_score = self._calculate_friction_score(pain_points)
        return BehaviorProfile(
            user_id=user_id,
            interests=interests,
            workflows=[w.id for w in workflows],
            pain_points=pain_points,
            friction_score=friction_score,
            profile_data={},
        )

    def _detect_interests(self, events: list[ActivityEvent]) -> list[str]:
        """Categorize applications and websites into interest categories."""
        ...

    def _detect_workflows(self, events: list[ActivityEvent]) -> list[WorkflowPattern]:
        """Detect repeated application sequences using n-gram analysis."""
        ...

    def _detect_friction(self, events: list[ActivityEvent]) -> list[dict]:
        """Identify friction points: excessive switching, repeated actions, context switches."""
        ...

    def _calculate_friction_score(self, pain_points: list[dict]) -> float:
        """Aggregate friction signals into a 0.0-1.0 score."""
        ...
```

### 4.5. PatternDetector

File: `backend/app/services/analysis/pattern_detector.py`

```python
class PatternDetector:
    def detect_workflows(self, events: list[ActivityEvent]) -> list[WorkflowPattern]:
        """
        Uses sequential pattern mining to find repeated app sequences.
        Algorithm: SPADE-style sequential pattern mining on app transition sequences.
        """
        ...

    def detect_cycles(self, events: list[ActivityEvent]) -> list[dict]:
        """Detect cyclical behavior patterns (A → B → C → A)."""
        ...
```

### 4.6. FrictionDetector

File: `backend/app/services/analysis/friction_detector.py`

```python
class FrictionDetector:
    def detect(self, events: list[ActivityEvent]) -> list[FrictionSignal]:
        """
        Detects friction signals:
        - excessive_switching: >10 app switches in an hour
        - repeated_actions: same app sequence >5 times per day
        - manual_process: detected setup patterns (e.g., opening same apps each morning)
        - abandoned_tabs: browser tabs open >48 hours without interaction
        """
        ...
```

### 4.7. AIAnalysisService

File: `backend/app/services/analysis/ai_analyzer.py`

```python
class AIAnalysisService:
    def __init__(self, llm_endpoint: str = "http://127.0.0.1:11434"):
        self.llm_endpoint = llm_endpoint
        self.model = "llama3"

    def generate_insights(self, behavior_summary: dict) -> list[dict]:
        """
        Send behavior summary to local LLM and return structured insights.
        
        Input: behavior summary (interests, workflows, friction signals)
        Output: list of human-readable insight strings
        """
        prompt = self._build_prompt(behavior_summary)
        response = self._call_llm(prompt)
        return self._parse_insights(response)

    def generate_recommendations(self, insights: list[dict], 
                                  behavior_summary: dict) -> list[RecommendationCreate]:
        """
        Generate software opportunity recommendations from insights and behavior data.
        NEVER generates code. Only conceptual app ideas and automation suggestions.
        """
        ...

    def _build_prompt(self, behavior_summary: dict) -> str:
        """Build the system prompt with behavior summary. Never includes raw personal data."""
        ...
```

### 4.8. OpportunityEngineService

File: `backend/app/services/recommendations/opportunity_engine.py`

```python
class OpportunityEngineService:
    def generate(self, user_id: str) -> list[Recommendation]:
        """
        Generate recommendations by matching friction signals to opportunity templates.
        """
        profile = BehaviorRepository.get_latest_profile(user_id)
        recommendations = []

        for friction_point in profile.pain_points:
            template = self._match_template(friction_point)
            if template:
                rec = self._build_recommendation(template, friction_point, profile)
                recommendations.append(rec)

        return self._rank_recommendations(recommendations, profile)

    def _match_template(self, friction: dict) -> dict | None:
        """Match a friction signal to a recommendation template."""
        ...

    def _rank_recommendations(self, recs: list[Recommendation], 
                               profile: BehaviorProfile) -> list[Recommendation]:
        """Rank by confidence, potential benefit, and user relevance."""
        ...
```

### 4.9. FeedbackService

File: `backend/app/services/feedback_service.py`

```python
class FeedbackService:
    def process_feedback(self, recommendation_id: str, rating: str, 
                         comment: str | None) -> Feedback:
        """Record user feedback on a recommendation."""
        ...

    def adjust_recommendations(self, user_id: str) -> None:
        """Use accumulated feedback to improve future recommendation relevance."""
        ...
```

### 4.10. ExportService

File: `backend/app/services/export_service.py`

```python
class ExportService:
    def export_all_data(self, user_id: str) -> str:
        """Export all user data as JSON. Returns file path."""
        ...

    def delete_all_data(self, user_id: str) -> None:
        """Delete all user data and reset observation state."""
        ...
```

---

## 5. Frontend State Management

### 5.1. React Contexts

#### ActivityContext
File: `frontend/src/contexts/ActivityContext.tsx`

```typescript
interface ActivityContextType {
  todaySummary: TodaySummary | null;
  history: HistoryData | null;
  appBreakdown: AppBreakdown[] | null;
  isLoading: boolean;
  isObservationComplete: boolean;
  observationDaysRemaining: number;
  refresh: () => Promise<void>;
}
```

#### BehaviorContext
File: `frontend/src/contexts/BehaviorContext.tsx`

```typescript
interface BehaviorContextType {
  profile: BehaviorProfile | null;
  workflows: WorkflowPattern[];
  frictionPoints: FrictionSignal[];
  isLoading: boolean;
  refreshProfile: () => Promise<void>;
  refreshWorkflows: () => Promise<void>;
}
```

#### UIContext
File: `frontend/src/contexts/UIContext.tsx`

```typescript
interface UIContextType {
  theme: 'light' | 'dark';
  sidebarCollapsed: boolean;
  toast: (message: string, type: 'success' | 'warning' | 'error') => void;
  isSettingsOpen: boolean;
  setSettingsOpen: (open: boolean) => void;
}
```

### 5.2. Custom Hooks

| Hook | File | Description |
|------|------|-------------|
| `useActivity` | `hooks/useActivity.ts` | Fetch today's summary, history, app breakdown |
| `useBehavior` | `hooks/useBehavior.ts` | Fetch behavior profile, workflows, friction |
| `useRecommendations` | `hooks/useRecommendations.ts` | Fetch recommendations, update status |
| `useFeedback` | `hooks/useFeedback.ts` | Submit feedback, fetch rating summaries |
| `useExport` | `hooks/useExport.ts` | Export data, delete data |
| `useSettings` | `hooks/useSettings.ts` | Get/update settings and permissions |

---

## 6. Pages

| Page | File | Purpose |
|------|------|---------|
| `Dashboard` | `pages/Dashboard.tsx` | Overview: time usage chart, recent workflows, latest recommendations |
| `ActivityOverview` | `pages/ActivityOverview.tsx` | Detailed activity data: app breakdown, hourly patterns, history |
| `Workflows` | `pages/Workflows.tsx` | List of detected workflows with frequency and consistency |
| `Recommendations` | `pages/Recommendations.tsx` | List of all recommendations with filtering by status |
| `Insights` | `pages/Insights.tsx` | AI-generated behavioral insights and explanations |
| `Settings` | `pages/Settings.tsx` | Permissions, observation period, LLM settings, data export/deletion |

### Route Map

```
/                  → Dashboard
/activity          → ActivityOverview
/workflows         → Workflows
/recommendations   → Recommendations
/insights          → Insights
/settings          → Settings
```

---

## 7. Components

### 7.1. Reusable Components

| Component | Description |
|-----------|-------------|
| `DashboardCard` | Card container with title, icon, and content |
| `TimeUsageChart` | Bar chart of time spent by application (uses Chart.js or similar) |
| `WorkflowCard` | Displays a detected workflow with sequence, frequency, consistency |
| `FrictionPoint` | Shows a friction signal with severity and context |
| `RecommendationCard` | Full recommendation view with evidence, confidence, benefit |
| `FeedbackButtons` | Useful / Not Useful / Ignore buttons with comment field |
| `PermissionGate` | Wraps content that requires a specific permission |
| `DataExporter` | Export button with progress indicator |
| `ObservationProgress` | Progress bar showing observation period completion |
| `ConfidenceBadge` | Visual indicator of confidence score (0-100%) |

### 7.2. Component Props (Key Examples)

```typescript
interface TimeUsageChartProps {
  data: AppBreakdown[];
  height?: number;
  showPercentages?: boolean;
}

interface WorkflowCardProps {
  workflow: WorkflowPattern;
  onClick?: () => void;
  showDetails?: boolean;
}

interface RecommendationCardProps {
  recommendation: Recommendation;
  showFeedback?: boolean;
  onStatusChange?: (status: string, reason?: string) => void;
}

interface FrictionPointProps {
  friction: FrictionSignal;
  severity: 'low' | 'medium' | 'high';
}
```

---

## 8. Activity Collectors

### 8.1. Application Monitor

Uses `psutil` for cross-platform process detection (with `pywin32` on Windows for active window tracking). Polls every 1 second.

```python
# Windows-specific active window detection
import win32gui
import win32process

def get_active_window_title() -> str:
    hwnd = win32gui.GetForegroundWindow()
    return win32gui.GetWindowText(hwnd)

def get_active_process_name() -> str:
    hwnd = win32gui.GetForegroundWindow()
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    return psutil.Process(pid).name()
```

### 8.2. Window Analyzer

Captures window title changes as separate events. Detects context switches (different window in same app = different context).

### 8.3. Browser Intelligence

Optional collector. On Windows, reads from browser profile directories:
- Chrome: `~/AppData/Local/Google/Chrome/User Data/Default/History` (SQLite)
- Firefox: `~/AppData/Roaming/Mozilla/Firefox/Profiles/*/places.sqlite` (SQLite)
- Edge: `~/AppData/Local/Microsoft/Edge/User Data/Default/History` (SQLite)

Privacy: Only reads URLs, domains, titles, and bookmark names. Does NOT read page content.

### 8.4. File System Intelligence

Uses `os.stat()` and file system change notifications (Windows `ReadDirectoryChangesW` via pywin32) to track:
- File access times (not content)
- Folder access frequency
- File type distribution

---

## 9. Behavior Analysis

### 9.1. Interest Detection Algorithm

```python
# Categories are derived from application + domain classification
INTEREST_CATEGORIES = {
    "Development": ["code.exe", "pycharm.exe", "webstorm.exe", "github.com", "stackoverflow.com"],
    "Research": ["chrome.exe", "firefox.exe", "docs.google.com", "wikipedia.org"],
    "Finance": ["excel.exe", "sheets.google.com", "banking websites"],
    "Gaming": ["steam.exe", "discord.exe", "epic_games_launcher.exe"],
    "Communication": ["slack.exe", "teams.exe", "outlook.exe", "gmail.com"],
}
```

### 9.2. Workflow Detection Algorithm

Uses sequential pattern mining (SPADE-style) on app transition sequences:

1. Build transition matrix from `app_focus` events
2. Find frequent sequential patterns (min support = 5 occurrences)
3. Calculate consistency = (pattern occurrences) / (unique observation sessions)
4. Calculate confidence = frequency × consistency × recency weight

### 9.3. Friction Detection Algorithm

| Signal Type | Detection Logic | Threshold |
|-------------|-----------------|-----------|
| `excessive_switching` | Count unique app switches per hour | >10 per hour |
| `repeated_actions` | Same app sequence detected >5 times per day | 5+ per day |
| `manual_process` | Same app opened before noon on multiple distinct mornings (startup routine) | 3+ distinct mornings |
| `abandoned_tabs` | Browser tabs open >48 hours, never revisits | 1+ per week |
| `long_timedelta` | Long gaps between dependent steps in a workflow | >2 hours gap |

---

## 10. AI Pipeline

```
Raw Activity Events
    ↓
Processing Service (normalize, aggregate)
    ↓
Behavior Summary
    ├── Top applications (name, hours, category)
    ├── Detected workflows (sequence, frequency, consistency)
    ├── Friction signals (type, severity, context, count)
    ├── Interest categories (name, confidence)
    └── Temporal patterns (hourly usage, daily cycles)
    ↓
AI Analysis Service (local LLM via Ollama)
    ├── System prompt: "Recommendation-only, never generate code"
    ├── Behavior summary sent as structured JSON
    └── LLM returns: insights list + recommendation concepts
    ↓
Recommendation (structured, evidence-backed)
    ├── Title
    ├── Description
    ├── Category (app_idea / automation / workflow_improvement)
    ├── Evidence (linked friction signals + workflow data)
    ├── Confidence (0.0 - 1.0)
    └── Potential benefit (time saved estimate)
```

### LLM Configuration

```python
class LLMConfig(BaseModel):
    enabled: bool = False
    endpoint: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:7b-instruct"  # 2026-09-15 shootout winner over llama3.1:8b (blind 2-1 + more evidence-grounded drafts); override per-user via Settings or NEXUS_AI_MODEL
    max_tokens: int = 2048
    temperature: float = 0.3
```

### System Prompt

```
You are Nexus, a personal productivity insight assistant. You help users discover
software opportunities and workflow improvements based on their observed digital
behavior patterns.

STRICT RULES:
1. You may only suggest software concepts, app ideas, or workflow improvements.
2. You may NEVER suggest generating, writing, or producing source code.
3. Every recommendation must be traceable to observed behavior patterns.
4. All analysis is based on behavior summaries, never raw personal content.
5. Be transparent about why each recommendation was made.

Return a JSON object with "insights" and "recommendations" arrays.
```

---

## 11. Recommendation Engine

### 11.1. Recommendation Templates

Templates map friction signals to recommendation types:

| Friction Signal | Template | Default Confidence | Benefit Estimate |
|-----------------|----------|-------------------|-----------------|
| `excessive_switching` | "Context Switch Minimizer" app | 0.8 | "Reduce 3 hrs/week lost to context switching" |
| `repeated_actions` (app startup) | "Daily Startup Automator" app | 0.9 | "Save 5 hrs/month" |
| `manual_process` | "Workflow Automation" suggestion | 0.75 | "Eliminate 15 min/day of manual steps" |
| `abandoned_tabs` | "Tab Manager" app idea | 0.6 | "Reduce visual clutter, improve focus" |

### 11.2. Ranking Formula

```python
def calculate_recommendation_score(confidence, benefit_hours_per_month, 
                                    user_relevance, historical_feedback):
    return (
        0.4 * confidence +
        0.3 * normalize_benefit(benefit_hours_per_month) +
        0.2 * user_relevance +
        0.1 * historical_feedback  # 0.0 to 1.0 based on past ratings
    )
```

---

## 12. Security & Privacy

### 12.1. Permissions

On Windows, the application requests:
- **Process/Active Window Access**: Required for the Activity Collector (application monitor, window analyzer)
- **Browser Profile Read Access**: Optional, requires explicit opt-in per browser
- **File System Read Access**: Optional, requires explicit opt-in

### 12.2. Data Protection

- **Local encryption**: SQLite database encrypted at rest (SQLCipher) — Phase 2 feature
- **LLM prompt safety**: The system prompt enforces recommendation-only output; an audit log records all LLM interactions
- **No network egress**: The FastAPI server binds to `127.0.0.1` only. No outbound connections in MVP.

### 12.3. LLM Audit Log

File: `logs/llm_audit.log`

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "request_id": "REQ-001",
  "mode": "recommendation",
  "input_type": "behavior_summary",
  "summary_size": 2048,
  "output_recommendations": 3,
  "accepted": 2,
  "rejected": 1
}
```

---

## 13. Testing Strategy

### Backend Tests (pytest)

| Test Module | Focus |
|------------|-------|
| `test_collectors.py` | Activity collection, event accuracy, session detection |
| `test_processing.py` | Normalization, aggregation, daily summaries |
| `test_pattern_detector.py` | Workflow sequence detection, consistency scoring |
| `test_friction_detector.py` | Friction signal types, threshold logic |
| `test_repositories.py` | CRUD, aggregation queries |
| `test_recommendations.py` | Template matching, ranking |
| `test_export.py` | Data export completeness |
| `test_e2e.py` | Full collect → process → analyze → recommend → feedback flow |

### Frontend Tests (Vitest)

| Test Module | Focus |
|------------|-------|
| `Dashboard.test.tsx` | Data fetching, chart rendering, recommendation preview |
| `RecommendationCard.test.tsx` | Rendering, confidence display, feedback buttons |
| `WorkflowCard.test.tsx` | Sequence display, consistency bar |
| `ObservationProgress.test.tsx` | Progress calculation, completion transition |

### Test Fixtures

Location: `backend/tests/fixtures/`

| File | Purpose |
|------|---------|
| `sample_activity.json` | 3 days of activity events with known patterns |
| `sample_browser_events.json` | Browser metadata for testing browser intelligence |
| `sample_workflow_sequence.json` | Known workflow pattern for testing detection |

### E2E Test Flow

1. Load sample activity events into the database
2. Run ProcessingService to aggregate events
3. Run BehaviorEngineService to build profile
4. Verify 3+ workflows are detected from the sample data
5. Verify 2+ friction points are identified
6. Run AIAnalysisService with a stubbed LLM to generate recommendations
7. Verify 2+ recommendations are generated with evidence
8. Submit feedback (useful/ignore) and verify it's recorded
9. Export all data as JSON and verify completeness
10. Delete all data and verify the database is clean

---

*This is Document 2 of 3. For architecture overview, see `docs/01_Master_Architecture.md`. For the sprint roadmap, see `docs/03_Sprint_Plan.md`.*
