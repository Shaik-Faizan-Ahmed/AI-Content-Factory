# Landing page experiment — cinematic scroll-story

Branch: `landing-page-experiment` (isolated from `main`, not merged until fully validated)

Origin: concept co-developed with ChatGPT — a scrollytelling landing page where the user's scroll journey is "sit at desk → laptop opens → camera pushes through the screen into Nova's UI → watch content get generated and published across platforms → zoom out to analytics → zoom out further to logo/CTA." Full original concept doc pasted into chat, not duplicated here — see chat history around the branch creation for the full scene-by-scene writeup.

Decision: chose the "laptop journey" concept over a literal "factory" framing — better metaphor alignment (user becomes the creator, not an observer watching a machine), matches the product's actual "type a topic, get output" experience.

Tech stack: React Three Fiber (not Spline — need code-level control over camera sync, not a black-box embed), GSAP ScrollTrigger + Lenis for scroll-tied animation, stylized low-poly assets (not photorealistic — faster to build, more reliably performant, matches the "premium not industrial" direction).

## Phase plan
- **Phase A — De-risk spike: COMPLETE, PASSED.** `SpikePage.jsx` at `/spike` route — minimal scroll-driven camera dolly toward a simple stylized laptop shape, Lenis-smoothed, GSAP ScrollTrigger scrub-driven. User-tested and confirmed smooth. This was the single highest-risk unknown in the whole concept (unproven scroll-tied 3D camera performance) — now proven viable, so committing fully to the concept rather than scaling back to a 2D fallback.
- **Phase B — The "wow" moment (in progress next):** full reality → laptop opens → camera pushes in → pass through the screen → into Nova's UI transition, polished to completion before touching later scenes. Highest-value beat in the whole concept per the original doc's own framing.
- **Phase C — "Inside Nova" sequence:** prompt typing → research/script/image/voice/video cards animating in → network/graph visualization connecting them. Lower risk than Phase B — DOM/HTML + GSAP timelines, not 3D.
- **Phase D — Publish burst + analytics counter-up + zoom out to logo/CTA.** Lowest risk of the build.
- **Phase E — Mobile fallback:** deliberately separate, simpler experience (static sections, fade-ins, no 3D pass-through) rather than degrading the desktop version. `prefers-reduced-motion` needs a real static fallback too — both accessibility and some users find scroll-jacking nauseating.
- **Phase F — Performance/real-device QA pass.**

## Notes
- `SpikePage.jsx` is throwaway/scaffolding — not meant to become the real landing page directly, just proof-of-mechanic. Expect it to be replaced wholesale in Phase B, not incrementally extended.
- Dependencies added to `frontend/package.json`: `three`, `@react-three/fiber`, `@react-three/drei`, `gsap`, `lenis`. Clean install against React 19, no peer-dep conflicts. `npm audit` flagged 4 high-severity vulnerabilities on install — not yet investigated, likely transitive dev-tooling deps of the 3D ecosystem; worth a look before merging to `main`, not blocking for continued spike work.
