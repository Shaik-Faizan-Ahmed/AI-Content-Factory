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
- [~] **Schema-constrained structured output** — Ollama/Gemini schema-generation plumbing is implemented, and PodcastScriptService uses it. Other structured call sites (CIG, blog, SEO, scene planning) still rely on plain-text generation and parsing; migrate them individually.

### Why: plain-text generation + parsing is fundamentally unreliable for structured output

Surfaced while debugging the Podcast "0 turns parsed" bug (see Known Issues). Podcast script generation now requests schema-constrained output, but the same reliability risk remains at other structured call sites (CIG, blog content, scene planning, SEO) that still ask for JSON in a prompt and parse a plain-text response afterward. When those models do not follow the requested shape, lenient parsing can help but cannot guarantee valid structure.

**Why a stronger prompt instruction doesn't fully fix it:** an LLM predicts likely next tokens; a formatting instruction nudges those probabilities but does not enforce a schema. The podcast prompt that failed already demanded a JSON array and included an example, yet the model returned narrative prose for a horror-story topic. Schema-constrained decoding addresses that failure mode at generation time.

**The actual fix — schema-constrained decoding:** both engines already support a mechanism that works at the generation level, not the prompt level:
- **Ollama** (`/api/generate`'s `"format"` field) accepts a full JSON Schema, which triggers grammar-constrained decoding — at every token, the decoder excludes any token that would violate the schema, so the model is *structurally incapable* of emitting a shape other than what's required. It remains fully free to be as creative as it wants *inside* a string field's content; it just cannot escape the required object/array structure around that content.
- **Gemini** (`generate_content`'s `response_mime_type="application/json"` + `response_schema=...`) provides the same guarantee on the cloud side.

This is a difference in kind, not degree, from better prompting: prompting makes compliance *more likely*; schema-constrained decoding makes non-compliance *impossible* at the token level.

**Remaining work beyond podcast:** `AIService.generate_structured()` and the native Ollama/Gemini implementations are in place. Podcast is the only call site currently using them. Migrate CIG, blog content, SEO, scene planning, and other structured calls with format-specific schemas.

**What stays, as a safety net rather than the primary defense:** the three-tier parsing fallback already built for podcast (`JsonService`-based lenient JSON → JSONL → plain-text dialogue) stays in place, for cases where schema-constrained mode isn't available — an older Ollama version that predates schema support in `"format"`, for instance. Belt and suspenders, not a replacement.

**Podcast host flexibility is implemented:** `PodcastTrackState.host_voices` supports 1–3 hosts, and the podcast schema constrains each turn's host number to the configured host count.

---

## 3. RAG and Research Intelligence
- [x] Hybrid retrieval pipeline — SerpAPI search → page extraction/snippet fallback → overlapping passages → BM25 + local sentence-transformer semantic ranking with reciprocal-rank fusion → selected evidence passages in generation prompts. Evidence/source IDs and explicit fallback warnings are persisted. The embedding model runs locally; web search still requires SerpAPI and internet access.
- [x] Source citation tracking — `state.sources` persisted to `state.json`, rendered as Sources card in frontend
- [ ] Competitor content analysis
- [ ] Trend detection / topic suggestions
- [ ] Semantic deduplication (vector similarity on past projects)
- [~] Evidence-aware generation — CIG key points, including those labeled as interpretation, link to source/passage IDs and include a quote-presence check; warnings are shown when evidence is missing, snippet-only, or unverified. Quote matching does not establish semantic entailment, and the generated research summary/hook do not yet have an automated claim-level verifier.

---

## 4. Content Intent Graph
- [x] `ContentIntentGraphService` — builds a schema-constrained, versioned CIG with topic, summary, hook, key_points, ordered narrative sections, tone, audience, keywords, source snapshot, evidence passages, and grounding warnings; applies one bounded corrective retry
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
- [~] Social Posts — separate track from Shorts/Reels; reuses shared research and CIG, supports platform selection, single posts/captions/carousel copy/threads, configurable approach/length/CTA/hashtags, generated or designed image cards for carousels and single posts, editable saved drafts, copy, Markdown export, and ZIP asset download. Direct platform publishing is not implemented yet.
- [ ] Newsletter
- [x] Podcast (audio-only, configurable solo/duo/panel dialogue) — `/generate/podcast` settings page supports host count, per-host voice selection/preview, duration, conversation style, and auto/custom script. `PodcastScriptService` uses schema-constrained generation with parser fallbacks; per-host Piper synthesis and FFmpeg stitching produce the MP3. Podcast SEO/thumbnail stages track status independently from the parent project. Spotify publishing remains scaffolded, not active. Live podcast generation and FFmpeg stitching have succeeded; see Known Issues for the fixes and remaining download verification.
  - **Still parked:** show name/episode numbering, intro/outro styles, and background music bed (requires additional FFmpeg audio mixing in `PodcastAudioService`).
- [x] Presentation / Slide Deck — removed from the active format picker; not part of the current product scope.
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
- [x] `POST /projects/:id/tracks` (add-format) — add new format to existing project (reuses existing research/CIG, skips shared stages). Supports blog, social, and video (video added most recently — freezes topic/language/mode/ai_model/research/CIG, only asks for video-specific settings via `/generate/video`). The user confirmed the flow works end to end.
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
- [x] Optional Brand Profile page and saved profile — common brand identity plus format-specific guidance; fields can be left empty
- [x] Applicable Brand Profile guidance injected into Video, Blog, Podcast, and Social generation prompts; instructions guide the output naturally rather than being repeated verbatim
- [x] Brand-profile opening/closing directions supported for Video and Podcast, with project-level controls to include or omit them
- [x] Audience targeting — the profile's usual audience and expertise guidance can shape generated content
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
- [x] WordPress publishing (blog) — Application Password auth (Settings UI), media upload for featured image, tag name→ID resolution, post creation via REST API. User confirmed live publishing works.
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
- [x] Built-in Nova calendar page with week/month/day views, mini calendar, and format/platform/status filters
- [x] Schedule completed Video, Shorts, and Blog outputs from the calendar; uploads go to YouTube with a publish time, while WordPress receives a future post
- [x] Track scheduled, published, failed, and cancelled entries; refresh overdue status from YouTube/WordPress when Calendar is open
- [x] Reschedule or cancel pending platform schedules
- [x] Defer publishing on initial generation so completed content can be scheduled later
- [x] Project-level Re-publish now offers an immediate publish or a shortcut to schedule that project's ready output in Calendar
- [ ] Live-test actual scheduled YouTube and WordPress publishing with connected accounts; confirm post-publication status refresh
- [ ] Add automatic background status refresh independent of the Calendar page, plus retry handling for transient scheduling failures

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
- [x] MySQL database (users, projects, platform_connections, format_tracks, and publication_records tables)
- [x] Settings and Brand Profile pages — YouTube and WordPress connections plus optional saved brand defaults; profile generation effects confirmed by the user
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
- [x] Brand Profile (`/brand-profile`) — optional common and format-specific identity, audience, voice, and content guidance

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
| 5 | Remaining formats (Social Posts, Newsletter) + multi-language | ✅ Social Posts + Podcast done; Newsletter + multi-language not started. Direct Social Posts publishing is still future work. |
| 6 | Brand Profile, persona targeting, remaining publishers (Instagram, LinkedIn, etc.) | 🟡 Brand Profile and audience guidance implemented; additional publishers remain |
| 7 | Analytics, feedback loop, content calendar | ⬜ Not started |
| 8 | Settings polish, audit/explainability, REST API docs, academic writeup | ⬜ Not started |

---

## Known Issues

### Podcast script parsing — 0 turns on a horror topic (fix live-tested on a different topic)
First live Podcast test ("a horror story about a man lost in the woods", local Ollama) produced `Parsed 0 turns (target 24)`, which cascaded two stages downstream into `[PodcastWorkflow] Stage 'podcast_voice_generation' failed: No audio segments to stitch` — a confusing error that gave no hint the real problem was script parsing, not audio synthesis.

**Two compounding problems:**
1. `podcast_script_service.py`'s `_parse()` reimplemented its own strict `json.loads` + single regex fallback instead of reusing the shared `JsonService.parse_json` (which the rest of the codebase — CIG, blog — already relies on for `json_repair`-based leniency with local-model JSON quirks). No fallback existed at all for a model abandoning JSON entirely, which is exactly what's suspected to have happened here: a local model asked for strict JSON drifting into plain "Host A: ... / Host B: ..." prose when given an atmospheric/creative (horror) topic instead of a neutral one.
2. `PodcastScriptAgent.run()` never checked whether the parsed script came back empty — it set `state.script = []` and returned successfully, so the script stage reported success and the pipeline moved on, only to fail confusingly two stages later in voice synthesis.

**Fix applied:**
- (a) `_parse()` rewritten as three staged fallback strategies, each tried only if the previous yields zero turns: lenient JSON via `JsonService` (handles fences, single quotes, trailing commas), JSONL-style (one `{...}` object per line, no wrapping array), then plain-text "Host A:/B:" line parsing as a last resort
- (b) if all three strategies still yield 0 turns, the raw LLM output (first 500 chars) is now logged, so a repeat failure is diagnosable from the Celery log instead of requiring a guess (as this one did — the exact raw output that caused the 0-turn parse was never captured, since there was nothing to retroactively read it from)
- (c) `PodcastScriptAgent.run()` now raises immediately if `state.script` is empty after the service call, so `_run_stage`'s existing try/except catches it right at the script stage (clear, correctly-attributed failure, standard continue/regenerate recovery) instead of silently succeeding and surfacing a confusing unrelated error two stages later

**Verification:** a later local-Ollama podcast run successfully parsed 10 turns and completed voice synthesis. The original horror-topic case has not been rerun specifically.

### Podcast audio, download, and project-page issues
- **FFmpeg stitch path failure — fixed and confirmed live:** concat-list entries were relative, so FFmpeg resolved them against the list file's directory and duplicated the storage path. The service now writes absolute, forward-slash paths; the user confirmed podcast generation worked afterward.
- **MP3 download returning an `.htm` file — fixed and confirmed live:** podcast download buttons now fetch an authenticated backend endpoint that responds with `audio/mpeg` and an attachment filename instead of relying on the static asset link. The user confirmed the downloaded MP3 works.
- **Podcast details page render failure — fixed:** the download callback is passed into `FormatOutput` as a prop instead of being referenced outside its component scope. The user later confirmed the project-access issue was fixed.
- **Parent project stuck at "generating SEO" — fixed for new runs:** reused thumbnail/SEO agents now avoid updating the parent Project row when processing a podcast; the podcast `FormatTrack` remains the source of its stage status.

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

### Blog article structure and rendering (implemented; awaiting multi-type generation test)
New blog content uses a flexible structured envelope: article type is user-selected or inferred; sections contain ordered content blocks; takeaways, conclusion, FAQs, CTA, and closing question are optional. The app assembles Markdown instead of asking the model to produce a long Markdown string inside JSON. Supplied source URLs are allowlisted, cited by ID, and rendered as links; the frontend supports the app's generated paragraphs, headings, lists, quotes, and links. Type-aware instructions cover news, explainers, how-to, opinion, listicles, reviews/comparisons, profiles, case studies, interviews, announcements, and evergreen guides. The canonical format is documented in `docs/blog-post-template.md`. Needs generation checks across several article types with the configured AI model.

### Blog Configure settings (implemented and live-checked)
Blog now has a dedicated Configure page parallel to Video. It collects article type, suggested headline, audience, tone, type-aware length, free-text instructions, layout modules (TOC, takeaways, FAQs, applicable pros/cons, callouts), and cover-image mode (AI, upload, online search, skip). Settings flow through the generation request into `BlogTrackState`; enabled modules are returned as structured fields and rendered in app preview, HTML download, and WordPress output. Topic and shared language/AI/mode settings are not duplicated. Online image search applies a reuse-rights filter, preserves source/license notes, and validates the selected result again before download. The uploaded-cover fallthrough bug is fixed; this fix still needs a fresh live generation check.

### Long-form blog depth and publishing gate (implementation updated; needs live verification)
Earlier Mughal and Apollo test projects remained far below their requested word ranges after a single whole-article retry, and the short drafts could still publish. The compiler now sets article-type-aware section minimums, gives section-level depth guidance, retries short drafts up to twice, counts the article prose without source-list inflation, and marks any unresolved shortfall as not publishable. The WordPress publisher now blocks a below-target post with a clear error. Existing drafts are unchanged.

- [~] Verify the new section targets and bounded expansion against in-depth explainer, in-depth news, and standard posts using both local and cloud models.
- [x] Make shortfall handling explicit: show the requested range and actual count; after bounded retries, prevent an under-target draft from being published.
- [x] Remove source links from between paragraphs and render cited sources together at the end of the post.
- [x] Keep internal CIG intent cues such as “inform” out of visible section headings, with prompt guidance and heading cleanup.
- [ ] Surface research availability and source coverage. When retrieval returns no sources, make the fallback to model knowledge clear and avoid presenting unverified references as retrieved sources.
- [ ] Record the actual provider used for each generation (Ollama or Gemini), including fallback events, so quality issues can be diagnosed against the model that produced the draft.
- [ ] Verify the improvement with in-depth posts across local and cloud model paths, including a broad historical topic and a short news item to ensure type-appropriate length remains intact.

### Aspect ratio selected but not sent to backend (audited, found already fixed)
Re-checked while building the Social format: `CreateProjectRequest` already has `aspect_ratio: str = "16:9"`, `create_project()` already passes it into `ProjectState`, and `GenerateProjectPage.handleGenerate()`'s payload already includes `aspect_ratio: vs.aspectRatio`. This item as originally written is stale — the wiring described as missing is actually present. Leaving this note rather than deleting it so nobody re-"fixes" it blind; if a vertical video still comes out 16:9, the bug is elsewhere (worth re-verifying live, since this was corrected by inspection, not by a live test run).

### Subtitle burn-in to video (checklist said not started — also found already done)
Section 7 above still says "[ ] Subtitle burn-in to video", but `FFmpegService.burn_subtitles()` exists and `VideoAgent` already calls it whenever `state.subtitles` is set. What was actually missing (and has now been added for the Social format) was *styled* centered/bold captions — the existing burn-in only ever produced small default-style captions at the bottom of frame via plain `.srt`. `SubtitleService.build_ass_content()` + `SubtitleAgent`'s `caption_style == "centered"` branch now produce a bold, centered `.ass` alternative; `VideoAgent` was changed to burn whichever file `state.subtitle_path` actually points to instead of a hardcoded `subtitles.srt` path, so this works for both the plain Video track (unaffected, still `.srt`) and the new Social track (`.ass`).

---

## Next Major Feature — Cross-format repurposing

Let users start from an existing project and adapt its research and content into another format, such as a video into a blog post, podcast, or Shorts. Reuse the project's grounded research and key points while adapting the structure, pacing, and wording to the target format. Keep the result as a new format track with its own review and publishing flow.

- [ ] Choose an existing project and select a target format to create.
- [ ] Carry over source research, citations, and key points, while allowing users to edit the angle or add instructions.
- [ ] Generate target-format content using that format's current settings and Brand Profile defaults.
- [ ] Preserve source-project linkage and show which project the new track was adapted from.
- [ ] Validate end to end for Video → Blog, Video → Podcast, and Video → Social.

## Backlog — Not Yet Started

Surfaced while building out the Blog format; parking here rather than building speculatively.

- **Blog inline images** — plan called for 1-2 inline images for major sections beyond the cover image; not built, `BlogImagesService` only generates the cover.
- **Scheduled publishing — implemented; live platform verification still needed.** Nova now has its own Calendar page, a navbar link, week/month/day views and filters, separate schedule/history records, and scheduling for YouTube Video, YouTube Shorts, and WordPress Blog. Users can defer publishing on generation, then schedule a completed output; the scheduler uploads/sends it to the platform with its future publish time, supports rescheduling/cancellation, and refreshes scheduled-vs-published status while Calendar is open. Needs a real YouTube and WordPress connection test before calling the full external publishing flow live-verified.
- **WordPress friction vs. YouTube** — flagged in conversation: unlike YouTube's OAuth (any user just clicks "Allow"), WordPress requires the user to already run their own self-hosted WordPress site and manually generate an Application Password. This is inherent to WordPress's decentralized architecture, not fixable in code. Open product question: keep WordPress as the default/required blog destination, or make it an optional power-user connection with a lower-friction default (e.g. "Download as Markdown/HTML")?

---

## Next Up — Phase 5 Remaining Work

**Goal:** Live-check the new local hybrid retrieval and evidence-aware CIG with real search results, then finish the remaining format and localization work.

**Order:**
1. Live-verify retrieval quality against the original "Cockroach Janatha Party" case or a similar topic using the configured SerpAPI key; inspect selected passages, CIG evidence links, and warnings.
2. Enforce the selected language in SEO metadata and subtitle/voice generation.
3. Build Newsletter format, reusing the Blog pipeline where appropriate.
4. Presentation/slide deck format.

### Shared content settings (product direction; not implemented)
The following controls should be available as common content settings, reusable across formats wherever relevant, rather than duplicated in a blog-only settings page: key points to include; research/source preference (user-provided sources, requested research, or user notes); optional SEO target and related keywords; and an optional call to action. They remain optional, and each format should ignore settings that do not apply. Keep these shared inputs distinct from format-specific article structure. Product direction is recorded in `docs/blog-post-template.md`; frontend/backend implementation is future work.

### Future engineering hardening — RAG, CIG, and storage

These are improvements for a later reliability/security pass; they are not blockers for the current local academic project.

- [x] **RAG evidence traceability (initial implementation):** sources have stable IDs, retrieved passages are persisted with the project, and factual CIG points carry source/passage references plus quote-presence results. Missing evidence is visibly warned about and generation continues as requested.
- [x] **Formal, versioned CIG contract (initial implementation):** a Pydantic schema validates CIG output before format generation; the service makes one corrective retry and gives a clear error if validation still fails. Legacy key-point and narrative fields are adapted when consumed. Full migration of old project snapshots remains a separate compatibility check.
- [~] **Claim-support checks:** every CIG key point, including one labeled as interpretation, requests evidence IDs and quotes, then validates that the quote occurs in the referenced passage. This is a traceability check only, not semantic entailment; a local claim-support verifier and measured evaluation remain future work. Interpretation is distinguished from factual claims but does not bypass evidence checks.
- [~] **CIG quality gate:** schema-invalid output stops the shared stage; missing or weak evidence is surfaced as a warning and generation continues. A configurable policy for blocking publication on unsupported claims remains future work.
- [ ] **Brand precedence and format adapters:** document and enforce the precedence `explicit project settings > Brand Profile > CIG-derived style suggestions > format defaults`. Give each format a typed/adapted view of the shared CIG so agents consume only the fields they need.
- [~] **CIG provenance and history:** the canonical CIG, schema version, source snapshot, and evidence passages are persisted with project `state.json`. Generation timestamps and revision/history tracking remain future work; keep one writable copy.
- [ ] **Storage operations:** back up MySQL and `backend/storage/projects/` together; remove per-project files when a project is deleted; define retention/cleanup for large generated media; and verify restore from backup.
- [ ] **Credential protection:** move database connection configuration out of source code and encrypt YouTube/WordPress credentials at rest before deploying for real multi-user use. Review access controls for generated files served by the API.
- [ ] **Scale-out path:** if the app is deployed with multiple workers or machines, move generated media from local disk to managed object storage and make project-state writes safe for concurrent access.
