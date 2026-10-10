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
