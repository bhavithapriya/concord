# Concord Overview Page — UI/UX & QA Audit Report

**Scope**: Inspection-only audit of the Concord Overview page (`frontend/app/(app)/overview/page.tsx`) and its direct layout, API, and backend dependencies. No source files were modified.  
**Date**: 2026-11-30  

---

## 1. Executive Summary & Category Verdicts

| Audit Category | Verdict | Basis |
|---|---|---|
| 1. Visual Design | **FAIL** (Medium issues) | Static code & CSS inspection (`overview/page.tsx`, `globals.css`, `tailwind.config.ts`) |
| 2. Dashboard Data | **PASS** (with Medium UX caveat) | Static inspection of `overview/page.tsx` & `backend/app/services/dashboard_service.py` |
| 3. Functionality | **FAIL** (High/Medium issues) | Static inspection of `overview/page.tsx`, `Topbar.tsx`, `Sidebar.tsx`, `MaskBar.tsx` |
| 4. API Integration | **FAIL** (High issue) | Static inspection of `overview/page.tsx`, `lib/api.ts`, `backend/app/api/v1/health.py` |
| 5. Security | **PASS** (RBAC route/PII safe; High role-mismatch on health call) | Static inspection of `rbac.ts`, `dashboard.py`, `dashboard_service.py`, `health.py` |
| 6. Responsiveness & Accessibility | **PARTIAL — NOT TESTED (Live Browser)** | Static CSS/ARIA rules **PASS**; live desktop/tablet/mobile rendering, contrast, and keyboard walkthrough **NOT TESTED** |

> **Browser Evidence Notice**: Live browser verification via Chrome DevTools MCP (`chrome_devtools`) could not be executed because Chrome remote debugging is not active in the local profile (`DevToolsActivePort` unavailable). No browser screenshots or runtime console logs were fabricated; all runtime browser checks are marked **NOT TESTED**.

---

## 2. Detailed Findings by Category

### 2.1 Visual Design
- **Typography & Design System (PASS)**: Self-hosted `IBM Plex Sans` (`400`, `500`, `600`) in `frontend/app/layout.tsx` and `frontend/tailwind.config.ts`, paired with semantic CSS variables in `frontend/app/globals.css`.
- **Sidebar & Topbar Alignment (PASS in code, NOT TESTED visually)**: `AppShell.tsx` uses a sticky `15rem` sidebar on `lg` (`lg:grid-cols-[15rem_1fr]`) and sticky topbar (`sticky top-0 z-20`).
- **Design Issue — Double Borders on Multi-Column Stat Grids (Medium)**:
  - `overview/page.tsx` applies `border-b border-r border-line` to every grid cell inside `.panel` containers (`Human review statistics`, `Clinical data distribution`, `HAPI FHIR R4 Resources`, `System Health`), and `border-b border-r ... last:border-r-0 lg:border-b-0` on KPI cards.
  - Because `.panel` already has a `1px` outer border, cells along the right edge and bottom row create doubled/overlapping borders across desktop, tablet, and mobile breakpoints.
- **Design Issue — Flat Vertical Hierarchy & Standalone Single-Metric Panel (Medium)**:
  - `Feedback records submitted` occupies an entire full-width `.panel` for a single number (`summary.feedback.total`), giving it the same visual footprint as `HAPI FHIR R4 Resources` and `System Health`.
  - Five separate full-width panels stack vertically with uniform weight rather than grouping operational vs. clinical vs. infrastructure telemetry.
- **Design Issue — Locale Formatting Inconsistency (Low)**:
  - `overview/page.tsx` hardcodes `.toLocaleString("en-IN")` for counts and timestamps, whereas other pages (e.g., `hospitals/page.tsx`) use `.toLocaleString()`.
- **Design Issue — Misleading `"Live data"` Badge on Empty State (Low)**:
  - `Connected hospital records` displays `<Status tone="ok">Live data</Status>` even when `hospitalData.length === 0` (`"No hospital source records available."`).
- **Chart Design & Labels (Low)**:
  - `Connected hospital records` uses clean horizontal progress bars with percentages (`% of source records`), while `Matching statistics` and `Clinical data distribution` are text/number grids only with no visual proportion bars or chart labels.

### 2.2 Dashboard Data
- **Real Backend Data Only (PASS)**:
  - `overview/page.tsx` fetches `api.getDashboardSummary()` (`GET /api/v1/dashboard/summary`) and `api.getSystemHealth()` (`GET /api/v1/health/system`).
  - `backend/app/services/dashboard_service.py` computes live SQLAlchemy `COUNT(*)` / `GROUP BY` queries over `ConcordPatient`, `PatientSource`, `MatchResult`, `ReviewRecord`, `FeedbackRecord`, `Encounter`, `Condition`, `Medication`, `Observation`, `Procedure`, and `Allergy`, plus concurrent HAPI FHIR R4 count queries.
  - No fabricated or hardcoded patient/hospital counts exist on the Overview page.
