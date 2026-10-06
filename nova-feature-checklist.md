# Nova — Master Feature Checklist

Status legend: `[x]` done · `[~]` partially done / needs fixing · `[ ]` not started

---

## 1. Core Pipeline
- [x] Multi-agent orchestration pipeline (Research → CIG → Script → Scene Planning → Image Generation → Voice Synthesis → Subtitle Generation → Video Assembly → Thumbnail Generation → SEO → Publishing)
- [x] Stateful pipeline execution with per-stage persistence
- [x] Autopilot mode
- [x] Human-in-the-Loop Review mode
- [x] Stage-level retry and regeneration without restarting the full pipeline
- [x] Graceful degradation — per-stage `_run_stage` wrapper isolates failures, captures `last_error`, blocks on continue-flag until user resolves
- [~] Per-stage audit log — `last_error` gives failure visibility; full structured audit log (every call, not just failures) not started

---

## 2. AI Model Layer
- [x] Cloud AI routing (Google Gemini 2.0 Flash)
- [x] Local AI routing (Ollama — Llama 3.2)
- [x] Heterogeneous model routing via `AIService` — routes Gemini → Ollama based on `ai_model` field
- [x] Automatic fallback chain: Gemini fails → Ollama fallback → error with clear message
- [ ] Per-stage model selection (not just global toggle)
- [ ] Prompt versioning
- [ ] Prompt A/B testing
- [ ] Quality scoring before showing output to user
- [ ] Automatic prompt improvement from regeneration signals

---

## 3. RAG and Research Intelligence
- [x] Retrieval Augmented Generation — SerpAPI search → scrape → grounded prompt; source-quality and truncation fixes applied (see Known Issues — fix landed, not yet re-verified live)
- [x] Source citation tracking — `state.sources` persisted to `state.json`, rendered as Sources card in frontend
- [ ] Competitor content analysis
- [ ] Trend detection / topic suggestions
- [ ] Semantic deduplication (vector similarity on past projects)
- [x] Knowledge grounding — authority-labeled context + boilerplate stripping now in place (see Known Issues)

---

## 4. Content Intent Graph
- [x] `ContentIntentGraphService` — builds structured CIG from research: topic, summary, hook, key_points (5-10 with source_url + importance), structure (narrative beats), tone, audience, keywords
- [x] `CIGAgent` — stage between Research and Script; saves to `state.content_intent_graph`
- [x] `ScriptAgent` — consumes CIG key_points + structure instead of raw research prose
- [x] `SEOService` — consumes CIG keywords + audience instead of raw research
- [x] CIG rendered as a dedicated stage panel in `ProjectWorkspacePage` (hook, key points with importance badges, narrative structure, tone, audience, keywords)
- [ ] Cross-format derivation (video → blog, transcript → social posts, newsletter → script)
- [ ] Repurposing engine
- [ ] Content series planning (multi-episode continuity)

---

## 5. Content Formats
- [x] Video (full pipeline — Research → CIG → Script → Scenes → Images → Voice → Subtitles → Video → Thumbnails → SEO → Publish)
- [x] Blog Post — full pipeline: `blog_content` → `blog_seo` (slug, focus keyword, OG tags, schema markup — deterministic, no extra AI call) → `blog_images` (cover image via same SerpAPI/AI fallback chain as video) → `blog_publishing` (WordPress: media upload, tag resolution, post creation). Independent `blog_state.json` per project, review-mode `awaiting_publish` checkpoint mirrors video's.
- [x] Social Media Shorts/Reels — vertical (9:16), centered/bold burned-in captions, YouTube-published with #Shorts tag. Reuses the Video pipeline's own agents (Script/ScenePlanner/Image/Voice/Subtitle/Video/Thumbnail/SEO/Publish) unmodified via a drop-in `SocialTrackState`, forced to duration=30 + aspect_ratio="9:16" + caption_style="centered". Not yet live-tested end-to-end against a real YouTube upload.
- [ ] Newsletter
- [ ] Podcast (audio-only pipeline)
- [ ] Presentation / Slide Deck
- [ ] Infographic
- [ ] Email Campaign
- [ ] Landing Page

---

