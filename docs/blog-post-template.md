# Flexible blog article format

AI Content Factory uses a shared article envelope with flexible sections. It is designed to fit news, explainers, how-to articles, opinion, listicles, comparisons, reviews, profiles, case studies, interviews, announcements, evergreen guides, and requests that do not fit those labels.

The title is the post's H1 and is rendered separately from the body. The cover image is also handled by the existing image stage. The article body is assembled by the application from structured fields; the language model does not generate HTML or a long Markdown string.

## Stable envelope

```json
{
  "article_type": "news | explainer | how_to | opinion | listicle | comparison | review | profile | case_study | interview | announcement | evergreen_guide | other",
  "title": "...",
  "meta_description": "...",
  "target_reader": "...",
  "angle": "...",
  "as_of": "... or empty when not relevant/verified",
  "introduction": "...",
  "sections": [
    {
      "heading": "...",
      "blocks": [
        {
          "kind": "paragraph | bullets | steps | quote | callout | comparison",
          "text": "... or empty",
          "items": [],
          "attribution": "... or empty",
          "source_refs": ["S1"]
        }
      ]
    }
  ],
  "key_takeaways": [],
  "conclusion": "... or empty",
  "faqs": [],
  "cta_text": "... or empty",
  "cta_url": "... or empty",
  "closing_question": "... or empty",
  "tags": []
}
```

The stable core is the title, meta description, article type, introduction, and at least one section with readable content. The ending is allowed to be natural: takeaways, conclusion, FAQs, CTA, and closing question are optional and should be omitted when they do not suit the request. Explicit length requests take priority; the generator does not pad short news updates into essays.

## Type-aware guidance

- **News/current events:** separate what happened from context; use supplied traceable sources; cite the relevant source IDs; only label an as-of date when supported. Never imply the research is live or current if it is not.
- **Explainers and evergreen guides:** build from basic concepts toward implications; use examples only when supported.
- **How-to:** use ordered steps when the request is instructional; do not invent prerequisites or results.
- **Opinion/analysis:** make the viewpoint clear and distinguish it from established fact; acknowledge relevant limits or counterarguments.
- **Listicles:** make each section a distinct item with a useful explanation; avoid padding the list.
- **Comparisons/reviews:** state the supplied criteria and evidence; do not invent rankings, personal experience, or product claims.
- **Profiles/interviews/case studies:** use only supplied people, quotes, events, and outcomes; do not fabricate dialogue or biographical details.
- **Announcements:** prioritize the actual change, who it affects, when it applies, and what readers should do, when those details are supplied.

## Rendering and safety rules

- The generator chooses headings and ordered content blocks to fit the request rather than following one fixed number of sections.
- Paragraph, bullet, numbered-step, quote, callout, and comparison blocks are assembled by the app. An unknown block kind falls back to its text/items as ordinary content so it is not silently lost.
- Citations may only resolve against supplied HTTP(S) source records. Unrecognized source IDs are ignored; URLs are never fabricated by the renderer.
- CTA URLs are included only when supplied in the user's request. A CTA, FAQ, or closing question is not mandatory.
- Paragraph whitespace is normalized, and the compiler rejects only missing core content or an effectively empty article—not a specific article length or fixed section count.

## Shared content settings (product direction)

These are shared content-planning controls, not blog-format-specific settings. They should eventually be reusable across formats (for example, blogs, newsletters, scripts, and social posts) wherever they apply. Keep them in a common content-settings area rather than duplicating them on a blog-only settings page.

- **Key points to include:** optional user-provided facts, arguments, product details, or questions the content must cover.
- **Research and sources:** allow users to provide sources, request research, or have content based on their own notes. Factual claims should be grounded in available sources; uncertainty should not be presented as established fact.
- **SEO preferences:** optional target keyword and related terms. Use these to guide relevant titles and headings without awkward repetition. Formats that do not use SEO can ignore these fields.
- **Call to action:** optional requested next step, such as subscribing, trying a product, reading related content, or contacting a business. Omit it when none is requested or appropriate.

These settings are optional and are not mandatory article sections. Each format should use only the settings that apply. When implementation begins, pass them to format generators through a reusable shared input model while keeping the generated article schema format-specific.

## Blog-specific Configure settings

The Blog format has its own **Configure** page, parallel to Video's Configure flow. The topic and shared project settings (including language, AI model, and mode) stay on the Generate page and are not duplicated here.

- **Post type:** choose a known type or let the generator infer one. A selected type sets the article type and gives the model type-specific structural instructions.
- **Suggested title:** optional headline suggestion, distinct from the required topic on Generate. The model uses it as direction and may refine the wording while preserving its central promise.
- **Audience:** optional reader description; guides vocabulary, background assumptions, examples, and explanation depth.
- **Tone:** automatic, conversational, professional, educational, persuasive, or analytical; steers prose style without changing facts.
- **Length:** Short, Standard, or In-depth. The target range varies by post type. The compiler asks for the range and retries once when the result falls materially below its minimum, then records actual count and any remaining shortfall.
- **Additional instructions:** optional free text for post-specific direction such as point of view or emphasis.
- **Layout:** optional table of contents, key takeaways, FAQs, pros/cons for reviews and comparisons, and practical callouts. Enabled elements are requested in structured output and rendered as page components. Disabled modules are removed from the output. A TOC is rendered only when enough section headings exist.
- **Featured image:** Generate, Upload, Find online, or No image. Uploads are normalized and stored in project assets. Online search uses a reuse-rights filter, shows source/license details when available, and checks the selected result against a fresh topic search before download. The source attribution is retained; users should verify reuse rights at the source.

The frontend sends these fields in `blog_settings`; `BlogTrackState` carries them to the compiler and image agent. No blog-specific topic or language setting is added. Shared content settings remain future cross-format work.
