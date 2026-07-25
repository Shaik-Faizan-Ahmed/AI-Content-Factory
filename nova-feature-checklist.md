# Nova — Master Feature Checklist

Status legend: `[x]` done · `[~]` partially done / needs fixing · `[ ]` not started

---

## 1. Core Pipeline
- [x] Multi-agent orchestration pipeline (Research → Script → Scene Planning → Image Generation → Voice Synthesis → Subtitle Generation → Video Assembly → Thumbnail Generation → SEO → Publishing) — functional end-to-end
- [x] Stateful pipeline execution with per-stage persistence
- [x] Autopilot mode
- [x] Human-in-the-Loop Review mode
- [x] Stage-level retry and regeneration without restarting the full pipeline — `_run_stage` wrapper in `content_workflow.py` catches per-stage exceptions, marks `stage_failed` via `ProjectStatusService.mark_stage_failed` (progress preserved), and blocks on the existing continue-flag/regenerate mechanism until the user fixes it, then resumes via `ProjectFullStateService.load_as_state`
- [x] Graceful degradation — per-stage try/except now isolates failures to a single stage instead of hard-failing the whole project; `last_error` is captured on `ProjectState` and persisted to `state.json` for the frontend to display. (Note: underlying Ollama JSON reliability for Scene Planning is still a separate open item — see Immediate blockers)
- [~] Per-stage audit log (prompt, model, raw output, latency, fallback triggered) — `last_error` gives per-stage failure visibility; full structured audit log (every call, not just failures) still not started

## 2. AI Model Layer
- [x] Cloud AI routing (Google Gemini)
- [x] Local AI routing (Ollama — Llama 3.2)
- [~] Heterogeneous model routing — exists but ad hoc, not a formal router class (formal router class deferred; not done in this pass)
- [~] Automatic fallback chain: Gemini → Ollama → error — present but Ollama output isn't validated/repaired yet
- [ ] Per-stage model selection (not just global toggle)
- [ ] Prompt versioning
- [ ] Prompt A/B testing
- [ ] Quality scoring before showing output to user
- [ ] Automatic prompt improvement from regeneration signals

## 3. RAG and Research Intelligence
- [~] Retrieval Augmented Generation (real web document retrieval into research prompt) — retrieval/scraping mechanically works and is live-tested, but a fact-check of the first real test caught the LLM fabricating a fact not present in (and contradicted by) the actual scraped source; see "Known issues" below. Not safe to call fully reliable yet.
- [x] Source citation tracking — `state.sources` (was silently failing to persist to `state.json` until just now — see "Known issues"); rendered as a Sources card in the frontend
- [ ] Competitor content analysis
- [ ] Trend detection / topic suggestions
- [ ] Semantic deduplication (vector similarity on past projects)
- [~] Knowledge grounding (byproduct of RAG above) — **correction to an earlier entry in this file**: a fact-check of the first live test found the generated script stated a launch year that is factually wrong and does not appear anywhere in the actual scraped source (which repeatedly states a different date). The mechanism runs end-to-end, but grounding accuracy is not yet verified/trustworthy — see "Known issues" below.

## 4. Content Formats
- [x] Video (core pipeline)
- [ ] Blog Post
- [ ] Social Media Posts (Twitter/X, LinkedIn, Instagram captions)
- [ ] Newsletter
- [ ] Podcast (audio-only)
- [ ] Presentation / Slide Deck
- [ ] Infographic
- [ ] Email Campaign
- [ ] Landing Page

## 5. Content Intent Graph
- [ ] Format-agnostic intermediate content representation
- [ ] Output format compilers consuming the same graph
- [ ] Cross-format derivation
- [ ] Repurposing engine (video→blog, transcript→social, newsletter→script)
- [ ] Content series planning (multi-episode continuity)

## 6. Visual and Media Generation
- [x] AI image generation per scene
- [x] SerpAPI real image search alternative
- [ ] Visual style selection (Documentary, Cinematic, Pixar, Anime, Motion Graphics, etc.)
- [ ] Aspect ratio support (16:9, 9:16, 1:1, 4:5) enforced at generation + assembly
- [x] Voice synthesis (Piper TTS)
- [ ] Multiple voice profiles (Male, Female, Narrator, Energetic, Corporate, Funny)
- [ ] Multi-language voice synthesis
- [x] Subtitle generation (.srt)
- [ ] Subtitle on/off toggle
- [ ] Subtitle burn-in to video
- [ ] Thumbnail generation — 3 variants in Review mode, 1 in Autopilot
- [x] Video assembly via FFmpeg

## 7. Multi-Language and Localization
- [~] Script generation in selected language — language param exists, not fully exercised
- [ ] SEO metadata in matching language
- [ ] Subtitles in matching language
- [ ] Auto-localization (derive other languages without full regeneration)
- [ ] Second voiceover track in second language