- **Zero-Data / Empty States (Medium)**:
  - When `patients.total === 0 && sources.total === 0 && clinical_records.total === 0`, an explicit `EmptyState` banner (`"No hospital datasets ingested yet"`) renders with a role-gated link to `/ingestion`.
  - However, all five metric panels below it still render with `0`s simultaneously, cluttering the pre-ingestion view.

### 2.3 Functionality
- **KPI Navigation Links (PASS in code)**: Each KPI card checks `canAccessRoute(user?.role, kpi.href)` before rendering a `<Link>` to `/patients`, `/resolution`, `/review`, or `/fhir/transformation`, preventing dead-end clicks for unauthorized roles.
- **Refresh Button (PASS in code)**: `"Refresh dashboard"` re-runs `loadDashboard()`, disabling itself and showing `"Refreshing..."` while in flight.
- **Functional Issue — No Date Filter UI Despite Backend Support (Medium)**:
  - `backend/app/api/v1/dashboard.py` accepts `start_date` and `end_date` query parameters, but `overview/page.tsx` and `api.getDashboardSummary()` expose no date-range filter controls.
- **Functional Issue — No Event-Driven Refresh While Mounted (Low)**:
  - `Topbar.tsx` listens for `"concord:reviews-updated"` to refresh `pendingCount`, whereas `overview/page.tsx` does not subscribe to `"concord:reviews-updated"`.
- **Topbar Search, Notifications, Dropdowns (PASS in code, NOT TESTED in live browser)**:
  - `Topbar.tsx` search submits to `/patients?q=...`; `Ctrl+K` focuses search; notification bell and account menu handle outside-click and `Escape` dismissal.

### 2.4 API Integration
- **API Issue — Guaranteed `403 Forbidden` for `Clinical Reviewer` on `/api/v1/health/system` (High)**:
  - `backend/app/api/v1/health.py` restricts `GET /api/v1/health/system` to `require_roles("Administrator", "Interoperability Operator", "Auditor")`.
  - `overview/page.tsx` calls `api.getSystemHealth()` unconditionally inside `loadDashboard()` for **all** authenticated users, including `Clinical Reviewer`.
  - Consequently, every `Clinical Reviewer` loading `/overview` triggers a failed `403` network request and sees `"Unable to retrieve system health: ..."` in the System Health panel.
- **Error & Partial-Failure Handling (PASS)**:
  - `loadDashboard()` uses `Promise.allSettled()`, so dashboard summary and system health fail independently; `ErrorState` provides a `"Try again"` button; `fhirData.errors` renders a partial-availability notice.
- **Runtime Console Errors & Failed Requests (NOT TESTED)**: Live browser network/console inspection could not run without `DevToolsActivePort`.

### 2.5 Security
- **Role-Based Navigation (PASS)**:
  - `rbac.ts` allows `/overview` for all 4 roles (`Administrator`, `Clinical Reviewer`, `Interoperability Operator`, `Auditor`) and gates KPI links and notification links via `canAccessRoute()`.
  - `backend/app/api/v1/dashboard.py` requires `get_current_active_user`.
- **Sensitive Information Exposure (PASS)**:
  - `dashboard_service.py` and `overview/page.tsx` return and display only aggregated counts and hospital system names; no patient names, DOBs, phone numbers, or identifiers are exposed.
- **Security UX Note — `MaskBar` Visibility on Overview (Low)**:
  - `AppShell.tsx` renders `MaskBar` (`"Patient details are hidden. [Reveal details]"`) on Overview even though Overview displays no patient-level records.

### 2.6 Responsiveness & Accessibility
- **Static Accessibility Checks (PASS)**:
  - Skip-to-content link (`#main`) in `AppShell.tsx`.
  - `:focus-visible` (`2px solid var(--accent)`) and `@media (prefers-reduced-motion: reduce)` in `globals.css`.
  - Semantic `<dl>/<dt>/<dd>` for KPI cards, `<section>` headings, `role="alert"` on `ErrorState`, and icon+text `Status` badges (`never colour alone`).
- **Live Browser Checks (NOT TESTED)**:
  - Desktop (`1440px`), tablet (`768px`), and mobile (`375px`) visual layouts, computed WCAG AA contrast ratios across themes, and keyboard Tab/Focus walkthrough were **NOT TESTED** due to unavailable Chrome DevTools remote debugging.

---

## 3. Prioritized Remediation Backlog

