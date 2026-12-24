# Pilot 001 Results

## Run identity

- Project: `baea8265-fb17-4145-8da4-98c1fd1f8a84`
- Topic: The causes and major turning points of World War I
- Formats: Video + Blog
- Mode/model/language: Autopilot, local AI, English
- Video target: 60 seconds (confirmed as intended by the user)
- Blog target: Standard
- Project artifacts: `backend/storage/projects/baea8265-fb17-4145-8da4-98c1fd1f8a84/`

## Measured from saved artifacts

| Measure | Pilot result | Interpretation / caveat |
|---|---:|---|
| Sources attempted | 5 | One project run |
| Full-page extraction | 3/5 (60%) | Two sources used snippet fallback |
| Selected evidence passages | 8 | Saved in project state |
| Research/CIG warning count | 8 | Includes extraction, missing/unsupported quote, and semantic-verification caveats |
| CIG key points | 5 | The saved CIG reports 2 with quote present but semantically unverified, and 3 unsupported |
| Blog length | 1,569 words counted by Nova | Four sections; effective saved target was 800–1,200 words, so this pilot exceeded the maximum by 369 words (30.8%) |
| Video plan | 5 scenes; 82 planned seconds | Project target was 60 seconds; this is a planning estimate |
| Rendered video length | 82.69 seconds | 22.69 seconds above target (37.8% over); materially misses a near-60-second runtime target |
| End-to-end output | Video and Blog completed | Both were published to connected platforms in this run |

## Human review still required

The rubric has not yet been independently applied. In particular, source relevance and cross-format claim agreement need reviewers to inspect the saved passages, CIG, video script, and blog text. The 2/5 extraction failures are measurable, but the relevance/consistency measures require annotation. Stage-level timestamps and a git revision were not recorded for this pilot.

## Pilot conclusion

The project saved enough research, passage, CIG, and output data to support a useful evaluation. This run exposes two output-adherence issues: the rendered video is substantially longer than its 60-second target, and the blog exceeds its saved Standard explainer range of 800–1,200 words. The CIG grounding warnings also need manual review; quote presence alone must not be counted as evidence that a claim is supported.

Do not treat this one run as an accuracy or reliability estimate. Keep it as pilot data and retain all its warnings and output files.
