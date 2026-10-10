import { useEffect, useState } from "react"
import Navbar from "../components/Navbar"
import { useBrandProfile } from "../context/BrandProfileContext"

const GROUPS = [
    { key: "common", title: "Brand identity", fields: [
        ["brand_name", "Brand name", "text", "Used in relevant titles, descriptions, and branded media."],
        ["description", "What the brand does", "textarea", "A short description to give each format useful context."],
        ["positioning", "Positioning and differentiators", "textarea", "What makes the brand distinctive."],
        ["audience", "Usual audience", "textarea", "A default audience; a project can specify a different one."],
        ["voice", "Voice and writing style", "textarea", "For example, warm, clear, curious, and never sales-heavy."],
        ["personality", "Personality traits", "textarea", "A few traits that should come through in the content."],
        ["preferred_terms", "Preferred terms", "textarea", "Separate terms with commas or new lines."],
        ["avoided_terms", "Terms or phrases to avoid", "textarea", "Separate terms with commas or new lines."],
        ["guardrails", "Editorial guardrails", "textarea", "Claims, disclaimers, or subjects that need special care."],
        ["storytelling", "Storytelling preferences", "textarea", "For example, examples first, data-led, or customer stories."],
        ["default_cta", "Default call to action", "textarea", "An optional next step. The generator uses it only when appropriate."],
        ["default_cta_url", "Approved CTA link", "text", "Only this supplied link may be used for the default CTA."],
        ["keywords", "Brand keywords", "textarea", "Optional SEO terms; separate with commas or new lines."],
        ["hashtags", "Brand hashtags", "textarea", "Used only in formats that support hashtags, when relevant."],
        ["brand_colors", "Brand colors", "text", "For example, #16324F, warm gold, and cream."],
        ["visual_style", "Visual style guidance", "textarea", "Guides generated covers, thumbnails, and scene imagery."],
    ] },
    { key: "video", title: "Video and YouTube", fields: [
        ["script_type", "Default video type", "select", "", ["", "educational", "documentary", "storytelling", "news", "motivational", "brainrot", "listicle", "comparison"]],
        ["visual_style", "Default visual style", "select", "Preselects this style in Video settings.", ["", "documentary", "cinematic", "realistic", "pixar", "anime", "motion_graphics", "ai_generated", "product_commercial"]],
        ["voice", "Default narration voice", "select", "Preselects this voice in Video settings.", ["", "narrator", "male", "female", "energetic", "corporate", "funny"]],
        ["opening_instruction", "Opening instruction for the AI", "textarea", "Direction for the first spoken words; the AI writes the line naturally."],
        ["closing_instruction", "Closing instruction for the AI", "textarea", "Direction for the final spoken words; the AI writes the line naturally."],
        ["pacing", "Pacing and segment pattern", "textarea", "For example, open with a question, explain three points, then recap."],
        ["visual_motifs", "Recurring visual motifs", "textarea", "Settings, props, or visual cues that can recur across videos."],
        ["youtube_category_id", "Default YouTube category ID", "text", "Optional YouTube category ID, such as 27 for Education."],
        ["youtube_playlist_id", "Default YouTube playlist ID", "text", "Optional playlist ID. YouTube may ask you to reconnect to grant playlist access."],
    ] },
    { key: "blog", title: "Blog", fields: [
        ["article_type", "Default article type", "select", "Used when the project leaves its blog post type on automatic.", ["", "explainer", "how_to", "opinion", "listicle", "comparison", "review", "profile", "case_study", "evergreen_guide"]],
        ["editorial_rules", "Editorial conventions", "textarea", "Preferred point of view, spelling, headings, or explanation style."],
        ["opening_instruction", "Introduction guidance", "textarea", "Guides the introduction without becoming a repeated fixed sentence."],
        ["closing_instruction", "Conclusion guidance", "textarea", "Guides the conclusion without becoming a repeated fixed sentence."],
        ["focus_keywords", "Default focus keywords", "textarea", "Optional keywords for relevant articles."],
        ["internal_links", "Approved internal links", "textarea", "URLs with short labels, one per line."],
        ["author_name", "Default author/byline", "text", "Optional author name for WordPress posts."],
        ["wordpress_category", "Default WordPress category", "text", "Category name; applied if it exists on the connected site."],
        ["wordpress_tags", "Default WordPress tags", "textarea", "Tag names, separated by commas or new lines."],
    ] },
    { key: "podcast", title: "Podcast", fields: [
        ["show_name", "Show name", "text", "Used in episode metadata where it fits."],
        ["host_roles", "Host roles and dynamic", "textarea", "For example, one host explains while the other asks beginner questions."],
        ["host_voice_1", "Default Host 1 voice", "select", "Preselects the first host's voice.", ["", "narrator", "male", "female", "energetic", "corporate", "funny"]],
        ["host_voice_2", "Default Host 2 voice", "select", "Preselects the second host's voice.", ["", "narrator", "male", "female", "energetic", "corporate", "funny"]],
        ["opening_instruction", "Opening instruction for the AI", "textarea", "Guidance for a natural spoken introduction; not a line to repeat verbatim."],
        ["closing_instruction", "Closing instruction for the AI", "textarea", "Guidance for a natural spoken closing; not a line to repeat verbatim."],
        ["show_notes_style", "Show-notes format", "textarea", "Guides the episode description and show notes."],
        ["keywords", "Podcast keywords", "textarea", "Optional keywords for episode metadata."],
    ] },
    { key: "social", title: "Social and short-form video", fields: [
        ["script_type", "Default short-form style", "select", "Affects the reused short-form script generator.", ["", "educational", "documentary", "storytelling", "news", "motivational", "brainrot", "listicle"]],
        ["hook_instruction", "Hook guidance", "textarea", "The AI creates a fresh hook from this direction."],
        ["ending_instruction", "Ending guidance", "textarea", "Guides the final line or next step."],
        ["signature_phrases", "Signature phrases", "textarea", "Use selectively so they don't sound repetitive."],
        ["emoji_policy", "Emoji preference", "text", "For example, none, occasional, or energetic."],
        ["visual_style", "Default visual style", "select", "Guides short-form imagery.", ["", "documentary", "cinematic", "realistic", "pixar", "anime", "motion_graphics", "ai_generated"]],
        ["hashtags", "Default social hashtags", "textarea", "Applied only where relevant and within platform limits."],
    ] },
]

