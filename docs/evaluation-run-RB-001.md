# Evaluation Run RB-001: Rainbow Formation

## Run identity and setup

- Project: `393adb9b-8263-4f20-b095-270084721595`
- Topic: How rainbows form: the role of sunlight, water droplets, and the observer
- Mode: autopilot
- Language: English
- AI route: local AI
- Observed audit interval: 2026-12-23 21:55:04 to 22:20:35 at UTC+05:30 (25 min 31 sec wall time)
- Track execution: sequential. The video audit stages ended before blog began; blog ended before podcast; podcast ended before Shorts.
- Recorded stage-duration sum: 1,201.5 seconds (20 min 1.5 sec). This is the sum of stage durations, not wall time.

## Shared research and CIG

- Research stage: succeeded, 62.87 seconds
- CIG stage: succeeded, 31.92 seconds
- Saved source records: 5
- Saved evidence passages: 5
- Saved research warnings: 6
- Warnings include incomplete extraction (3 of 5 pages), snippet-backed evidence, unresolved or missing source/quotation matches, and the absence of semantic entailment checking. These warnings are retained as system evidence limitations; the project owner reviewed the generated outputs and reported that the information is factually correct.

## Track stages and generated outputs

All 28 stage-audit records for this run report `succeeded`: 2 shared stages, 8 video stages, 4 blog stages, 6 podcast stages, and 8 Shorts stages.

| Track | Stage time sum | Output / measured duration | Recorded delivery |
|---|---:|---|---|
| Full video | 574.04 s | MP4: 73.93 s; saved target: 60 s | Local artifact; project setting says defer publishing |
| Blog | 232.16 s | 1,182 words reported; target range 800–1,200 | WordPress URL recorded at `cropcompass.local` |
| Podcast | 67.21 s | MP3: 143.38 s | Local MP3 artifact |
| Shorts & Reels | 233.33 s | MP4: 43.86 s; saved target: 30 s | YouTube URL recorded |

The project owner confirms the selected podcast duration was 2 minutes and considers the 2 min 23.38 sec output acceptable. The saved `podcast_state.json` contains `duration: 300` seconds; this persisted value is retained as a configuration-record detail, while the user-confirmed UI setting is recorded as the intended target.

The full video and Shorts outputs exceed their stored target durations by 13.93 sec (23.2%) and 13.86 sec (46.2%), respectively. The blog's saved `word_count` is within its saved target range. These values describe this single run and are not repeatability or quality estimates.

## Publication and artifact observations

- Blog publication data records a WordPress destination.
- Shorts publication data records a YouTube destination.
- Full video has a local MP4 and `defer_publishing: true`; no platform publication URL is recorded in its project state.
- Podcast has generated MP3 files and a download path; no podcast hosting platform is recorded.
- The blog cover attribution points to a Britannica rainbow diagram. It carries the application's notice to verify reuse rights at the source.

## Data limitations and follow-up

- Project-owner review: all four outputs were judged factually correct, with no quality problems. The owner accepted the podcast's 2 min 23.38 sec runtime for the 2-minute setting. This is a qualitative review; passage-level relevance and claim-pair counts from the detailed rubric were not separately recorded.
- The local MySQL server was unavailable during this inspection, so current database-backed project/track status rows could not be checked. Completion is supported by the saved main project state, successful stage-audit records, and present output artifacts.
- Code revision was not recorded.
- Keep the original evidence files under `backend/storage/projects/393adb9b-8263-4f20-b095-270084721595` with this log entry.