## 6. Multi-Format Project Architecture
- [x] `FormatTrack` DB model — independent pipeline state per format per project
- [x] `ProjectWorkflow` — shared Research + CIG stage, then fans out to per-format Celery tasks in parallel
- [x] `FormatTrackService` — DB CRUD for tracks (create, update, get_all, mark_completed/failed)
- [x] `POST /projects` accepts `formats: List[str]`
- [x] `GET /projects/:id/tracks` — returns all format tracks
- [x] `GET /projects/:id/tracks/:format/state` — per-track state
- [x] `POST /projects/:id/tracks/:format/continue` — per-track stage continuation
- [x] `POST /projects/:id/tracks/:format/regenerate` — per-track stage regeneration
- [x] `POST /projects/:id/tracks` (add-format) — add new format to existing project (reuses existing research/CIG, skips shared stages). Supports blog, social, and video (video added most recently — freezes topic/language/mode/ai_model/research/CIG from the existing project, only asks for video-specific settings via `/generate/video`). Implemented, fixed two real bugs found during live testing (see Known Issues), **not yet re-tested live since the latest fix** — user plans to retest.
- [ ] Shared-stage regeneration (re-run research/CIG and propagate to all tracks)

---

## 7. Visual and Media Generation
- [x] AI image generation per scene
- [x] SerpAPI real image search as alternative
- [~] Visual style selection — style param passed and used in image prompt; actual image model doesn't guarantee the style. Frontend now has a full style picker (`/generate/video`, 8 styles with preview thumbnails)
- [~] Aspect ratio — frontend `/generate/video` has a working picker (16:9, 9:16, 1:1, 4:5) that saves to `ProjectConfigContext`, but `GenerateProjectPage`'s `createProject` payload does not include it and `CreateProjectRequest` backend schema has no `aspect_ratio` field — the selection is collected but silently dropped before reaching the pipeline
- [x] Voice synthesis (Piper TTS)
- [x] Multiple voice profiles (Male, Female, Narrator, Energetic, Corporate, Funny) — picker + live preview playback built in `/generate/video`; "Custom Voice Clone" shown but disabled ("Future")
- [ ] Multi-language voice synthesis
- [x] Subtitle generation (.srt)
- [x] Subtitle on/off toggle
- [ ] Subtitle burn-in to video
- [~] Thumbnail generation — exists but not generating 3 variants in Review vs 1 in Autopilot consistently
- [x] Video assembly via FFmpeg

---

## 8. Multi-Language and Localization
- [~] Script generation in selected language — language param passed to ScriptAgent and SEOService
- [ ] SEO metadata in matching language (SEOService has the field, not enforced)
- [ ] Subtitles in matching language
- [ ] Auto-localization (derive other languages without full regeneration)
- [ ] Second voiceover track in second language

---

## 9. Brand and Personalization
- [ ] Brand Profile (tone, audience, taboo topics, example content)
- [ ] Brand Profile injected into every agent prompt
- [ ] Audience persona targeting
- [ ] Tone/sentiment consistency checking + auto-regenerate
- [ ] Hook Agent (first 15 seconds optimization)
- [ ] CTA Agent (end-of-video call to action optimization)
- [ ] Content Intelligence Layer (personalizes defaults over time from performance data)
- [ ] Blog-specific settings (Tone, Length, Format/listicle-vs-article, Include images toggle) — proposed in planning, never wired into `BlogCompilerService` or any frontend settings page. Currently blog generation only takes topic/CIG/research/ai_model/language — no user-facing controls beyond that.

---

## 10. Publishing and Platform Integrations
- [x] YouTube publishing (YouTube Data API v3 — upload, thumbnail, title, description, tags, category)
- [x] YouTube OAuth 2.0 connect/disconnect with token refresh
- [x] Republish completed projects without regenerating (`POST /projects/:id/republish` for video, `POST /projects/:id/tracks/:format/republish` for blog)
- [x] Skip publishing option (marks project complete without posting)
- [x] WordPress publishing (blog) — Application Password auth (Settings UI), media upload for featured image, tag name→ID resolution, post creation via REST API. **Not yet tested against a real WordPress site** — built from API docs/patterns only, first live run may surface issues (auth header format, unusual permalink settings, etc.)
- [ ] Instagram publishing (container → publish flow)
- [ ] TikTok publishing
- [ ] Facebook Page publishing
- [ ] LinkedIn publishing
- [ ] Twitter/X publishing
- [ ] Medium publishing (blog) — API deprecated/requires partner approval, deprioritized per earlier decision
- [ ] Mailchimp/ConvertKit publishing (newsletter)
- [ ] Schedule publishing (date/time per platform) — "Schedule" button exists in workspace UI but is disabled/decorative ("coming soon"), no backend
- [ ] Multi-platform simultaneous publish

