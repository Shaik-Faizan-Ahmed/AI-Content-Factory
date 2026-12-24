# AI Content Factory ("Nova") — Project Overview

*This document is meant to bring a new teammate from zero to "I understand what this project is and where it stands" in one read. It reflects the actual state of the codebase as of the last checklist update, not the original pitch — some things planned early on were cut, changed, or reordered.*

---

## 1. What is this project?

**AI Content Factory** (internal codename **Nova**) is a platform that turns a single topic into finished, ready-to-publish content — automatically, using a pipeline of specialized AI agents instead of one AI model trying to do everything.

Give it a topic like *"Why coffee makes you alert"* and it can independently:
- Research the topic (with real web sources, not just the model's memory)
- Turn that research into a script
- Plan out scenes and generate images for each one
- Generate a voiceover, add subtitles, and assemble a finished video
- Generate SEO metadata and a thumbnail
- Publish the result straight to YouTube

It can also create a **blog post**, a **podcast**, YouTube Shorts/Reels, and platform-adapted **social posts** from that same project research. Social drafts can include designed image cards for single posts and carousels, and can be edited, copied, or exported for manual publication. Direct platform publishing for those posts is not connected yet. Newsletter support remains on the roadmap; presentations are outside the current product scope.

---

## 2. The core idea, in one flow

```
Topic
  │
  ▼
Shared Research + Content Intent Graph (once, per project)
  │
  ├──► Video track  (Script → Scenes → Images → Voice → Subtitles → Assembly → Thumbnail → SEO → Publish)
  │
  └──► Blog track    (Outline → Draft → SEO metadata → Publish)
        ├──► Podcast track (dialogue → voice synthesis → MP3)
        └──► Social Posts track (platform-specific post, carousel, or thread drafts)
```

A **project** is a container for one topic. Inside it, each **format** (video, blog, etc.) runs as its own independent pipeline — its own progress, its own status, its own publish step — but they all share the same research so you're not re-researching the same topic twice.

---

## 3. How a project actually gets made (the pipeline)

Every generation runs through a chain of specialized agents, each responsible for one job, each saving its output before handing off to the next:

1. **Research** — searches the web (via SerpAPI), scrapes real pages, and grounds everything downstream in actual sourced facts instead of the model just guessing.
2. **Content Intent Graph (CIG)** — takes the raw research and distills it into a structured plan: topic, summary, hook, key points (each with a source and an importance score), narrative structure, tone, audience, and keywords. Every later stage reads from this instead of re-reading raw research text.
3. **Script** — writes the video script from the CIG.
4. **Scene Planning** — breaks the script into individual visual scenes.
5. **Image Generation** — generates (or sources) an image per scene.
6. **Voice Synthesis** — generates the voiceover audio (via Piper TTS).
7. **Subtitle Generation** — generates a `.srt` subtitle file (with an on/off toggle).
8. **Video Assembly** — stitches everything together into a final video (via FFmpeg).
9. **Thumbnail Generation** — generates a thumbnail.
10. **SEO** — generates title/description/tags/keywords for the platform.
11. **Publishing** — pushes the finished result live (currently: YouTube).

The **Blog** track runs a shorter, parallel chain: Research/CIG (shared) → Outline → Draft → SEO metadata → Publish.

**Two modes of running this:**
- **Autopilot** — runs start to finish with no stops.
- **Human-in-the-Loop (Review) mode** — pauses after each stage so a person can approve, edit, or regenerate before continuing.

If any single stage fails, the pipeline doesn't crash the whole run — it isolates the failure, records what went wrong, and lets you retry or regenerate just that one stage without starting over.

---

## 4. Multi-format architecture — the big architectural decision

Early on, the project was one-pipeline-per-project (one project = one video, full stop). That was rebuilt around a different idea:

> **A project is a multi-format container, not a single pipeline run.**

Concretely, this means:
- A `FormatTrack` exists per format per project — each with its own stage list, its own status, its own state file.
- One project's shared Research + Content Intent Graph stage runs once, then **fans out** into parallel per-format pipelines (currently Celery tasks running Video and Blog independently).
- A project can be "video published, blog still generating" at the same time — that's a normal, expected state, not an edge case.
- The research pool is designed to be **extendable**: a format can add its own research (e.g. blog adding SEO keyword research) and it becomes visible to every other track in the project too, not just the one that added it.

This is the foundation that makes future features like a repurposing engine ("turn this video into a blog post") and cross-format content series make sense — under the old one-project-per-format model there was no real link between a video and its blog version.

---

## 5. The AI model layer

Nova doesn't hard-wire itself to one AI provider. A shared `AIService` routes every generation call to a model based on a per-project setting:

- **Cloud AI** — Google Gemini 2.0 Flash
- **Local AI** — Ollama running Llama 3.2 (runs on your own machine/server, no API cost, no internet dependency)
- **Automatic fallback** — if Gemini fails (rate limit, outage, etc.), it automatically falls back to Ollama rather than just erroring out.

Not yet built: choosing a different model *per pipeline stage* (it's currently one global choice for the whole project), prompt versioning/A/B testing, and automatic quality scoring of outputs before showing them to the user.

---

## 6. Research & fact-grounding (RAG)

Instead of letting the model hallucinate facts, Nova does real **Retrieval-Augmented Generation**:
1. Searches the web for the topic (SerpAPI)
2. Scrapes the actual pages
3. Scores and sorts sources by trust (Wikipedia, .gov, .edu, major news outlets are preferred; fan sites/forums/commentary sites are filtered out entirely)
4. Stamps each source with an authority label (HIGH / MEDIUM / LOW) directly into what the model sees, with explicit instructions to prefer high-authority sources and say "I don't know" rather than guess
5. Tracks every source used per project so it can be shown as a citation card in the UI

**Heads up — known issue in progress:** a real test run produced a factually wrong claim about a founding date, traced back to (a) a low-authority source being picked and (b) research text being truncated before the LLM ever saw the correct fact. A fix has been written (removed the truncation, added domain-trust sorting, added authority labels) but **has not yet been re-verified against a live run** — treat RAG accuracy as "fix applied, not yet confirmed" for now.

---

## 7. Tech stack

**Backend**
- FastAPI (Python) — REST API
- MySQL + SQLAlchemy — database
- Celery + Redis — background task queue (pipelines run as async tasks, not blocking requests)
- Server-Sent Events (SSE) — streams live pipeline progress to the frontend as it happens
- Piper TTS — voice synthesis
- FFmpeg — video assembly
- JWT + bcrypt — authentication

**Frontend**
- React (Vite)
- React Router
- Tailwind CSS

**AI**
- Google Gemini 2.0 Flash (cloud)
- Ollama / Llama 3.2 (local)
- SerpAPI (web research + image search)

---

## 8. What the app looks like today (frontend pages)

| Page | Route | What it does |
|---|---|---|
| Landing | `/` | Marketing/pitch page |
| Login / Signup | `/login`, `/signup` | JWT-based auth |
| Dashboard | `/dashboard` | Quick-start + recent projects |
| Projects Library | `/projects` | Search/filter all your projects |
| Generate | `/generate` | Multi-format picker — pick a topic, pick formats (Video/Blog now, more "Soon"), configure shared settings, generate |
| Project Workspace ("Page 1") | `/projects/:id/workspace` | Temporary working surface — live pipeline progress per format track, review/publish controls. Disappears in relevance once published; Project Details takes over |
| Project Details ("Page 2") | `/projects/:id` | Permanent, read-only project record — view each format's output, publish status per platform, re-publish, download all |
| Settings | `/settings` | Connect/disconnect YouTube |

---

## 9. Feature status — what's actually done

A plain-language summary of where each part of the system stands.

**Solidly built and working:**
- Full video pipeline, start to finish (research through publish)
- Full blog pipeline (research through publish)
- Multi-format project architecture (parallel format tracks under one project)
- Cloud/local AI routing with automatic fallback
- RAG-grounded research with source citation tracking
- Content Intent Graph as the shared "brain" between research and every format
- Autopilot and Human-in-the-Loop modes, with per-stage retry/regeneration
- Celery + Redis async task queue, with real-time progress via SSE
- YouTube publishing (OAuth connect/disconnect, upload, thumbnail, metadata, republish, skip-publish)
- JWT auth, multi-user support, per-user data isolation

**Partially built / needs work:**
- Image style selection (the setting exists and is passed to the model, but the model doesn't reliably honor it)
- Thumbnail generation (inconsistent — should generate 3 variants in Review mode, currently doesn't always)
- Multi-language script generation (the setting exists, but isn't consistently enforced in SEO/subtitles yet)
- Settings page (YouTube connection works; Brand Profile and default preferences aren't built yet)
- WordPress connection (OAuth-style connect/disconnect exists) — but actually *publishing* blog content through it isn't wired up yet

**Not started yet:** see Section 10 below — this is most of what's "next."

---

## 10. Features we're actively trying to build next

This is the honest "not built yet" list — the things people might assume already exist but don't:

**More content formats**
- Social media posts (Twitter/X, LinkedIn, Instagram captions)
- Newsletter
- Podcast (audio-only, reuses the voice pipeline)
- Presentation / slide deck
- Infographic, email campaign, landing page (further out)

**Content Calendar** *(doesn't exist at all yet)*
- Weekly/monthly calendar view of scheduled and published content across all projects and formats
- Queue projects for scheduled publishing at a specific date/time
- Overdue / upcoming post tracking
- Reliable retry if a scheduled publish fails

**Performance & Analytics** *(doesn't exist at all yet)*
- Pulling real post-publish metrics (views, watch time, CTR, likes, comments from YouTube's API)
- A performance dashboard per project and per format
- Feeding underperforming results back into future generations (closed-loop improvement)
- Cross-project analytics ("what topics/styles work best for me")
- Design decision already made for this: each format shows its own *native* metric (views for video, reads for blog) — no invented cross-format "engagement score" trying to make them comparable

**Brand & personalization** *(doesn't exist at all yet)*
- A Brand Profile (tone, audience, topics to avoid, example content) that gets injected into every agent's prompt automatically
- Audience persona targeting
- A dedicated "Hook Agent" to optimize the first 15 seconds of a video
- A dedicated "CTA Agent" to optimize the call-to-action at the end

**More publishing platforms**
- Instagram, TikTok, Facebook, LinkedIn, Twitter/X publishing
- Actual WordPress/Medium blog publishing (connection exists, publish flow doesn't yet)
- Mailchimp/ConvertKit for newsletters
- Scheduling a publish for a specific date/time per platform
- Publishing to multiple platforms at once

**Multi-language**
- Enforcing SEO metadata and subtitles in the selected language (not just the script)
- Auto-localization — generating other languages without a full regeneration
- A second voiceover track in a second language

**Team & collaboration** *(deliberately deferred, later-phase)*
- Sharing projects, commenting, approve/reject workflows
- Role-based access (creator / reviewer / admin)
- A public preset/template marketplace

**Developer/academic-facing features**
- Full structured audit trail of every AI call (prompt, model, latency, raw output, whether a fallback was triggered)
- An "explainability" view in the UI showing exactly what model/prompt/sources were used per stage
- Public REST API documentation for third parties

---

## 11. Where the frontend is heading (target design — not built yet)

Separately from the checklist, there's an agreed-but-not-yet-implemented **target frontend architecture** worth knowing about, so it's clear what's a firm plan vs. what's already real:

- The current pages (`/generate`, `/projects/:id/workspace`, `/projects/:id`) are the **near-term, already-implemented** version of the multi-format UI.
- The **longer-term target design** (documented separately) restructures this further: a Dashboard showing per-format status pills on each project card, a "Project Overview" page with shared research above a track-switcher and an explicit "+ Add format" entry point (the UI hook for the future repurposing engine), a dedicated multi-platform Publish flow (showing already-published / currently-selecting / not-connected states per platform, with a Now-vs-Schedule toggle), a Content Calendar, an Onboarding flow to capture the Brand Profile on signup, and a global Analytics page.
- **This target design is agreed but not committed to specific routes yet** — treat it as direction, not a spec to build against literally today.

---

## 12. Known issues worth knowing about

- **RAG fact-check accuracy** — see Section 6. Fix written, not yet re-verified live.
- **Autopilot publish behavior is an open product decision.** Right now, Autopilot mode publishes immediately the moment the pipeline finishes (no manual confirmation step). The alternative — generate automatically but always require a manual "publish" click — hasn't been decided yet. If you're picking this up, know that today's behavior is the "publish immediately" version.
- **Per-stage audit logging is partial.** We currently only capture the *last error* per stage, not a full log of every single agent call. Worth knowing if you're debugging something that failed silently earlier in a run.

---

## 13. Quick glossary

| Term | Meaning |
|---|---|
| **Project** | A topic/campaign container. Can hold multiple format tracks. |
| **Format track** | One format's independent pipeline within a project (e.g. the video track, the blog track). |
| **CIG (Content Intent Graph)** | The structured summary of research (hook, key points, structure, tone, audience, keywords) that every generation stage reads from instead of raw research text. |
| **Autopilot** | Runs the full pipeline with no human stops. |
| **Review mode / Human-in-the-Loop** | Pauses after every stage for approval before continuing. |
| **RAG** | Retrieval-Augmented Generation — grounding AI output in real, retrieved web sources instead of the model's memory alone. |
| **SSE** | Server-Sent Events — how the frontend gets live pipeline progress updates without polling. |

---

## 14. Where to look in the code

- `backend/agents/` — the individual pipeline agents (Research, Script, CIG, etc.)
- `backend/workflows/` — orchestration logic that chains agents together per format
- `backend/services/` — business logic (FormatTrackService, PublishService, AIService, RAG service, etc.)
- `backend/tasks/` — Celery task definitions
- `backend/api/routes/` — the FastAPI route handlers
- `frontend/src/pages/` — the actual screens (GenerateProjectPage, ProjectWorkspacePage, ProjectDetailsPage, etc.)
- `docs/frontend-architecture.md` — the longer-term target frontend design referenced in Section 11
- `nova-feature-checklist.md` — the full, granular feature-by-feature status list this document was summarized from

---

*Questions about anything in here? Ping whoever's been driving the recent frontend/backend work, or check the checklist file above for the most granular, up-to-date status per feature.*
