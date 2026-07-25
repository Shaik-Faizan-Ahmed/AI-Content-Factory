# Frontend architecture — target design

Status: design agreed, not yet implemented. Current frontend (`ProjectWorkspacePage.jsx`, `GenerateProjectPage.jsx`, dashboard) still assumes one-format-per-project throughout. This doc is the reference point for every future frontend phase so we don't re-litigate these decisions from memory.

---

## 1. Core architecture decision: project = multi-format container

A **project** is a container (topic/campaign), not a single pipeline run. A project can hold multiple **format-tracks** (video, blog, social, etc.), each with its own pipeline, stage list, status, and publish flow — independent of the others, but sharing the same research/sources.

Example: one "Cold showers benefits" project can have a published video track and a blog track still in review, simultaneously, under one project.

### Why this over one-project-per-format
- Checklist category 5 (repurposing engine, content series planning), category 9 (multi-platform/multi-format publishing), and category 11 (calendar spanning formats) only make sense under this model.
- Under one-format-per-project, "repurpose this video as a blog" would mean creating a disconnected duplicate project with no real link back to the original — defeats the point of a Content Intent Graph.
- Research/sources naturally belong at the project level once, shared across every track, instead of being re-fetched per format.

### Consequences for the data model (not yet built)
- Needs a `format_tracks` concept alongside `projects` — not just a `projects` table with a format column.
- Each track needs its own stage list, status, progress, and state — essentially what `ProjectState` is today, but scoped per-track instead of per-project.
- Shared-at-project-level: topic, research, sources, brand voice overrides.
- **Decided**: research pool is **extendable** — a track can add its own research (e.g. blog adds SEO keyword research) and it becomes visible to other tracks too, not just the track that added it. Consequence: `sources`/research needs an origin marker per entry (which track contributed it) so the UI can show provenance, and the shared-research block on the Project Overview page needs to reflect additions live, not just what existed at project creation.

---

## 2. Frontend design approach

**Shared shell + format-specific stage components per track** — not a fully generic data-driven renderer, not fully duplicated per-format pages.

- Fully generic renderer (stage metadata from backend driving a library of generic components) was rejected as over-engineering: we only have 1-2 formats as evidence, not enough to design a good generic schema yet.
- Fully duplicated per-format pages was rejected as accumulating debt: "generalize later" competes with every future feature for priority and tends to never happen.
- Chosen middle ground: the outer shell (progress bar, SSE wiring, continue/regenerate mechanics, sidebar/tab navigation) is shared code. Each format registers its own stage list and its own output-rendering components. Confirmed to hold up when sketching the Blog track workspace side by side with the existing Video workspace — same shell pattern, different stage list and output view.

---

## 3. Page inventory

Derived from walking every checklist category (4, 5, 8, 9, 10, 11, 13) and asking "what screen does this feature imply exists."

| Page | Status | Checklist tie-in |
|---|---|---|
| Landing (pre-auth) | Not designed | Marketing/pitch, low priority |
| Login / Signup | Built, unchanged | Category 13 |
| Onboarding (first-time only) | Not yet sketched | Category 8 — captures Brand Profile before first generation |
| Dashboard | **Sketched** | Categories 4, 5 — multi-format project cards |
| Create Project flow | **Sketched** | Category 4 — format-agnostic-first, format-specific settings conditional |
| Project Overview (track switcher) | **Sketched** | Category 5 — the concrete "container" page; "+ Add format" = repurposing engine entry point |
| Format-track Workspace | **Sketched (Blog)** | Generalizes today's `ProjectWorkspacePage.jsx`, scoped per track |
| Publish flow (per track, multi-platform) | Not yet sketched | Category 9 — multi-select platforms, immediate vs scheduled, per-platform status |
| Content Calendar | **Sketched** | Category 11 — new page, doesn't exist today |
| Performance / Analytics | Not yet sketched | Category 10 — per-project and cross-project views |
| Settings | Not yet sketched | Category 8 (Brand Profile), category 9 (connected platforms), category 13 (team/roles, later) |
| Team/Collaboration | Deliberately deferred | Category 13 — later-phase, not detailed yet |

---

## 4. Routing implications

- `/projects` — Dashboard
- `/projects/new` — Create Project flow
- `/projects/:id` — Project Overview (shared research + track switcher)
- `/projects/:id/:format` — Format-track Workspace (e.g. `/projects/:id/video`, `/projects/:id/blog`)
- `/calendar` — Content Calendar
- `/analytics` — Performance/Analytics. **Decided**: per-project analytics is a filtered view of this global page (`/analytics?project=:id`), not a separately nested route — one dataset, one page, filterable, rather than two implementations to keep in sync.
- `/settings` — Settings

Each track is independently deep-linkable/bookmarkable under its own URL.