## 8. Brand and Personalization
- [ ] Brand Profile (tone, audience, taboo topics, example content)
- [ ] Brand Profile injected into every agent prompt
- [ ] Audience persona targeting
- [ ] Tone/sentiment consistency checking + auto-regenerate
- [ ] Hook Agent (first 15 seconds optimization)
- [ ] CTA Agent (end-of-video optimization)
- [ ] Content Intelligence Layer (personalizes defaults over time)

## 9. Publishing and Platform Integrations
- [x] YouTube publishing (YouTube Data API v3 — upload, thumbnail, title, description, tags, category)
- [x] YouTube OAuth 2.0 connect/disconnect with token refresh
- [ ] Instagram publishing (container → publish flow)
- [ ] TikTok publishing
- [ ] Facebook Page publishing
- [ ] LinkedIn publishing
- [ ] Twitter/X publishing
- [ ] WordPress/Medium publishing (blog)
- [ ] Mailchimp/ConvertKit publishing (newsletter)
- [ ] Schedule publishing (date/time per platform)
- [ ] Republish completed projects without regenerating
- [ ] Multi-platform simultaneous publish

## 10. Performance and Analytics
- [ ] Post-publish metrics retrieval (YouTube API — views, watch time, CTR, likes, comments)
- [ ] Performance dashboard per project/format
- [ ] Closed-loop feedback (underperforming styles flagged)
- [ ] Content Intelligence Layer conditioned on performance history
- [ ] Cross-project analytics (best topics/styles/formats)

## 11. Content Calendar and Scheduling
- [ ] Weekly/monthly calendar view
- [ ] Queue projects for scheduled publishing
- [ ] Overdue/upcoming post tracking
- [ ] Cron-safe retry-on-failure for scheduled publishes

## 12. Architecture and Engineering
- [ ] Plugin-style agent registry (new formats via config, not code)
- [ ] Event-driven pipeline (parallel independent stages)
- [x] Celery + Redis task queue (replacing current threading model) — `config/celery_app.py`, `tasks/pipeline_tasks.py` (`run_pipeline_task`, `regenerate_stage_task`); `WorkflowRunnerService` and the `/regenerate` route now dispatch Celery tasks instead of spawning `threading.Thread`s
- [x] SSE for real-time pipeline status (replacing polling) — `GET /projects/{id}/events` streams status/progress/full-state updates; frontend polling loop in `ProjectWorkspacePage.jsx` replaced with `EventSource` via `subscribeToProjectEvents()`
- [ ] Multi-tenancy with per-user resource isolation
- [ ] Worker pool for concurrent pipeline execution across users
- [ ] AI-generated content watermarking/disclosure metadata

## 13. Platform and User Management
- [x] JWT-based authentication with bcrypt password hashing
- [x] Per-user data isolation across projects/assets
- [x] Multi-user support with separate project libraries
- [ ] Settings page (connected platforms, Brand Profile, default preferences)
- [ ] Team/collaboration (share, comment, approve/reject collaboratively)
- [ ] Public preset/template marketplace
- [ ] Role-based access (creator, reviewer, admin)

## 14. Developer and Academic Features
- [ ] Structured audit trail (full metadata per agent call)
- [ ] Explainability layer (show model/prompt/sources used)
- [ ] Content authenticity metadata embedded in media
- [ ] Full REST API for third-party integration

---

## Architecture decisions

### Project = multi-format container (decided, not yet implemented)
Decided: a "project" is a container (topic/campaign) that can hold multiple **format-tracks** (video, blog, social, etc.), each with its own pipeline/stages/status/publish flow — not a 1:1 project-per-format model. E.g. one "Cold Showers" project can have a video track (published) and a blog track (in review) simultaneously, sharing the same research/sources.

Why: categories 5 (repurposing engine, content series planning), 9 (multi-platform/multi-format publishing), and 11 (calendar spanning formats) only make sense under this model — under one-format-per-project, "repurpose as blog" would mean creating a disconnected duplicate project, which defeats the point of the Content Intent Graph.

Consequences flagged, not yet resolved: needs a `format_tracks` concept in the data model (not just `projects`), routing changes (`/projects/:id` overview + `/projects/:id/:format` per track), a dashboard that shows multi-format status per project instead of one icon, and a project page with a track-switcher UI instead of one linear workspace. None of this is built yet — current frontend (`ProjectWorkspacePage.jsx`, `GenerateProjectPage.jsx`) still assumes one-format-per-project throughout.

Frontend design approach agreed for building toward this: shared shell (SSE wiring, continue/regenerate mechanics, progress tracking) + format-specific stage components per track, rather than either a fully generic data-driven renderer (over-engineering with only 1-2 formats as evidence) or fully duplicated per-format pages (accumulates debt). Full frontend design work not started yet — in progress as of this note.