const inputStyle = { width: "100%", boxSizing: "border-box", padding: "11px 13px", border: "1px solid #e4e4e7", borderRadius: 8, color: "#18181b", background: "#fff", font: "inherit", fontSize: 13, colorScheme: "light" }

function Group({ title, children }) {
    return <section style={{ background: "#fff", border: "1px solid #e8e8e8", borderRadius: 14, padding: 22, marginBottom: 18 }}>
        <h2 style={{ fontSize: 14, margin: "0 0 18px", fontWeight: 750 }}>{title}</h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))", gap: 16 }}>{children}</div>
    </section>
}

export default function BrandProfilePage() {
    const { profile, loading, error: loadError, setError, saveProfile } = useBrandProfile()
    const [draft, setDraft] = useState(profile)
    const [saving, setSaving] = useState(false)
    const [saved, setSaved] = useState(false)
    const [error, setLocalError] = useState("")

    useEffect(() => setDraft(profile), [profile])
    const update = (section, key, value) => {
        setDraft(current => ({ ...current, [section]: { ...current[section], [key]: value } }))
        setSaved(false)
    }
    const onLogo = file => {
        setLocalError("")
        if (!file) return
        if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) { setLocalError("Choose a PNG, JPEG, or WebP logo."); return }
        if (file.size > 2 * 1024 * 1024) { setLocalError("Logo must be 2 MB or smaller."); return }
        const reader = new FileReader()
        reader.onload = () => update("common", "logo_data_url", String(reader.result || ""))
        reader.onerror = () => setLocalError("Could not read the selected logo.")
        reader.readAsDataURL(file)
    }
    const handleSave = async () => {
        setSaving(true); setLocalError(""); setError("")
        try { await saveProfile(draft); setSaved(true) }
        catch (e) { setLocalError(e?.response?.data?.detail || "Could not save the brand profile.") }
        finally { setSaving(false) }
    }

    return <div style={{ minHeight: "100vh", background: "#fafafa", color: "#18181b", fontFamily: "system-ui,-apple-system,sans-serif" }}>
        <Navbar /><div style={{ height: 56 }} />
        <main style={{ maxWidth: 1040, margin: "0 auto", padding: "32px 24px 100px" }}>
            <div style={{ marginBottom: 24 }}>
                <div style={{ fontSize: 11, fontWeight: 800, letterSpacing: ".09em", color: "#888", textTransform: "uppercase" }}>Reusable defaults</div>
                <h1 style={{ fontSize: 30, margin: "6px 0" }}>Brand Profile</h1>
                <p style={{ margin: 0, fontSize: 13, color: "#666", maxWidth: 740 }}>Everything is optional. Saved guidance becomes the default for new projects; project settings can override it. The AI interprets your instructions naturally instead of repeating them verbatim.</p>
            </div>
            {(error || loadError) && <div style={{ color: "#b91c1c", padding: 12, marginBottom: 14, background: "#fef2f2", borderRadius: 8 }}>{error || loadError}</div>}
            {loading ? <div style={{ color: "#777", padding: 30 }}>Loading your profile…</div> : <>
                {GROUPS.map(group => <Group key={group.key} title={group.title}>
                    {group.fields.map(([key, label, type, hint, options]) => <label key={key} style={{ display: "grid", gap: 6, alignContent: "start" }}>
                        <span style={{ fontSize: 12, fontWeight: 700 }}>{label}</span>
                        {hint && <span style={{ fontSize: 11, color: "#777", lineHeight: 1.45 }}>{hint}</span>}
                        {type === "textarea" ? <textarea rows={3} value={draft[group.key]?.[key] || ""} onChange={e => update(group.key, key, e.target.value)} style={{ ...inputStyle, resize: "vertical" }} />
                            : type === "select" ? <select value={draft[group.key]?.[key] || ""} onChange={e => update(group.key, key, e.target.value)} style={inputStyle}>{options.map(option => <option key={option || "blank"} value={option}>{option ? option.replaceAll("_", " ") : "No default"}</option>)}</select>
                                : <input value={draft[group.key]?.[key] || ""} onChange={e => update(group.key, key, e.target.value)} style={inputStyle} />}
                    </label>)}
                    {group.key === "common" && <div style={{ display: "grid", gap: 10, alignContent: "start" }}>
                        <span style={{ fontSize: 12, fontWeight: 700 }}>Optional logo</span>
                        <span style={{ fontSize: 11, color: "#777" }}>Applied as a small mark to generated blog covers and video thumbnails.</span>
                        <input type="file" accept="image/png,image/jpeg,image/webp" onChange={e => onLogo(e.target.files?.[0])} />
                        {draft.common.logo_data_url && <div style={{ display: "flex", alignItems: "center", gap: 12 }}><img src={draft.common.logo_data_url} alt="Brand logo preview" style={{ width: 90, height: 60, objectFit: "contain", border: "1px solid #eee", borderRadius: 6 }} /><button type="button" onClick={() => update("common", "logo_data_url", "")} style={{ ...inputStyle, width: "auto", cursor: "pointer" }}>Remove logo</button></div>}
                        <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 12 }}><input type="checkbox" checked={!!draft.common.watermark_brand_name} onChange={e => update("common", "watermark_brand_name", e.target.checked)} /> Use brand name as a watermark when no logo is uploaded</label>
                    </div>}
                </Group>)}
                <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: 14 }}>
                    {saved && <span style={{ color: "#166534", fontSize: 13 }}>Profile saved</span>}
                    <button onClick={handleSave} disabled={saving} style={{ padding: "12px 22px", border: 0, borderRadius: 9, background: "#171717", color: "#fff", fontWeight: 700, cursor: saving ? "wait" : "pointer" }}>{saving ? "Saving…" : "Save Brand Profile"}</button>
                </div>
            </>}
        </main>
    </div>
}