---

## 11. Performance and Analytics
- [ ] Post-publish metrics retrieval (YouTube API — views, watch time, CTR, likes, comments)
- [ ] Performance dashboard per project/format
- [ ] Closed-loop feedback (underperforming styles flagged, fed into next generation)
- [ ] Content Intelligence Layer conditioned on performance history
- [ ] Cross-project analytics (best topics/styles/formats per user)

---

## 12. Content Calendar and Scheduling
- [ ] Weekly/monthly calendar view
- [ ] Queue projects for scheduled publishing
- [ ] Overdue/upcoming post tracking
- [ ] Cron-safe retry-on-failure for scheduled publishes

---

## 13. Architecture and Engineering
- [x] Celery + Redis task queue (replacing threading) — `config/celery_app.py`, `tasks/pipeline_tasks.py` (`run_project_task`, `run_video_track_task`, `run_blog_track_task`, `regenerate_stage_task`, `regenerate_blog_stage_task`)
- [x] SSE for real-time pipeline status — `GET /projects/:id/events` streams updates; frontend uses `EventSource` via `subscribeToProjectEvents()`
- [x] Per-track SSE — `GET /projects/:id/tracks/:format/events`; frontend uses `subscribeToTrackEvents()`
- [ ] Plugin-style agent registry (new formats via config, not code)
- [ ] Event-driven pipeline (parallel independent stages within a track)
- [ ] Multi-tenancy with per-user resource isolation and queue management
- [ ] Worker pool for concurrent pipeline execution across users
- [ ] AI-generated content watermarking/disclosure metadata

---

## 14. Platform and User Management
- [x] JWT-based authentication with bcrypt password hashing
- [x] Per-user data isolation across projects and assets
- [x] Multi-user support with separate project libraries
- [x] MySQL database (users, projects, platform_connections, format_tracks tables)
- [~] Settings page — connected platforms (YouTube connect/disconnect works; WordPress connect/disconnect works via Application Password — Site URL/Username/App Password form with live test-on-connect); Brand Profile, default preferences not started
- [ ] Team/collaboration (share, comment, approve/reject)
- [ ] Public preset/template marketplace
- [ ] Role-based access (creator, reviewer, admin)

---

## 15. Frontend Pages and Routes
- [x] Landing Page (`/`) — hero video, scroll sections, feature cards
- [x] Login Page (`/login`) — JWT auth, two-panel layout with hero video
- [x] Signup Page (`/signup`)
- [x] Dashboard (`/dashboard`) — hero, quick start cards, recent projects
- [x] Projects Library (`/projects`) — search, filter, project cards with thumbnails
- [x] Generate Page (`/generate`) — multi-format picker, shared settings, format checkboxes, live preview card. State lifted into `ProjectConfigContext` (shared across `/generate` and `/generate/video` so settings survive navigating back and forth)
- [x] Generate → Video Settings (`/generate/video`) — dedicated format-settings page: script mode (auto/custom), duration slider, image source (AI/real), visual style picker (8 styles with preview thumbnails), voice picker with live preview playback (`/voice/preview/:voice`), subtitles toggle, aspect ratio picker, live mock preview panel
- [~] Generate → Blog Settings — no dedicated page; "Configure" button intentionally not shown for Blog since `BlogCompilerService.build()` has no tone/length/format/image params to configure yet (see section 5 gap below) — avoids a dead link to a non-existent `/generate/blog` route
- [x] Project Workspace (`/projects/:id/workspace`) — multi-track sidebar, live per-stage detail (video + blog + social stage lists), Moment 1/2/3 states, publish panel (YouTube + WordPress), correctly unblocks paused review-mode pipelines via `continueProject`/`continueTrack`, Regenerate-stage button wired up (shows error + lets user retry a `stage_failed` track in place)
- [x] Project Details (`/projects/:id`) — white theme, format output viewer (video player / blog article with cover image, tags, SEO panel), merged real publish-data across tracks, re-publish (video + blog), download all, blog Copy Markdown / Download HTML / Copy URL
- [x] Settings Page (`/settings`) — YouTube OAuth connect/disconnect, WordPress Application Password connect/disconnect