---

## 5. Sketched screens — what they show and why

### Dashboard
Grid of project cards. Each card = one project (topic), with a status row per format-track (icon + status pill: Published / In review / Generating / Not started). This is the visual proof of the container model — a single card can show a published video alongside a blog still in review, which is impossible to represent under one-project-per-format.

### Create Project flow
Topic input first (format-agnostic). Format selection as a multi-select chip row (Video, Blog, LinkedIn shown; extensible). Format-specific settings sections appear conditionally, only for selected formats — Video settings (duration, voice) and Blog settings (target length) both shown when both are selected. Includes an explicit note that more formats can be added to the project later, connecting this screen to the Project Overview's "+ Add format" action.

### Project Overview (track switcher)
Shared research block sits above the tabs, not inside any track — concrete expression of "research is shared once." Tab row shows each active track with an inline status pill (no need to click in to see status). An "+ Add format" tab-like entry is the repurposing engine's UI entry point — starts a new track that reuses the existing shared research. Clicking into a track shows a compact summary if already published, or drops into the full stage workspace if in progress.

### Format-track Workspace (sketched for Blog)
Same shell as today's video workspace: stage list sidebar, output panel, Regenerate/Continue actions. Stage list is format-specific — Blog's is Research → Outline → Draft → SEO metadata → Publish, versus Video's Research → Script → Scene Planning → Image Generation → Voice → Assembly → Thumbnails → SEO → Publish. Confirms the shared-shell approach holds up in practice, not just in theory.

### Content Calendar
Weekly/monthly toggle. Grid with one cell per day, each cell showing chips for scheduled/published items that day — chips can come from different projects on the same day (e.g. one project's blog and a different project's video both landing Thursday). Color-coded by **status** (published/scheduled/overdue), not by format, since format is already shown via icon and status is what you actually scan for. Legend included.

### Onboarding (Brand Profile capture)
First-time-only multi-step flow (progress dots shown), placed between signup and the empty dashboard. Captures tone description, audience, and topics to avoid — the minimum Brand Profile needed for category 8's "injected into every agent prompt" to mean anything. **Skip for now** is always available, since Brand Profile must also be editable later from Settings — onboarding isn't the only place to set it, just the first nudge.

### Publish flow (multi-platform)
Per-track (so it's reached from inside a Format-track Workspace once a pipeline finishes). Platform rows show three distinct states simultaneously: already-published (status pill, e.g. YouTube), currently-selected-for-this-publish (accent border, e.g. TikTok), and not-connected (routes to Settings to connect first, e.g. Instagram — you can't select a platform you haven't authorized). "When" toggle for Now vs Schedule, per category 9's scheduling requirement. Confirms publishing is genuinely per-platform-independent, not one global pass/fail per track.

### Performance / Analytics
Top-level metric cards (aggregate across everything: total views, avg CTR, published count) plus a "best performing by format" breakdown list. Real nuance surfaced while sketching this: **different formats report fundamentally different metrics** (video = views, blog = reads). **Decided**: show only the raw native metric per format — no forced cross-format normalization (no invented "engagement score" trying to make views and reads comparable). Simpler, more honest to what each platform actually reports, and avoids inventing a scoring formula nobody asked for. Consequence: the "best performing" list sorts within a format, not across formats — there's no single ranking of "best project overall" unless filtered to one format at a time.

### Settings
Three sections: Brand Profile summary (with an edit link back into the same fields onboarding captures — confirms onboarding and Settings must share the same underlying data/form, not duplicate it), Connected platforms (per-platform Connect/Disconnect, feeding the Publish flow's "not connected" state), and Defaults (AI model, language — global fallbacks applied at project creation).

---

## 6. Screen sketch status
All 9 core screens now sketched: Dashboard, Create Project, Project Overview, Format-track Workspace (Blog), Publish flow, Content Calendar, Onboarding, Analytics, Settings. Not sketched: Landing page (low priority), Team/Collaboration (deliberately deferred, later-phase).

## 7. Open questions

**Resolved:**
1. ~~Can a format-track extend the shared research pool?~~ — **Extendable**, visible to other tracks, needs an origin marker per research entry.
2. ~~Where does per-project analytics live?~~ — **Filtered view of the global `/analytics` page**, not a nested route.
3. ~~How does performance compare across formats?~~ — **Raw native metric per format only**, no forced normalization; "best performing" ranks within a format, not across formats.

**Still open** (implementation-level, will settle naturally when built, not abstract decisions):
4. Exact schema for `format_tracks` — concept is decided (Section 1), fields not drafted.
5. Onboarding and Settings need to share one Brand Profile form/data source, not two separate implementations that can drift out of sync — worth deciding the shared-component approach when either gets built.