### Critical
- *None identified in static inspection.*

### High
1. **Fix `403 Forbidden` on `/api/v1/health/system` for `Clinical Reviewer`**:
   - Either gate the `api.getSystemHealth()` call and System Health panel on `overview/page.tsx` to roles permitted by `backend/app/api/v1/health.py` (`Administrator`, `Interoperability Operator`, `Auditor`), or allow `Clinical Reviewer` read-only access to `/health/system` if infrastructure status is intended for all roles.

### Medium
2. **Eliminate Double Grid Borders Across Breakpoints**:
   - Replace `border-b border-r` cell borders inside `.panel` grids with CSS `divide-x divide-y` or clean `gap-px bg-line` grid separators so outer `.panel` borders never double up on desktop, tablet, or mobile.
3. **Improve Pre-Ingestion Empty State & Visual Hierarchy**:
   - When `patients === 0 && sources === 0 && clinical_records === 0`, collapse or condense the zeroed-out clinical/matching/FHIR grids behind the `EmptyState` guidance card, and merge `Feedback records submitted` into the `Human review statistics` or `Matching statistics` card instead of a full-width panel.
4. **Execute Live Browser QA Across All 4 Roles & 3 Viewports**:
   - Enable Chrome remote debugging (`chrome://inspect/#remote-debugging`) and capture desktop/tablet/mobile screenshots, contrast checks, keyboard navigation verification, and live network/console logs.

### Low
5. **Standardize Locale Formatting**: Use consistent number/date formatting across `overview/page.tsx` and `hospitals/page.tsx`.
6. **Refine `"Live data"` Badge**: Only show `"Live data"` on `Connected hospital records` when `hospitalData.length > 0` (or reflect actual freshness timestamp).
---

## 4. Remediation Update (2026-11-30)

### Implemented Changes (`frontend/app/(app)/overview/page.tsx`)
1. **Priority 1 — Clinical Reviewer 403 Fix**:
   - Added `SYSTEM_HEALTH_ROLES` (`Administrator`, `Interoperability Operator`, `Auditor`) matching `backend/app/api/v1/health.py`.
   - `loadDashboard()` skips `api.getSystemHealth()` for `Clinical Reviewer` (setting `systemHealth` to `null` and `healthLoading` to `false`), and the `System Health` panel is hidden when `!canViewSystemHealth`. All other roles retain the existing `System Health` panel.
2. **Priority 2 — Event-Driven Dashboard Refresh**:
   - Subscribed `OverviewPage` to `window` `"concord:reviews-updated"` events to invoke `loadDashboard()`, with cleanup via `window.removeEventListener` on unmount/re-bind.
3. **Priority 3 — Visual Corrections**:
   - Replaced `border-b border-r border-line` on stat grids with `gap-px bg-line` inside `overflow-hidden` panels and `bg-surf` cells across KPIs, Human Review, Clinical Data, HAPI FHIR R4, and System Health.
   - Condensed zero-value metric panels when `isPreIngestion` is true (`patients.total === 0 && sources.total === 0 && clinical_records.total === 0`), displaying the `EmptyState` card without redundant zeroed grids below it.
   - Integrated `Feedback submitted` into the `Human review statistics` grid (`lg:grid-cols-5`) and removed the standalone single-metric Feedback panel.
   - Gated the `"Live data"` badge on `hospitalData.length > 0 && summary.sources.total > 0` (showing `"No records"` otherwise).

### Separate Future Improvement (Not Implemented Here)
- **Date Filter UI (`start_date` / `end_date`)**: Recorded as a separate future improvement; `GET /api/v1/dashboard/summary` supports `start_date` and `end_date`, which remains unexposed in the Overview UI.

### Verification Results (Post-Edit)
- **TypeScript Typecheck** (`npm --prefix frontend run typecheck`): **PASS** (0 errors).
- **Frontend Unit & RBAC Tests** (`node --test frontend/tests/overview-audit.test.js frontend/tests/ingestion-workflow.test.js frontend/tests/rbac.test.js frontend/tests/api-contract.test.js frontend/tests/ux-audit.test.js`): **PASS** (22/22 passing):
  - `overview-audit.test.js`: 3/3 passed (role-gated `/health/system` call & panel visibility, `concord:reviews-updated` subscription & cleanup, grid border/empty-state/feedback/badge fixes).
  - `ingestion-workflow.test.js`: 4/4 passed.
  - `api-contract.test.js`: 8/8 passed.
  - `rbac.test.js`: 4/4 passed.
  - `ux-audit.test.js`: 3/3 passed.
- **Live Browser Verification**: **NOT TESTED** (Chrome remote debugging `DevToolsActivePort` not active).