---

## 16. Developer and Academic Features
- [ ] Structured audit trail (full metadata per agent call — prompt, model, latency, raw output, fallback triggered)
- [ ] Explainability layer (show model/prompt/sources used per stage in UI)
- [ ] Content authenticity metadata embedded in generated media
- [ ] Full REST API documentation for third-party integration

---

## Phase Progress

| Phase | What | Status |
|-------|------|--------|
| 1 | Orchestration hardening (`_run_stage`, `last_error`, `load_as_state`) | ✅ Complete |
| 2 | Celery + Redis + SSE | ✅ Complete |
| 3 | RAG (web retrieval + citations) | ✅ Complete (accuracy fix landed, not yet live-verified — see Known Issues) |
| 4 | Content Intent Graph + Blog compiler + Multi-format architecture | ✅ Complete |
| 5 | Remaining formats (Social, Newsletter, Podcast, Presentation) + multi-language | ✅ Social done; Newsletter/Podcast/Presentation + multi-language not started |
| 6 | Brand Profile, persona targeting, remaining publishers (Instagram, LinkedIn, etc.) | ⬜ Not started |
| 7 | Analytics, feedback loop, content calendar | ⬜ Not started |
| 8 | Settings polish, audit/explainability, REST API docs, academic writeup | ⬜ Not started |

---

## Known Issues

### RAG fact-check failure (Phase 3 — fixed, not yet live-verified)
Live test on "Cockroach Janatha Party" produced a script claiming "launched in 2023" — factually wrong (founded May 2026). Two compounding problems:
1. Wrong source picked — SerpAPI returned an unofficial fan/commentary site instead of the real official site
2. `_DOC_MAX_CHARS = 2000` truncation cut the actual founding date out of the scraped text before the LLM saw it, causing confabulation