## Phase progress (against the 8-phase roadmap)
- **Phase 1 — Orchestration hardening: COMPLETE (verified on disk).**
  - `models/project_state.py` — added `last_error: Optional[dict]` field
  - `services/project_status_service.py` — added `mark_stage_failed()` (preserves progress, sets status=`stage_failed`)
  - `services/project_full_state_service.py` — added `load_as_state()` (rebuilds `ProjectState` from `state.json`, filters unknown keys); `save()` now persists `last_error`
  - `workflows/content_workflow.py` — replaced blanket try/except with per-stage `_run_stage()` wrapper: catches failure → marks stage failed → blocks on existing continue-flag/regenerate mechanism → reloads state → resumes, without hard-failing the whole project
  - `api/routes/project_routes.py` regenerate whitelist confirmed consistent with `_run_stage` call sites (research, script, scene_planning, image_generation, voice_generation, video_review, thumbnail_generation, seo_generation); `subtitle_generation` and `publishing` intentionally excluded (handled separately)
  - Not done in this pass (deferred to later in Phase 1/2 per roadmap): formal model router class, structured output validation across all stages, full structured per-call audit log
  - All 4 files passed a syntax compile check
- **Phase 2 — Celery + Redis + SSE: COMPLETE (verified on disk, syntax-checked).**
  - `config/celery_app.py` — new Celery app, Redis broker (`/0`) + result backend (`/1`), both overridable via `CELERY_BROKER_URL`/`CELERY_RESULT_BACKEND` env vars
  - `tasks/pipeline_tasks.py` — `run_pipeline_task` (full pipeline, replaces the old `threading.Thread` in `WorkflowRunnerService`) and `regenerate_stage_task` (single-stage regen, replaces the old `_run_regenerate` thread in `project_routes.py`)
  - `workflows/content_workflow.py` — added `run_single_stage()` so both the regenerate task and (previously) the routes layer share one stage→agent mapping instead of duplicating an if/elif chain
  - `services/workflow_runner_service.py` — now calls `run_pipeline_task.delay(...)` instead of spawning a thread
  - `api/routes/project_routes.py` — `/regenerate` dispatches `regenerate_stage_task.delay(...)`; new `GET /projects/{id}/events` SSE endpoint streaming status/progress/full state
  - `api/dependencies.py` — new `get_current_user_sse` (JWT via `?token=` query param, since browser `EventSource` can't set an `Authorization` header)
  - `services/continue_flag_service.py` — **no changes needed**, already disk-based (touch/check/unlink under `storage/projects/{id}/`), so it works across the separate Celery worker process as-is
  - Frontend: `projectService.js` gained `subscribeToProjectEvents()`; `ProjectWorkspacePage.jsx`'s `setInterval`-based polling (`pollRef`/`schedulePoll`/`pollInterval`) replaced with an `EventSource` subscription, relying on the browser's native auto-reconnect on transient errors
  - New `backend/requirements.txt` (didn't exist before — best-effort reconstruction from actual imports, not exhaustively verified against the venv) and `docs/celery-redis-setup.md` (Windows Redis install options, why `--pool=solo` is required, process start order, why the API and worker must share a working directory)
  - Not done in this pass: `task_acks_late`/idempotent retry handling (deliberately skipped — regenerating a stage isn't idempotent, e.g. re-publishing to YouTube), multi-tenancy/worker-pool-per-user (that's category 12's separate unchecked items)
- **Phase 3 — RAG (real web retrieval + citations): COMPLETE and LIVE-TESTED end-to-end.**
  - `services/web_search_service.py` — originally built against Google Custom Search JSON API, but that required Google Cloud project setup (API enablement + billing) that hit a `PERMISSION_DENIED` wall we couldn't resolve quickly. **Swapped to SerpAPI's `engine=google` web-search endpoint instead** (same account already used for real image search) — reads `SERPAPI_RAG_KEY` first, falls back to the existing `SERPAPI_KEY` if that's not set, so it works immediately without requiring a second paid key. Returns the same `{title, url, snippet}` shape, so nothing downstream changed.
  - `services/web_scraper_service.py` — stdlib-only (`urllib` + `html.parser`) page fetcher and text extractor; strips scripts/styles/nav/footer tags; truncates to 6000 chars per page; no new pip dependencies
  - `services/rag_service.py` — orchestrates search → scrape → chunk → grounded context string; scrapes top 3 of 5 results; falls back to snippets-only if scraping fails; falls back to empty context if search unavailable (pipeline still runs)
  - `models/project_state.py` — added `sources: list` field (`[{title, url, snippet}]`)
  - `agents/research_agent.py` — fully rewritten: RAG retrieval first, grounded prompt when docs available, graceful degradation prompt when not; sources saved to `state.sources`
  - `agents/script_agent.py` — research prompt label updated to "use this as your factual source of truth"
  - Frontend `ProjectWorkspacePage.jsx` — Research panel now shows a Sources card below the research text with clickable citation links (title + snippet + URL), only when sources exist
  - `.env` — added `SERPAPI_RAG_KEY=` (blank by default, optional); `GOOGLE_SEARCH_API_KEY`/`GOOGLE_SEARCH_CX` left in place but no longer used by this service (kept in case Google Cloud access gets sorted out later and someone wants to switch back)
  - **Live-tested successfully (mechanism)**: Celery worker logs confirmed `[WebSearchService] '<topic>' → 5 results` → `[RAGService] Scraped: ...` → `[RAGService] Context built: 2454 chars from 2 documents`. **However**, a subsequent fact-check found the generated script contained a fabricated fact contradicted by the actual scraped source — correcting the over-confident claim originally written here. See "Known issues" below for the full writeup and root-cause hypothesis.
  - Real gotcha hit and fixed during testing: a force-killed Celery task from an earlier Ctrl+C left an **unacknowledged message stuck in Redis**, which got redelivered and silently re-ran on every worker restart (looked like "stuck on the old topic"). Fixed with `redis-cli -n 0 flushdb` to clear the broker queue. Worth remembering if a stale/repeated task ever reappears after a hard worker kill.
- **Phase 4 — Content Intent Graph + blog compiler:** not started
- **Phase 5 — Remaining formats + multi-language:** not started
- **Phase 6 — Brand Profile, persona targeting, remaining publishers:** not started
- **Phase 7 — Analytics, feedback loop, content calendar:** not started
- **Phase 8 — Settings/collaboration polish, audit/explainability writeup, REST API docs:** not started

## Known issues

### RAG fact-check failure (found post-Phase-3, not yet fixed)
A live test on topic "Cockroach Janatha Party" produced a research report and script both stating the party was "launched in 2023." A fact-check (real web search + directly fetching the actual scraped page) found this is **wrong** — the party was founded 16 May 2026, confirmed by Wikipedia, the official movement site, and multiple independent news-adjacent sources. The scraped page itself (`thecockroachjantaparty.org.in`) states "founded in May 2026" repeatedly and never mentions 2023 anywhere.

Two distinct, compounding problems identified:
1. **Wrong source picked.** The scraped page explicitly self-identifies as an unofficial fan/satire commentary site ("not affiliated with the movement"), not the real official site (`cockroachjantaparty.org`, a different domain). SerpAPI's top 5 results included several copycat/SEO-boosted domains; the scraper grabbed one of the unofficial ones.
2. **LLM fabricated a fact even the (wrong) source didn't contain.** Root-cause hypothesis, not yet confirmed by re-running with instrumentation: `rag_service.py`'s `_DOC_MAX_CHARS = 2000` truncates each scraped document to the first 2000 characters in DOM order. That page's HTML has a large block of member/supporter name-cards appearing before the actual "founded in May 2026" text, so the truncation likely cut the real date out of what the LLM ever saw — leaving it to confabulate a plausible-sounding but fabricated one, and to mischaracterize ordinary supporter-wall names as "founding members."

**Not fixed yet** (user chose to note and move on rather than fix immediately). Two independent angles worth addressing whenever this is picked up: (a) prefer canonical/official sources over unaffiliated commentary sites during retrieval, (b) stop truncating scraped text by raw DOM-order character count — strip repetitive boilerplate first, or summarize before truncating, so truncation doesn't silently discard the actual facts.

### `sources` field was not being persisted (found and fixed in this session)
`ResearchAgent` sets `state.sources`, but `ProjectFullStateService.save()` used a manual field whitelist that didn't include `sources` — same bug class as the Phase 1 `last_error` gap. Result: the Sources card in the frontend has never actually rendered in any test run to date, silently. **Fixed**: `sources` added to the `save()` whitelist. Not yet re-verified with a fresh test run (do that before trusting the Sources card works).

## Immediate blockers (fix before anything else)
1. ~~Ollama/llama3.2 not producing clean JSON for Scene Planning~~ — not reproduced in the latest live test (clean JSON parsed successfully, 3/3 scenes, correct total duration). Downgrading from "blocker" to "watch for recurrence" — this may have been intermittent rather than systemic; still worth adding output validation/repair eventually rather than assuming it's fully fixed.
2. No **structured output validation / repair layer** for LLM responses — needed before Quality Scoring or Prompt A/B Testing can mean anything.

Want me to go through category 1 or 2 first and start fixing/building against this checklist?
