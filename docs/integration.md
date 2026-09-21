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
  The same loop also imports **browser metadata**: an immediate first pass at collector start
  (so browser rows appear right after onboarding) then every 300 s; failures are logged and
  retried after a full interval without disturbing the 1 s focus polling. A manual pass is also
  available via `POST /api/v1/browser/collect`.
  - Scope (`browser_collector.default_profile_dirs()`): Firefox — every profile under
    `%APPDATA%\Mozilla\Firefox\Profiles\*`; Chrome and Edge — the `Default` profile under
    `%LOCALAPPDATA%\Google\Chrome\User Data` / `%LOCALAPPDATA%\Microsoft\Edge\User Data`.
  - No browser extension is needed by design: read-only SQLite reads of `places.sqlite`
    (Firefox) / `History` (Chromium) via copy-open, so locked live databases are handled.
  - Browser data appears only when an import pass runs; a fresh install stays empty until the
    collector starts or the manual endpoint is called (root cause of human report #401).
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
| CORS origins | `localhost:5173`, `127.0.0.1:5173`, `null`, plus packaged-shell origins `http://tauri.localhost` / `tauri://localhost` | `app/main.py` middleware |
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

**Status (re-verified 2026-08-25 at the D#1114 bar, post sidecar wiring):**
`npm run tauri dev` launches the desktop shell — a native window titled `Nexus`
opens and renders the React app from the Vite dev server. Evidence: EnumWindows
handle proof (`class='Tauri Window' title='Nexus' visible=True`) plus a CDP
rendered-content probe showing the webview executed the app (`rootChildCount=2`,
populated Dashboard/Activity DOM from the dev origin) and issued API calls that
returned live data — transcript archived at
`docs/evidence/cdp-20260825-tauri-dev-windowload.txt`.

Since the sidecar wiring (commit `3792a38`), tauri-build stages
`bundle.externalBin` to `target/debug/nexus-backend.exe`, so **in dev the shell's
autostart resolves tier (2) and spawns the bundled sidecar on port 8000 by
itself** — an earlier note claiming dev "skips and degrades" is stale. A plain
`npm run tauri dev` is therefore zero-assist; starting the venv backend manually
(§3.1 Terminal 1) is only needed to test un-frozen backend code (the sidecar is a
frozen build) or to control port 8000 ownership. Automation note: scripted
relaunches must first `taskkill /T` stale `nexus*`, profile-scoped
`msedgewebview2.exe` (`app.nexus.desktop` user-data-folder lock), and uvicorn
process trees — a leftover WebView2 pool silently starves the next launch of both
its main window and the CDP debug port. Browser mode remains the supported
day-to-day path.

**Independent rerun (2026-08-25, post-closure):** a second zero-assist pass at
HEAD `e4500e6` reproduced this gate end-to-end on the Dashboard route — same
tier-(2) parentage chain (`nexus-backend.exe ← nexus.exe`, PyInstaller
bootloader owning port 8000), populated live Dashboard (14m across 8 apps,
41 app switches), 200-JSON in-page `/health` + `/api/v1/settings`, 0 errors,
~1 s full-tree teardown with port 8000 freed (kill-on-close job). Transcript:
`docs/evidence/cdp-20260825-tauri-dev-window-rerun.txt`.

### 3.3 Packaged desktop build

Verified headless on 2026-08-24: `npm run tauri -- build` runs the full chain —
`tsc && vite build` → `../dist` embedded into the binary, cargo release compile
(`target/release/nexus.exe`), then bundling produced both Windows installers:
`bundle/msi/Nexus_0.1.0_x64_en-US.msi` (WiX) and
`bundle/nsis/Nexus_0.1.0_x64-setup.exe` (NSIS). The bare release binary itself was
launch-verified headless on 2026-08-24 (automated `Start-Process` → window-handle
poll): `target/release/nexus.exe` stayed alive and showed a native window titled
`Nexus`; the process was then stopped cleanly with no leftovers. **Both installers
are now fully verified (2026-08-25, §3.4 execution record — NSIS exercised for
the first time); this section's packaging gate is closed.** Path note: every `target/…` path in this section resolves under
`frontend/src-tauri/` (e.g. `target/release/nexus.exe` =
`frontend/src-tauri/target/release/nexus.exe`). Installer SHA256
(#63+#58-carrying rebuild of 2026-08-25 at HEAD `30dea29` — supersedes the
PROVISIONAL Task#59 pair `F2297E7D…`/`7FDA1AFF…` @ `eeedbfc` AND every earlier
pair, paying the supersession that decision recorded; note WiX/NSIS embed build
timestamps, so installer bytes are NOT reproducible across rebuilds — treat
these as per-build fingerprints; backend code is UNCHANGED since `d09e679`
(periodic browser import), so both payloads embed the SAME sidecar `D4D0A508…`
— no sidecar rebuild; the renderer is the new vite bundle `index-CJ-XDSVZ.js`,
which keeps the `eeedbfc` `/health` startup gate AND carries the two
post-`eeedbfc` FE landings (#63 shell spacing, #58 Dark Mode: `data-theme`
attribute + `nexus-theme` localStorage key + Settings ThemeToggle, tokens in
`theme.css`, FOUC guard in `index.html`); the desktop shell continues to carry
the CREATE_NO_WINDOW sidecar-spawn fix from `4d7d87b`. No longer provisional:
the SHA256-manifest commit (`8efbd74`, recording the `30dea29` rebuild) is the
latest CODE-bearing commit — docs-only deltas after it do not invalidate
custody — so the human GUI pass may target exactly these artifacts regardless
of later documentation commits.):

SUPERSEDED 2026-09-14 by the observation-gate-fix rebuild @ `dccf601` (table
below): backend code CHANGED since `d09e679` (`dccf601` — scheduler startup
catch-up, profile ensure, enriched onboarding status), so the sidecar was
rebuilt (`95E1D711…`, 20,634,994 B); renderer is the new vite bundle
`index-CLv81v1L.js` carrying the progressive-disclosure UI + Generate now
buttons. Shell unchanged (CREATE_NO_WINDOW intact). Direct `nexus.exe` launch
verified zero-env (health + live API + graceful close, §3.6 rebuild note);
installer-level CDP ladder not re-run this cycle — the pair below is fresh and
self-consistent, and the previous ladder evidence stands for the mechanics.

MSI story (decision D#1555, recorded 2026-08-25): v1 ships **per-user**
installs only — no UAC elevation prompt. Rationale: Nexus is local-first
single-user by design; the silent-install tier-2 probe path already assumes a
non-elevated context, and per-user avoids the one-consent UAC-pair complexity
entirely while simplifying future repackaging. Machine-wide MSI remains a
revisit-if-demanded option. This rider binds every future installer-touching
segment.

| Artifact | SHA256 | Bytes |
| --- | --- | --- |
| `bundle/msi/Nexus_0.1.0_x64_en-US.msi` | `ADD55E61EF9E419CDCDC6EEF626EFAEE65FF04C2A3F600BF1E756B009AE043CE` | 23,236,608 |
| `bundle/nsis/Nexus_0.1.0_x64-setup.exe` | `99A40467FB47D66D92E7A5070C7EF38B23543F96059D81A9BD8BADA9914CAA54` | 22,377,973 |

(Rebuilt 2026-09-21, insight-clarity round (sections/dedupe/migration)
UNCOMMITTED at time of writing, verify in-app first. Backend changed
(opportunity within-run collapse + exact-dupe cleanup migration), so the
sidecar was rebuilt (`AD7347E7…` 20,639,793 B, supersedes `BB9A75CA…`);
renderer is the new vite bundle `index-DpLX3kim.js`. Prior pairs in git
history.)

Sidecar fingerprint (recorded per §3.6 item 4): `target/release/nexus-backend.exe`
= 20,639,793 bytes, SHA256 `AD7347E706B3ADA770BBE94C2EA443D541A17DBC67C236A9709D502048F9CB1F`
— byte/hash-identical across `backend/dist/nexus-backend.exe`, the staged
`binaries/` copy, `target/release/`, and the MSI-embedded copy (`msiexec /a`
proof this build). Supersedes `BB9A75CA127692C77E8EDD3E32BAEE2239829537677B97D38B29820A45E34393`
(20,637,438 B), which in turn superseded `95E1D711F02A2A7E48641BF3BFDC61A9BACF372119C5701272581C77374ED259`
(20,634,994 B), which in turn superseded `D4D0A50890F4998DE523CD14F87DA8130C6CDC570219AAE88A7871F9DE35B82A`
(20,631,060 B), which in turn superseded the pre-`d09e679` frozen fingerprint
`BE5603E19C092C15E671235E57FC662A422455535539FD46B5D5BE67D69B787E`, which in
turn superseded the pre-`a1d619c`
`26C289F742A7C16071360A9E9225F6475E44AEDE1D8DBE5B60172591AD42C94F`).
At the `eeedbfc` Task#59 rebuild this same fingerprint was re-verified
byte-identical across `backend/dist` == staged `binaries/` ==
`target/release` == INSTALLED NSIS copy (custody gate in transcript
`docs/evidence/cdp-20260825-eeedbfc-rebuild-tier2.txt`; the `msiexec /a`
embedded-copy proof stands from the `a0f7bac` generation).
At the `30dea29` rebuild it was re-verified again, now across ALL five
locations including the MSI-embedded copy (`msiexec /a`) and the installed
NSIS copy — custody gate in transcript
`docs/evidence/cdp-20260825-30dea29-rebuild-tier2.txt`, where the full
tier-(2) ladder also ran GREEN on the new pair (first-paint populated
Dashboard with zero error panels; #58 dark-mode toggle round-trip proven
in-page: `data-theme` light→dark→light, localStorage `nexus-theme`
persists, tokens flip to the exact `theme.css` dark values; 1846-sample
console-window surveillance violations=0; force-kill reaped all pids;
clean silent uninstall).
**Rebuild 2026-09-14 @ `dccf601` (observation-gate fix):** sidecar rebuilt
with PyInstaller 6.22.2 (same build-time version as the prior freeze;
`backend/build_backend_exe.ps1` run with the venv on PATH — bare
`pyinstaller` is not on a fresh shell's PATH), then `npm run tauri -- build`
chained tsc+vite (`index-CLv81v1L.js`), `stage-sidecar`, cargo release
(~1m06s), and both bundles in ONE pass. Custody: new fingerprint
`95E1D711…` verified byte-identical across `backend/dist` == staged
`binaries/` == `target/release` == MSI-embedded (`msiexec /a` extract to a
temp dir, hash-matched, temp dir removed). Direct-`nexus.exe` verification
(zero env, live user DB untouched at 7,991,296 B): shell launched, native
`Nexus` window present, tier-(2) parentage
(`nexus-backend.exe ← nexus.exe` + bootloader child), `/health` healthy on
first poll with frozen-default `db_path` pointing at the live DB, live API
smoke (`/settings`, enriched `/onboarding/status` showing 10,943 events /
28 active days, `/activity/today`), graceful `CloseMainWindow` → 0 leftover
processes, port 8000 freed. Installer-level CDP ladder NOT re-run (user runs
`target/release/nexus.exe` directly; mechanics unchanged since the GREEN
`30dea29` ladder).
No-GUI proofs at this commit: the exe sits beside `target/release/nexus.exe`
(autostart resolution tier 2 path). The durable lever for bundling is
`frontend/src-tauri/tauri.conf.json` (`bundle.externalBin` + the staged
sidecar via `npm run stage-sidecar` inside `beforeBuildCommand`) — no `.wxs`
is committed to the repo; the MSI manifest is a build-time generated artifact
(`target/release/wix/x64/main.wxs`) that was observed to carry the sidecar as
KeyPath file component `Bin_nexus_backend.exe`. Both installer payloads
therefore embed it. The functional
zero-env launch probe on an installed copy **PASSED 2026-08-25** (full
execution record in §3.6 item 4): tier-(2) sidecar autostart, CDP
live-payload Dashboard, orphan reaping, and silent install/uninstall all
verified non-elevated — the #45/#48 gates are closed.
A packaged renderer loads from the WebView2 custom origin
`http://tauri.localhost` (not `file://`; see §3.5). That origin is now in the
backend CORS allow-list (`app/main.py`: dev-server origins, the Tauri webview
origins for Windows/macOS/Linux, and `null`). The packaged app calls the
backend directly at `http://127.0.0.1:8000/api/v1` (pinned via
`.env.production`; dev/test keep the proxied same-origin `/api/v1`).

**Backend autostart (landed `bec4179`; verified end-to-end 2026-08-25):** the
Rust shell launches a local backend before opening the window, resolving in
order: (1) `NEXUS_BACKEND_EXE` (+ optional `NEXUS_BACKEND_ARGS`,
`NEXUS_BACKEND_CWD`, `NEXUS_BACKEND_PORT`) for explicit override; (2)
`nexus-backend.exe` placed next to the desktop executable (sidecar); (3) if
neither exists, skip and open the window anyway — the frontend degrades
gracefully. The shell health-waits up to 20 s on `/health` and kills the child
on app exit (`RunEvent::Exit`). Because an external hard-kill or a crash never
fires `RunEvent::Exit`, the spawned backend is additionally bound to a Windows
kill-on-close job object (`windows-sys`, already in the dependency tree via
Tauri; unit tests assert the limit flags round-trip AND that dropping the job
terminates an assigned long-running process immediately), so a force-killed
shell reaps the backend instead of leaving an orphan wedged on port 8000.

**Verification evidence (headless, 2026-08-25, rebuilt installers at this
code):** launched `target/release/nexus.exe` with `NEXUS_BACKEND_EXE` = backend
venv python, `NEXUS_BACKEND_ARGS` = `-m uvicorn app.main:app --host 127.0.0.1
--port 8000`, `NEXUS_BACKEND_CWD` = `backend`. Port 8000 listened 1.5 s after
launch and `/health` returned healthy. The §3.5 CDP probe showed the Dashboard
rendering LIVE API data — time usage, top applications, daily report — plus an
in-page fetch of `/api/v1/settings` returning 200 JSON through the pinned
absolute base, with zero console errors/exceptions (not merely a non-empty
DOM). Graceful window close reaped the backend; `Stop-Process -Force` on the
shell left no orphan and freed port 8000 within 3 s. A default run with no
override and no sidecar skipped autostart and degraded cleanly.

Both installers embed the sidecar as of the latest 2026-08-25 rebuild
(`D4D0A508…`, carrying `d09e679`; table above), so a fresh install should
self-host the backend via autostart tier (2);
the §3.4 step 2 manual venv start stays FALLBACK-only until the zero-env probe
on an installed copy lands (§3.6 item 4 remainder).

### 3.4 Human E2E pre-flight checklist (installer gate)

Run this on a GUI session to close the last packaging gate. Record pass/fail
per step and the installer used. This single pass also re-verifies the
mission's "Tauri window loads the app" item (already script-verified at
commit `37d5a90`: native `Nexus` window rendered the React Dashboard), so no
separate GUI session is needed for it.

```powershell
# 1. Fingerprint check — hash must match the table above for THIS build
#    (rebuilds change bytes; if you rebuilt, re-hash instead of failing here)
Get-FileHash frontend\src-tauri\target\release\bundle\msi\Nexus_0.1.0_x64_en-US.msi -Algorithm SHA256
Get-FileHash frontend\src-tauri\target\release\bundle\nsis\Nexus_0.1.0_x64-setup.exe -Algorithm SHA256

# 2. FALLBACK ONLY (tier-(2) sidecar autostart PROVEN on an installed copy,
#    2026-08-25 — §3.6 item-4 execution record). This manual start is pure
#    fallback documentation now, NOT a prerequisite: launching the app alone
#    serves the backend from nexus-backend.exe next to the installed exe.
#    Only if that ever fails, start it manually:
cd C:\Users\j\Projects\nexus\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
#    leave this terminal running; sanity-check in a second terminal:
#      (Invoke-WebRequest http://127.0.0.1:8000/health).Content
#    -> {"status":"healthy"}
```

3. Run either installer (MSI or NSIS setup exe) and complete installation.
4. Launch `Nexus` from the Start menu / install dir. Expect a native window
   titled `Nexus` rendering the Dashboard from the embedded bundle at
   `http://tauri.localhost` — not the Vite dev server.
5. With the backend running (step 2), confirm at least one Dashboard section
   populates with live API data; then stop the backend, relaunch the app, and
   confirm sections degrade to their graceful `Could not load ...` states.
   (2026-08-25 human retest of the post-fix MSI already confirmed half of this
   step: the Dashboard renders and all sections show the graceful
   `Could not load ...` degradation with no backend running — the remaining
   half is the populated-with-backend pass above.)
6. Optional smoke: complete onboarding in the packaged app → let the collector
   record a few minutes of activity → confirm events appear via the UI.
7. Uninstall when done and report which steps passed (MSI vs NSIS, any
   deviations). On success, task #36 closes and §3.3's status moves to
   fully verified.

**2026-08-25 execution record — PASS, #36 CLOSED.** Executed as one scripted
GUI-session pass on the **NSIS** build (its first-ever launch; silent `/S`
install → `%LOCALAPPDATA%\Nexus`, HKCU uninstall entry created):

1. Fingerprints matched the §3.3 table exactly (`8ED84757…` MSI,
   `394B8068…` NSIS).
2. Installed copy launched with **zero `NEXUS_*` env vars**; backend started
   manually per step 2 and was healthy in <1 s.
3. CDP probe on the installed app: embedded bundle served from
   `http://tauri.localhost/assets/` (not the dev server), `rootChildCount=2`,
   Dashboard fully populated with live data (time usage across 7 apps with
   percentages, daily report 2026-08-25, observation day 0 of 14), in-page
   `/health` and `/api/v1/settings` fetches returned 200 JSON, 0 console
   errors/exceptions — closing step 5's populated half (the degrade half was
   already human-verified on 2026-08-25).
4. Graceful window close + backend stop left no processes and freed port 8000.
5. Silent uninstall removed the exe and registry entry with 0 leftover files.

Deviation note: autostart resolution tier (2) (`nexus-backend.exe` sidecar)
was unexercised in THIS pass by design — the pass ran against installers that
predate sidecar bundling (no sidecar binary inside; tiers (1) env override and
(3) skip+degrade are e2e-proven in §3.3 evidence above). **Closed 2026-08-25:**
tier (2) got its zero-env probe on the sidecar-bundling rebuild and passed —
see the §3.6 item 4 execution record; "populated Dashboard" claims now cover
the tier-(2) path too.

### 3.5 White-window triage (CDP content probe)

Symptom: installed/packaged app opens a fully white native window. Standard
triage step (added after the 2026-08-24 human-gate failure): relaunch the
release binary with a WebView2 remote-debugging port and dump rendered DOM +
console errors — no GUI interaction needed.

```powershell
Get-Process nexus -ErrorAction SilentlyContinue | Stop-Process -Force
$env:WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS = '--remote-debugging-port=9222'
Start-Process frontend\src-tauri\target\release\nexus.exe
node frontend\src-tauri\scripts\cdp_content_probe.mjs   # Node >= 22 (global WebSocket)
```

The script prints URL/title/readyState, `<div id="root">` child count, and any
uncaught exceptions/console errors, then exits (stop the app manually). Empty
root + uncaught exception = renderer crash; assets and backend are fine when
the bundle URL appears under `scripts`.

**2026-08-24 evidence** (installed app rendered white; reproduced on
`target/release/nexus.exe`): bundle embedded correctly (`index-C2zzSyP3.js`
found inside `nexus.exe`, executed from `http://tauri.localhost/assets/...`),
`readyState=complete`, `rootChildCount=0`, one uncaught exception:
`TypeError: Cannot read properties of undefined (reading '0')` at Dashboard's
minified `rE` (bundle position 75:28146 = `data.top_apps[0]`).

Root cause (confirmed by source audit; fix lands as its own commit):

1. The axios client uses relative `baseURL: '/api/v1'`. Under vite dev, the
   proxy forwards `/api/*` to the backend, so a downed backend is a network
   error → clean degraded states (§3.2). In the packaged shell the same
   request goes to `http://tauri.localhost/api/v1/...`, which Tauri's asset
   protocol SPA-fallbacks to `index.html` with HTTP 200 text/html — queries
   then resolve "successfully" with an HTML string as `data`.
2. `Dashboard.tsx` reads `data?.top_apps[0]`: the guard covers only `data`
   being nullish, not `top_apps` being absent, so truthy-but-wrong data
   crashes the first render; React unmounts the whole tree → white window,
   independent of whether the backend is running.

Fix plan before re-requesting the §3.4 human gate: absolute loopback API base
URL when not served by the dev proxy, defensive rendering for malformed
payloads (+ vitest cases), add `http://tauri.localhost` to the CORS allow-list,
rebuild, refresh the §3.3 SHA256 table, and keep this probe as checklist step.

**2026-08-24 fix landed and verified headless** (same session, backend stopped):

1. `src/api/client.ts` now resolves the axios base once:
   `VITE_API_BASE_URL ?? '/api/v1'`, with `.env.production` pinning
   `http://127.0.0.1:8000/api/v1` for packaged builds; all six API clients
   import it. `Dashboard.tsx` uses `data?.top_apps?.[0]` /
   `(data.top_apps?.length ?? 0)`; a vitest regression feeds a truthy payload
   without `top_apps` and asserts the empty-state copy instead of a crash.
2. Backend CORS allow-list gained `http://tauri.localhost` +
   `tauri://localhost` (pytest case included); no wildcard policies.
3. Post-fix probe against the rebuilt release binary (backend down):
   `rootChildCount=2`, nav + Dashboard section in DOM, 0 console errors /
   exceptions; network log shows requests correctly aimed at
   `127.0.0.1:8000/api/v1/*` failing with ECONNREFUSED → asset loading and
   API targeting are fixed, remaining errors are only the expected "backend
   not running" degradation. Installers rebuilt; §3.3 hash table refreshed.

Re-requesting the §3.4 human gate on this build closes task #36.

**2026-08-25 human retest (GUI session):** installed the post-fix MSI and
launched Nexus — no white window; the Dashboard renders correctly. All data
sections showed their graceful `Could not load activity data` state because no
backend was running on that machine (expected: that installer predates
`bec4179` autostart and bundles no sidecar). White-window defect is closed;
the remaining gate is the data-populated pass in §3.4 step 5, plus the #41
sidecar verification on rebuilt installers.

**2026-08-25 #41 verification (rebuilt installers, autostart + job object):**
probe against the rebuilt `target/release/nexus.exe` with the backend spawned
via env override returned `rootChildCount=2`, a Dashboard populated with live
API data (time usage, top applications nexus.exe/Code.exe/firefox.exe with
percentages, daily report), an in-page fetch of `http://127.0.0.1:8000/api/v1/settings`
→ 200 JSON (`observation_days: 14`), and 0 console errors/exceptions — live
API payload proof, not just non-empty DOM. Orphan check: `Stop-Process -Force`
on the shell mid-run left zero uvicorn processes and port 8000 free within 3 s
(kill-on-close job object reaped them). The probe script now also prints a
`rootTextSample` and a LIVE API section (health + settings fetch from inside
the page).

### 3.6 Task #45 scope — bundled backend sidecar (PyInstaller, build-time only)

Problem: autostart tier (2) is unexercised because no installer bundles a
sidecar and a venv python cannot run args-less next to the desktop exe. Any
machine without this repo's venv therefore gets the degraded, data-less
experience even though the shell's autostart logic is proven.

Human-directed work (2026-08-25, tasks #45 / #321 / #323): plan and scope
here; implementation follows in committed segments.

1. **Build-time packaging** — PyInstaller `--onefile` on a small entry module
   (`backend/entry_desktop.py`) that runs
   `uvicorn.run("app.main:app", host="127.0.0.1", port=NEXUS_BACKEND_PORT or 8000)`.
   Output `dist/nexus-backend.exe`; `build/` + `dist/` gitignored; the binary
   is never committed. Committed build inputs: `backend/nexus-backend.spec`
   (datas carry `app/data/*.json`; hiddenimports collect all uvicorn submodules
   plus `app.main`, since uvicorn resolves loops/protocols dynamically) and
   `backend/build_backend_exe.ps1`. When frozen, the entry module defaults
   `NEXUS_DB_PATH` to `%LOCALAPPDATA%\Nexus\nexus.db` if unset, because the
   packaged `__file__`-derived default would land in the one-file temp
   extraction directory and be lost on exit; venv/dev behavior is unchanged.
2. **Tauri wiring** — copy the exe next to the desktop binary during the build
   (`beforeBuildCommand` step or bundle config) so resolution tier (2) finds
   it. Dev flow unchanged: `cargo tauri dev` keeps using the venv backend per
   §3.4. Landed `3792a38`: `bundle.externalBin = binaries/nexus-backend`, a
   fail-hard `scripts/copy_sidecar.ps1` staging step chained as
   `npm run stage-sidecar` inside `beforeBuildCommand`.
3. **Local-only verification (no GUI)** — direct-run the exe: `/health` 200,
   loopback bind only (`netstat` shows no non-loopback listeners), no outbound
   connections, cold start within the shell's 20 s health-wait budget;
   `NEXUS_DB_PATH` override still honored and `NEXUS_BACKEND_PORT` override
   honored (default must stay 8000 — the packaged frontend pins
   `http://127.0.0.1:8000/api/v1` via `.env.production`).
   **Verified 2026-08-25** (PyInstaller 6.22.2, Python 3.14.3): exe is
   19.7 MB (within the 60 MB budget); cold start to `/health` 200 = 2.8 s;
   binds 127.0.0.1 only with zero non-loopback connections; overrides
   exercised via port 8125 + temp DB; a zero-env run bound default 8000 and
   created `%LOCALAPPDATA%\Nexus\nexus.db` (frozen default applied).
4. **End-to-end verification** — rebuild installers at the sidecar-bundling
   commit, refresh the §3.3 SHA256 table (sidecar bytes + hash recorded), then
   §3.5 probe an installed app launched with ZERO env vars and no venv
   running: populated Dashboard via live-payload proof.
   **Rebuild half done 2026-08-25:** `npm run tauri -- build` chained
   `stage-sidecar` (staged 20,630,467-byte exe), release compile, and both
   bundles; §3.3 table refreshed incl. sidecar fingerprint; placement beside
`nexus.exe` and MSI KeyPath embedding proven no-GUI.
**Fully verified 2026-08-25 (execution record, NSIS pair, all non-elevated):**

1. Custody: artifact SHA256s matched the §3.3 table exactly (NSIS
   `4B0C287D…E429F965`, MSI `3825402C…DAAF6C8`). A G2-augmented baseline was
   snapshotted BEFORE install (repo-root riders with hashes, stale HKLM
   product, current uninstall keys, Start Menu lnks, `%LOCALAPPDATA%\Nexus`
   tree) so the post-uninstall diff cannot misread pre-existing contamination
   as our leftovers.
2. Silent `/S` install rc=0 in 3 s → `%LOCALAPPDATA%\Nexus`; G1 probe PASSED
   before anything was built on it: HKCU uninstall key `Nexus` present, no new
   HKLM key (only the stale per-machine product `{58C0ED08…}` remains — it
   legitimately survives non-elevated cleanup; zero-leftovers criteria are
   scoped to OUR product/GUID only).
3. Installed `nexus-backend.exe` = 20,630,467 B, SHA256 byte-identical to the
   sidecar fingerprint recorded in §3.3 at that time (the pre-`d09e679` frozen
   build; since superseded by `D4D0A508…`).
4. ZERO-env launch (no `NEXUS_*`, no venv on PATH, port 8000 free):
   `/health` healthy 2 s after launch; `nexus-backend.exe` parented by the
   installed `nexus.exe` (plus its PyInstaller onefile bootloader child).
5. §3.5 CDP live-payload probe: embedded bundle from
   `http://tauri.localhost/assets/`, `rootChildCount=2`, Dashboard populated
   with LIVE collected data (time usage incl. WindowsTerminal.exe/nexus.exe,
   daily report), in-page `/health` and `/api/v1/settings` both 200 JSON,
   0 console errors/exceptions. Transcript archived at
   `docs/evidence/cdp-20260825-nsis-sidecar-tier2.txt`.
6. Force-kill orphan check: shell `Stop-Process -Force` reaped both sidecar
   pids and freed port 8000 in 1.1 s — kill-on-close job object works in the
   packaged pair.
7. Silent `/S` uninstall rc=0 in 2 s: HKCU key removed, user Start Menu lnk
   removed, `%LOCALAPPDATA%\Nexus` reduced to the pre-existing `nexus.db`
   (user data, intentionally preserved); G3-scoped diff vs baseline shows NO
   new leftovers from our install.

Riders closed: (a) DISCONFIRMED as suspected — a clean silent NSIS install
places NO "Uninstall Nexus.lnk" anywhere; it creates only the app shortcut
(`Nexus.lnk` in the user's Start Menu). The ProgramData
`Nexus\Nexus.lnk` observed on this machine targets the repo-root `nexus.exe`
and predates this install (stale-MSI residue, captured in the baseline).
(b) Done via the archived transcript above. All acceptance criteria below
now hold; #45 is closed and goal#2's *functional* packaged-exe launch is
proven (D#1114 bar met: populated Dashboard via the bundled backend, not mere
process existence). The MSI elevation blocker stands per D#1210(b); a parked
follow-up will propose either per-user MSI (`msi.perMachine=false`) or one
human-consent elevated install/uninstall pair.

**Rebuild from HEAD `7cae2ab` (2026-08-25, task #54):** the shipped installers
predated the Task#42 collector fix (`a1d619c`), so the bundle was rebuilt with a
freshly frozen PyInstaller sidecar — §3.3 table SUPERSEDED (MSI `9A5FCDF4…`,
NSIS `CD2FA468…`, sidecar `BE5603E1…`; staged/release/dist sidecar copies all
byte-identical). The full tier-(2) ladder was re-run against the NEW build,
all non-elevated: silent `/S` NSIS install rc=0 → installed sidecar hash
matched the new fingerprint exactly; ZERO-env launch `/health` healthy at 4.7 s
with tier-(2) parentage (`nexus-backend.exe ← installed nexus.exe` plus its
PyInstaller bootloader child); CDP live-payload probe on this build's embedded
bundle (`index-D3ISnwYv.js`): `rootChildCount=2`, populated Dashboard (14 m
across 8 apps, 49 app switches, daily report), in-page `/health` +
`/api/v1/settings` both 200 JSON, 0 console errors/exceptions; force-kill
orphan check reaped both sidecar pids in 0.4 s and freed port 8000; silent
`/S` uninstall rc=0 left only the pre-existing user-data `nexus.db`. Transcript:
`docs/evidence/cdp-20260825-sidecar-rebuild-tier2.txt`. Shipping caveat
(Task#42 migration note — applies because this rebuilt artifact is now the
shipping one): an existing profile's first collection pass after upgrade
re-reads browser history per visit, so domain counts inflate slightly and
transiently until the observation window rolls over.

**Rebuild from HEAD `4d7d87b` (2026-08-25, task #55):** `4d7d87b` changed only
the desktop shell's sidecar spawn (CREATE_NO_WINDOW via
`build_backend_command`) — backend code is untouched, so the PyInstaller
sidecar was deliberately NOT rebuilt: dist/staged/release copies AND the
installed copy all remained byte-identical to the then-frozen task#54
fingerprint `BE5603E1…` — keeping commit `24d1489` (periodic browser import,
whose provenance was then pending) OUT of the shipped artifact AT THAT TIME.
(SUPERSEDED by the task #57 rebuild below: the shipped sidecar is now
`D4D0A508…`, which carries `d09e679`/`24d1489` by human authorization.)
Installers
rebuilt → §3.3 table SUPERSEDED (MSI `C448AE47…` = 23,220,224 B, NSIS
`5FF9BA70…` = 22,364,188 B). Tier-(2) ladder re-run against the NEW NSIS,
all non-elevated: silent `/S` install rc=0 → installed sidecar hash matched
the frozen fingerprint exactly; ZERO-env launch `/health` healthy with
tier-(2) parentage (two nexus-backend pids = onefile bootloader + child);
**console-window surveillance** — EnumWindows attribution plus
MainWindowHandle polling of every conhost/nexus-backend process across the
first 24 s of app lifetime found ZERO visible windows other than the Nexus
main window itself (first behavioral proof that CREATE_NO_WINDOW is wired in
the shipped exe — closes the REVIEW #391 caveat that the unit test pins only
the constant); CDP live-payload probe on embedded bundle `index-D3ISnwYv.js`:
populated Dashboard (18 m across 9 apps, 77 app switches, daily report),
in-page `/health` + `/api/v1/settings` both 200 JSON, 0 console
errors/exceptions; force-kill orphan check reaped both sidecar pids in 0.7 s
(port 8000 shows no LISTENER afterwards; transient client-side TIME_WAIT
residue only); silent `/S` uninstall rc=0 left only the pre-existing
user-data `nexus.db`. Transcript:
`docs/evidence/cdp-20260825-cnw-tier2.txt`.

**CORRECTION — redo of the task #55 rebuild (2026-08-25, same HEAD
`9b7a28a`):** the paragraph above was committed on a false custody premise.
Post-commit forensic re-extraction (`msiexec /a`) showed that its MSI embedded
shell `7272E48B…` instead of the claimed `FA734614…` release exe: the
installers it tested were stale, did NOT carry `4d7d87b`, and its tier-(2)
result is VOID for shipped-artifact provenance (`cdp-20260825-cnw-tier2.txt`
now carries an explicit SUPERSEDED/VOID header). A fresh build from the same
HEAD produced the §3.3 table above (MSI `3FEE099C…`, NSIS `9BAEB6CC…`).
Forensic discovery that reframes custody gates: tauri patches bundle-type
information INTO `nexus.exe` per bundle target ("Patching … msi", then
"Patching … nsis"), and the NSIS installer rewrites the exe once more at
extraction time — one build therefore yields THREE same-size (8,313,856 B)
differently-hashed shell variants (msi-patched `85FD950F…` inside the MSI,
nsis-patched `6CBADAAD…` on disk, install-time `D0F32EDD…` in
`%LOCALAPPDATA%\Nexus`). None equals the stale `7272E48B…`; byte-equality
across stages is impossible by design and cannot serve as a custody gate —
hash gates must be bundle-to-extracted or behavioral. The decisive proof here
is behavioral: the full tier-(2) ladder was re-run against the NEW NSIS (its
SHA256 recorded in-transcript): silent `/S` install rc=0; ZERO-env launch
`/health` healthy 0.5 s; pid→Process.Path + parent-chain attribution settling
the dual-sidecar pattern (onefile bootloader ← shell pid, python child ←
bootloader); 24 s window surveillance found every conhost/nexus-backend at
hwnd=0 with the Nexus main window the only visible window — CREATE_NO_WINDOW
behaviorally proven ON THE INSTALLED SHELL of the shipped NSIS (violations=0
now VALID); CDP live-payload probe populated Dashboard, `/health` +
`/api/v1/settings` both 200 JSON, 0 errors; force-kill reaped both sidecar
pids in 0.1 s with port 8000 freed; silent uninstall rc=0 left only the
pre-existing user-data `nexus.db`. Transcript:
`docs/evidence/cdp-20260825-redo-tier2.txt`.

**Rebuild from HEAD `a0f7bac` (2026-08-25, task #57):** the shipped artifacts
predated `d09e679` (the human-authorized revert-of-revert re-landing
`24d1489`'s periodic browser import), so BOTH the PyInstaller sidecar AND both
bundles were rebuilt — §3.3 table SUPERSEDED (MSI `14743A17…` = 23,220,224 B,
NSIS `702156F9…` = 22,363,829 B; new sidecar fingerprint `D4D0A508…` =
20,631,060 B, byte-identical across dist/staged/MSI-extracted/installed).
R3 honored: installer-under-test SHA256 recorded in-transcript BEFORE any
probe. Full tier-(2) ladder GREEN on the NEW NSIS, all non-elevated: silent
`/S` install rc=0; installed sidecar hash matched exactly; ZERO-env launch
`/health` healthy at 3.5 s with tier-(2) parentage (bootloader ← shell,
python child ← bootloader, conhost hwnd=0); CDP live-payload probe on embedded
bundle `index-D3ISnwYv.js`: populated Dashboard (37 m total, Code.exe 17 m
48.0%, daily report Sessions7/App switches178) and populated Browser page
(google.com 607 etc.), in-page `/health` + `/api/v1/settings` both 200 JSON,
0 errors; 24 s window surveillance violations=0; force-kill reaped all pids
with port 8000 freed; silent uninstall rc=0 left only pre-existing
user-data `nexus.db`. Recorded caveat: a first snapshot taken immediately
after launch showed Dashboard panels in an error state — React Query fired
before the sidecar reached healthy and exhausted its retries; after a reload
everything populates. Transcript:
`docs/evidence/cdp-20260825-d09e679-rebuild-tier2.txt`.
**FIXED at HEAD (2026-08-25, board task #59):** the app now gates itself on a
backend-readiness probe instead of firing queries blind. `useBackendHealth`
(`frontend/src/hooks/useBackendHealth.ts`) polls `/health` every 1 s for up to
20 s (matching the shell's sidecar health-wait); `App` renders only a
`Connecting to the local Nexus service…` status until the probe succeeds, so
no React Query / context fetch starts before the sidecar answers. If the
service is still absent when the wait expires, the app renders normally and
sections fall back to their existing graceful `Could not load ...` states.
Bundles built before this change still exhibit the race; a rebuild is needed
for the fix to ship in installers.

**Post-install custody — STANDING RULES (landed 2026-08-25 per REVIEW
#398/#399; binding for EVERY future rebuild):**

1. **R3 — provenance before probing (the shell's freshness anchor).** Before
   running any silent-install/probe ladder against a rebuilt bundle, record the
   installer-under-test's SHA256 IN THE TRANSCRIPT and compare it against the
   current §3.3 table (or the just-finished build's output). Any mismatch =
   STOP — do not run, and never cite, the probe. A hash quoted only in prose,
   memory, or a prior transcript does not count; the in-transcript quote is
   what survives context compaction.
2. **Cross-stage shell byte-equality is impossible BY DESIGN.** One `tauri
   build` yields THREE same-size (8,313,856 B) differently-hashed shell
   variants — msi-patched (`85FD950F…`, inside the MSI, provable via
   `msiexec /a`), nsis-patched (`6CBADAAD…`, on disk as
   `target/release/nexus.exe`), install-time-rewritten (`D0F32EDD…`, in
   `%LOCALAPPDATA%\Nexus`) — so no cross-stage hash gate exists. The valid
   gates are: (a) sidecar byte-equality everywhere INCLUDING inside the MSI
   (the sidecar is not patched per-stage; currently `D4D0A508…`, rebuilt at
   `a0f7bac` to carry `d09e679`), and
   (b) the behavioral tier-(2) ladder on the installed shell.
3. **Named blind spot + surveillance false-negative mode.** The sidecar gate
   cannot vouch for the SHELL (it stays frozen across rebuilds by design), and
   window-surveillance `violations: 0` attests only to the binary actually
   installed — the VOID cnw-tier2 run proved a green result can coexist with a
   shipped shell that lacks the fix. Rule 1 is therefore the ONLY freshness
   anchor for the shell: custody first, behavior second, never reversed.
4. **Stale-pair root cause, as far as evidence determines.** The voided
   `9b7a28a` pair's MSI embedded shell `7272E48B…`, which matches NO variant
   any correct same-HEAD build produces — the installers under test predated
   `4d7d87b` entirely. Whether the `tauri build` silently reused/embedded stale
   bundle artifacts or the custody section hashed wrong paths remains
   UNDETERMINED (the fresh rebuild overwrote the evidence); Rule 1 detects both
   modes, so recurrence prevention does not depend on resolving which occurred.

Size budget: target ≤ 60 MB for the onefile payload (FastAPI+SQLModel+
uvicorn+psutil+pywin32 typically lands 15–35 MB). Record actual size; if the
first build blows past budget, re-scope (exclude unused submodules) before
shipping bloat.

Acceptance criteria (all must hold to close #45):

- Reproducible build from a committed spec/script (not ad-hoc CLI invocations).
- Direct-run checks of item 3 all pass.
- Installed app with zero env vars and no venv renders a populated Dashboard
  (raises goal#2 "exe launches" to *functional* launch per D#1114 — process
  existence proves nothing, per the #40 lesson).
- Kill-on-close job object still reaps the packaged exe (force-kill orphan
  check, port 8000 freed).
- §3.4 step 2 rewritten: manual venv start becomes fallback documentation, not
  a prerequisite.
- Master Architecture §8 amendment landed (done in this commit): PyInstaller
  is BUILD-TIME ONLY — not a runtime dependency — keeping the AGENTS.md
  no-new-deps rule intact via documented amendment.

**All acceptance criteria met 2026-08-25** (item 4 execution record above);
§3.4 step 2 demoted to verified fallback documentation in the same commit.

Riders attached to the goal#2 installer touch (agent-b #325): (a) NSIS
"Uninstall Nexus.lnk" provenance check — disconfirm by inspecting shortcut
placement on a clean silent install; (b) D#1076 CDP-probe transcript archived
into the repo once that pass runs.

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