**Fix applied:**
- (a) `web_search_service.py` scores/sorts results by domain trust (wikipedia.org, .gov, .edu, major news > commentary/fan/forum sites, which are filtered out entirely)
- (b) `rag_service.py` — removed the `_DOC_MAX_CHARS = 2000` truncation (full scraped text now flows through, capped only by the scraper's own 6000-char limit); added `_strip_boilerplate()` to drop sub-4-word noise lines instead of cutting by raw character count
- (c) Each source's authority label (`HIGH`/`MEDIUM`/`LOW AUTHORITY`) is now stamped into the context block the LLM sees, with an explicit "prefer high authority, say you don't know rather than guess" instruction

**Not yet done:** no live re-run against real `SERPAPI_RAG_KEY` to confirm the "Cockroach Janatha Party" case (or similar) now resolves correctly — code-level fix only, unverified against a live API call.

### `sources` field persistence (Phase 3 — fixed)
`sources` was not being saved to `state.json` due to missing field in `ProjectFullStateService.save()` whitelist. Fixed. Sources card in frontend not yet re-verified with a fresh test run.

### Autopilot publish behaviour (open decision)
Current: Autopilot publishes immediately after pipeline completes (Option A — true autopilot).
Alternative: Autopilot generates fully automatically but always requires a manual publish step (Option B).
No decision made — current implementation is Option A.

### Moment-3 "Published" status (fixed, one open nuance)
Previously nothing ever set a project/track's status to literally `"published"` (only `"completed"`), so the workspace's Moment-3 "Published successfully" screen could never trigger even after a real publish succeeded. **Fixed** — `ProjectStatusService.mark_published()` / `FormatTrackService.mark_published()` now fire when `publish_data.platforms` is non-empty after the publish stage; falls back to `mark_completed` if publishing was skipped (no platform connected).

**Open nuance:** Moment 3 requires *every* track on the project to be `"published"`. On a video+blog project where only YouTube is connected (no WordPress), video reaches `"published"` but blog gracefully skips and stays `"completed"` — so the project shows Moment 2 ("ready to publish") indefinitely instead of ever reaching Moment 3, even though nothing is actually pending. Not a crash, just a UX rough edge — worth deciding whether "completed via graceful skip" should count as good-enough for Moment 3 display purposes.

### WordPress publishing — untested live
Built entirely from reading WordPress REST API documentation/patterns (Application Passwords auth, `/wp-json/wp/v2/posts`, `/media`, `/tags`) — no live site has confirmed it end-to-end yet. First real test may surface issues with auth header encoding, non-default permalink structures, or plugin conflicts.

### Blog Markdown→HTML conversion is simplified
The "Download HTML" action on Page 2 and the WordPress publish step (`markdown` PyPI package server-side) both convert `blog_content.body` from Markdown. The frontend's `simpleMarkdownToHtml()` (Page 2 download button) is a lightweight hand-rolled converter — headers, bold, italic, paragraphs only, not a full CommonMark implementation. Good enough for `BlogAgent`'s actual output shape, but won't handle nested lists, tables, or code blocks if the AI ever produces them.

### Aspect ratio selected but not sent to backend (audited, found already fixed)
Re-checked while building the Social format: `CreateProjectRequest` already has `aspect_ratio: str = "16:9"`, `create_project()` already passes it into `ProjectState`, and `GenerateProjectPage.handleGenerate()`'s payload already includes `aspect_ratio: vs.aspectRatio`. This item as originally written is stale — the wiring described as missing is actually present. Leaving this note rather than deleting it so nobody re-"fixes" it blind; if a vertical video still comes out 16:9, the bug is elsewhere (worth re-verifying live, since this was corrected by inspection, not by a live test run).

### Subtitle burn-in to video (checklist said not started — also found already done)
Section 7 above still says "[ ] Subtitle burn-in to video", but `FFmpegService.burn_subtitles()` exists and `VideoAgent` already calls it whenever `state.subtitles` is set. What was actually missing (and has now been added for the Social format) was *styled* centered/bold captions — the existing burn-in only ever produced small default-style captions at the bottom of frame via plain `.srt`. `SubtitleService.build_ass_content()` + `SubtitleAgent`'s `caption_style == "centered"` branch now produce a bold, centered `.ass` alternative; `VideoAgent` was changed to burn whichever file `state.subtitle_path` actually points to instead of a hardcoded `subtitles.srt` path, so this works for both the plain Video track (unaffected, still `.srt`) and the new Social track (`.ass`).

---

## Next Up — Immediate

Two things are implemented but genuinely untested live, both by user's own choice to test later rather than right now:
1. **Add-format for video** — `POST /projects/:id/tracks` now supports adding video to an existing blog/social project. Two real bugs were found and fixed while building this (see Known Issues: "Add-format (video) — two bugs found live, fixed"), but the flow hasn't been successfully re-tested end-to-end since the second fix landed.
2. **WordPress live connection** — Settings → connect → generate a blog project → confirm it lands as a real post. Nothing about the blog publishing path has been run against a real server yet.

## Backlog — Not Yet Started

Surfaced while building out the Blog format; parking here rather than building speculatively.

- **Blog inline images** — plan called for 1-2 inline images for major sections beyond the cover image; not built, `BlogImagesService` only generates the cover.
- **Scheduled publishing** — "Schedule" button is present but disabled with a "coming soon" label; no backend, no date/time picker.
- **WordPress friction vs. YouTube** — flagged in conversation: unlike YouTube's OAuth (any user just clicks "Allow"), WordPress requires the user to already run their own self-hosted WordPress site and manually generate an Application Password. This is inherent to WordPress's decentralized architecture, not fixable in code. Open product question: keep WordPress as the default/required blog destination, or make it an optional power-user connection with a lower-friction default (e.g. "Download as Markdown/HTML")?

---

## Next Up — Phase 5 Plan

**Goal:** Add Social Posts format + fix RAG accuracy + wire multi-language properly.

**Order:**
1. Live-verify the RAG fix (re-run the "Cockroach Janatha Party" case or similar against the real SerpAPI key, confirm authority sorting + boilerplate stripping actually fixes the fact-check failure)
2. Social Posts format (`SocialCompilerService`, `SocialAgent`, `social_workflow.py`, track endpoints)
3. Language enforcement — SEO in correct language, subtitle language param passed to Piper
4. Newsletter format (shares most code with Blog)
5. Podcast format (reuses voice pipeline, skips image/video stages)
