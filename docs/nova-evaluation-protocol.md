# Nova Evaluation Protocol

## Purpose

This protocol defines a repeatable evaluation of Nova as a system that retrieves web evidence, builds a shared Content Intent Graph (CIG), and uses that project context in multiple format pipelines. It is designed to describe system behavior and measure traceability, cross-format agreement, and workflow reliability without assuming that the CIG improves factual accuracy before results establish that.

## Research question

How does Nova's shared research and CIG workflow support traceable and consistent generation across selected content formats, and what reliability and output-quality limits appear in repeated runs?

## Scope

Evaluate Video, Shorts & Reels, Blog, and Podcast. Social Posts are excluded from the user-facing product scope. The primary study uses two formats from the same project at a time, since that directly exercises reuse of one research and CIG stage by multiple tracks.

## Topic set

Use six topics with known scope and enough public evidence. Freeze the exact prompt text before runs.

| ID | Topic | Topic class | Reason for inclusion |
|---|---|---|---|
| T1 | The causes and major turning points of World War I | Stable historical | Broad topic with a well-established chronology |
| T2 | How lithium-ion electric vehicle batteries degrade | Technical explainer | Requires mechanism, factors, and practical context |
| T3 | How the Apollo 11 mission reached and landed on the Moon | Stable historical | Clear timeline and primary-source availability |
| T4 | How retrieval-augmented generation works in a production content workflow | Technical explainer | Tests whether technical concepts can transfer between formats |
| T5 | The U.S. Department of Energy's December 2026 announcement about the Lux supercomputer and Genesis Mission | Recent/current | Tests retrieval and extraction for a dated development with a primary government source |
| T6 | How a household heat pump works and what affects its efficiency | Practical explainer | Tests practical explanation without relying on a historical narrative |

For T5, record the exact query, run date, and reference pages used to establish the event. Freeze the event date window to December 2026; do not substitute another recent topic after seeing outputs. Keep the same topic wording, language, model route, and settings across repetitions.

## Conditions and run count

Run each topic three times with the same configured settings. Each run generates two formats together from one project, producing 18 projects total. Rotate the format pair so each format appears in a useful number of runs:

| Topic | Format pair |
|---|---|
| T1 | Video + Blog |
| T2 | Blog + Podcast |
| T3 | Video + Shorts & Reels |
| T4 | Blog + Podcast |
| T5 | Video + Blog |
| T6 | Video + Shorts & Reels |

Repeat each row three times. Use a fixed 60-second target for full Video, the pipeline's fixed 30-second target for Shorts & Reels, Standard blog length, and the same review/autopilot mode for all runs. Use the same topic-specific voice/style and keep all other settings fixed across repetitions. Save the exact settings. If a valid run is interrupted by infrastructure failure, retain its record and rerun with a new run ID; do not silently overwrite it.

This is a system evaluation, not a causal ablation. A claim that shared CIG reuse is better than independent generation would require a separate baseline condition and comparable settings. Do not make that claim from this protocol alone.

## Capture for every run

Create a run record with a unique ID and save:

1. Exact topic and prompt, selected formats, language, model route, settings, timestamps, and software revision.
2. Search results, attempted sources, extraction outcomes, source metadata, selected evidence passages, and all retrieval warnings.
3. Full research report, validated CIG JSON, schema version, grounding warnings, and retry count.
4. Final output for each format, including script/article/audio metadata, visual assets where applicable, SEO fields, and source references shown to the user.
5. Per-stage start/end times, completion state, errors, retries, manual review decisions, and publication status when tested.

Store raw run material privately in a stable folder structure such as `evaluation/runs/<run_id>/`. Remove account tokens, private credentials, and personal information. Keep the paper's released examples limited to material that can be shared.

## Measures

### Retrieval and evidence traceability

- **Source extraction success:** successfully extracted pages divided by attempted pages.
- **Evidence coverage:** selected passages that contain usable topic evidence divided by selected passages, assessed by a written rubric.
- **Claim traceability:** factual claims in the CIG and final outputs that resolve to a stored source/passage divided by factual claims sampled for review.
- **Unsupported or uncertain claims:** count separately; a present URL or matching quotation is not proof of semantic support.

### Cross-format consistency

For each project, reviewers identify factual claims repeated or implied across its two outputs and label each pair as consistent, conflicting, or not comparable. Report consistent pairs divided by comparable claim pairs, plus the number of pairs and examples. Do not treat different levels of detail as contradiction.

### Output and workflow behavior

- Requested versus actual word count for blogs and requested versus rendered duration for video, Shorts, and podcasts.
- End-to-end completion by format and by stage.
- Stage time and total time, reported as median and range across runs.
- Failure and retry counts by stage; report recovery only when a retry actually occurred.
- Brand Profile adherence, if personalization is evaluated, with a prewritten rubric and separate reviewer scores.

### Publishing

Run publishing checks separately from generation evaluation. Record the connected platform, attempted time, returned platform ID/link, platform status confirmation, and any failure. Do not count a queued upload as published. Use test/draft publication where supported and clearly distinguish it from public release.

## Review procedure

Prepare a short annotation guide before reviewing outputs. Have two reviewers independently assess evidence relevance, claim traceability, cross-format agreement, and major output defects. Resolve disagreements by discussion and report agreement before resolution. Reviewers should see the saved source passages and outputs. If only one reviewer is available, state that limitation and retain the rubric and annotated examples.

## Reporting rules

- Report raw counts alongside percentages and include denominators.
- Report all 18 planned runs, including failures and incomplete outputs.
- Separate measured results from interpretation.
- Do not claim factual accuracy from quote-presence checks alone.
- Do not claim CIG benefit without a baseline or ablation.
- Do not claim production reliability from a small local experiment.
- Include representative successes and failures, not only polished examples.

## Immediate execution checklist

1. Freeze the settings above and record the model route and code revision.
2. Create the run-record template and annotation rubric.
3. Run one pilot project with Video + Blog to verify that all required artifacts and timestamps can be captured.
4. Adjust only the capture process if needed, then freeze the protocol and run the 18-project study.

