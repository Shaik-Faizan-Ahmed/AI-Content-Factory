import { useState } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import { useProjectConfig } from "../context/ProjectConfigContext"

const TYPES = [
    ["auto", "Choose for me"], ["news", "News"], ["explainer", "Explainer"],
    ["how_to", "How-to guide"], ["opinion", "Opinion"], ["listicle", "Listicle"],
    ["comparison", "Comparison"], ["review", "Review"], ["profile", "Profile"],
    ["case_study", "Case study"], ["interview", "Interview"], ["announcement", "Announcement"], ["evergreen_guide", "Evergreen guide"],
]
const TONES = ["auto", "conversational", "professional", "educational", "persuasive", "analytical"]
const LENGTHS = ["Short", "Standard", "In-depth"]

function Group({ title, children }) {
    return <section style={{ background: "#fbfbfb", border: "1px solid #ececec", borderRadius: 16, padding: 22, marginBottom: 20 }}>
        <h2 style={{ margin: "0 0 18px", fontSize: 12, letterSpacing: ".06em", textTransform: "uppercase" }}>{title}</h2>
        <div style={{ display: "grid", gap: 18 }}>{children}</div>
    </section>
}

function Field({ label, hint, children }) {
    return <div>
        <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 7 }}>{label}</div>
        {hint && <div style={{ fontSize: 11, color: "#888", marginBottom: 8 }}>{hint}</div>}
        {children}
    </div>
}

function Toggle({ label, hint, checked, onChange, disabled = false }) {
    return <label style={{ display: "flex", alignItems: "center", gap: 10, opacity: disabled ? .45 : 1, cursor: disabled ? "not-allowed" : "pointer" }}>
        <input type="checkbox" checked={checked} disabled={disabled} onChange={e => onChange(e.target.checked)} />
        <span><strong style={{ fontSize: 13 }}>{label}</strong>{hint && <span style={{ display: "block", fontSize: 11, color: "#888", marginTop: 2 }}>{hint}</span>}</span>
    </label>
}

// The app's global `color-scheme: light dark` can make native form controls
// inherit white text while this page uses white backgrounds. Pin controls to
// light mode and set both foreground and background explicitly.
const inputStyle = { width: "100%", boxSizing: "border-box", padding: "11px 13px", font: "inherit", fontSize: 13, color: "#1a1a1a", border: "1px solid #e5e5e5", borderRadius: 8, background: "#fff", colorScheme: "light" }
const optionStyle = { color: "#1a1a1a", backgroundColor: "#fff" }
const buttonStyle = { padding: "9px 14px", border: "1px solid #e5e5e5", borderRadius: 8, background: "#fff", color: "#1a1a1a", colorScheme: "light", cursor: "pointer", fontWeight: 600 }

export default function GenerateBlogSettingsPage() {
    const navigate = useNavigate()
    const { config, updateBlogSettings } = useProjectConfig()
    const initial = config.blogSettings
    const [articleType, setArticleType] = useState(initial.articleType)
    const [suggestedTitle, setSuggestedTitle] = useState(initial.suggestedTitle)
    const [audience, setAudience] = useState(initial.audience)
    const [tone, setTone] = useState(initial.tone)
    const [length, setLength] = useState(initial.length)
    const [customInstructions, setCustomInstructions] = useState(initial.customInstructions)
    const [tableOfContents, setTableOfContents] = useState(initial.tableOfContents)
    const [keyTakeaways, setKeyTakeaways] = useState(initial.keyTakeaways)
    const [faqs, setFaqs] = useState(initial.faqs)
    const [prosCons, setProsCons] = useState(initial.prosCons)
    const [callouts, setCallouts] = useState(initial.callouts)
    const [imageMode, setImageMode] = useState(initial.imageMode)
    const [imageData, setImageData] = useState(initial.imageData)
    const [imageQueries, setImageQueries] = useState(() => {
        const existing = initial.imageQueries || (initial.imageQuery ? [initial.imageQuery] : [])
        return existing.length ? existing : (config.topic ? [config.topic] : [])
    })
    const [newImageQuery, setNewImageQuery] = useState("")
    const [imageAttribution, setImageAttribution] = useState(initial.imageAttribution)
    const [error, setError] = useState("")

    const isReviewType = ["review", "comparison"].includes(articleType)
    const addImageQuery = () => {
        const query = newImageQuery.trim()
        if (!query) return
        if (imageQueries.some(item => item.toLowerCase() === query.toLowerCase())) {
            setError("That search phrase is already in the list.")
            return
        }
        setImageQueries(current => [...current, query])
        setNewImageQuery("")
        setError("")
    }

    const onUpload = (file) => {
        setError("")
        if (!file) return
        if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) { setError("Choose a PNG, JPEG, or WebP image."); return }
        if (file.size > 8 * 1024 * 1024) { setError("The image must be 8 MB or smaller."); return }
        const reader = new FileReader()
        reader.onload = () => { setImageData(String(reader.result || "")); setImageAttribution(null) }
        reader.onerror = () => setError("The selected image could not be read.")
        reader.readAsDataURL(file)
    }

    const save = () => {
        updateBlogSettings({
            articleType, suggestedTitle: suggestedTitle.trim(), audience: audience.trim(), tone,
            length, customInstructions: customInstructions.trim(), tableOfContents, keyTakeaways,
            faqs, prosCons, callouts, imageMode, imageData, imageAttribution, imageQueries,
        })
        navigate("/generate")
    }

    const selectedType = TYPES.find(([value]) => value === articleType)?.[1] || "Choose for me"

    return <div style={{ minHeight: "100vh", background: "#fff", color: "#1a1a1a", fontFamily: "system-ui, -apple-system, sans-serif" }}>
        <Navbar /><div style={{ height: 56 }} />
        <div style={{ maxWidth: 900, margin: "0 auto", padding: "28px 24px 100px" }}>
            <button onClick={() => navigate("/generate")} style={{ ...buttonStyle, marginBottom: 20, color: "#666" }}>← Back to generate</button>
            <div style={{ marginBottom: 24 }}>
                <div style={{ fontSize: 11, fontWeight: 800, color: "#999", letterSpacing: ".08em", textTransform: "uppercase" }}>Configuring: Blog</div>
                <h1 style={{ fontSize: 27, margin: "7px 0" }}>Blog settings</h1>
                <p style={{ fontSize: 13, color: "#777", margin: 0 }}>The topic and shared settings stay on the Generate page.</p>
                {config.topic && <div style={{ marginTop: 14, padding: "11px 13px", background: "#f7f7f7", border: "1px solid #e5e5e5", borderRadius: 8, fontSize: 13 }}><strong>Topic</strong><div style={{ marginTop: 4, color: "#555" }}>{config.topic}</div></div>}
            </div>

            <Group title="Article">
                <Field label="Post type" hint="Guides the article structure and writing instructions.">
                    <select value={articleType} onChange={e => setArticleType(e.target.value)} style={inputStyle}>{TYPES.map(([v, label]) => <option key={v} value={v} style={optionStyle}>{label}</option>)}</select>
                </Field>
                <Field label="Suggested title (optional)" hint="A headline idea; the topic remains the subject of the post.">
                    <input value={suggestedTitle} onChange={e => setSuggestedTitle(e.target.value)} maxLength={160} placeholder="Suggest a headline" style={inputStyle} />
                </Field>
                <Field label="Audience (optional)" hint="Describe who should find this post useful.">
                    <input value={audience} onChange={e => setAudience(e.target.value)} placeholder="e.g. first-time home gardeners" style={inputStyle} />
                </Field>
                <Field label="Tone">
                    <select value={tone} onChange={e => setTone(e.target.value)} style={inputStyle}>{TONES.map(v => <option key={v} value={v} style={optionStyle}>{v === "auto" ? "Choose for me" : v[0].toUpperCase() + v.slice(1)}</option>)}</select>
                </Field>
                <Field label={`Length: ${LENGTHS[length]}`} hint={`Target adapts to the selected post type (${selectedType}).`}>
                    <input type="range" min="0" max="2" step="1" value={length} onChange={e => setLength(Number(e.target.value))} style={{ width: "100%", accentColor: "#1a1a1a" }} />
                    <div style={{ display: "flex", justifyContent: "space-between", color: "#888", fontSize: 11 }}>{LENGTHS.map(v => <span key={v}>{v}</span>)}</div>
                </Field>
                <Field label="Additional instructions (optional)" hint="For example, ask for first person, practical examples, or a particular emphasis.">
                    <textarea value={customInstructions} onChange={e => setCustomInstructions(e.target.value)} rows={4} maxLength={2000} placeholder="Any extra direction for this blog post?" style={{ ...inputStyle, resize: "vertical" }} />
                </Field>
            </Group>

            <Group title="Article layout">
                <Toggle label="Table of contents" hint="Builds linked entries from the article's section headings." checked={tableOfContents} onChange={setTableOfContents} />
                <Toggle label="Key takeaways / TL;DR" hint="Shows a concise summary box above the article." checked={keyTakeaways} onChange={setKeyTakeaways} />
                <Toggle label="FAQ section" hint="Adds relevant questions and expandable answers." checked={faqs} onChange={setFaqs} />
                <Toggle label="Pros and cons" hint="Supported points in a comparison layout; only applies to reviews and comparisons." checked={prosCons} onChange={setProsCons} disabled={!isReviewType} />
                <Toggle label="Tips and warnings" hint="Uses callout blocks only when they add practical value." checked={callouts} onChange={setCallouts} />
            </Group>

            <Group title="Featured image">
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    {[["generate", "Generate"], ["upload", "Upload"], ["web", "Find online"], ["skip", "No image"]].map(([value, label]) =>
                        <button key={value} onClick={() => { setImageMode(value); setError("") }} style={{ ...buttonStyle, background: imageMode === value ? "#1a1a1a" : "#fff", color: imageMode === value ? "#fff" : "#1a1a1a" }}>{label}</button>
                    )}
                </div>
                {imageMode === "upload" && <Field label="Upload cover image" hint="PNG, JPEG, or WebP; up to 8 MB.">
                    <input type="file" accept="image/png,image/jpeg,image/webp" onChange={e => onUpload(e.target.files?.[0])} />
                    {imageData && <img src={imageData} alt="Selected cover" style={{ display: "block", maxWidth: 280, maxHeight: 160, objectFit: "cover", marginTop: 12, borderRadius: 8 }} />}
                </Field>}
                {imageMode === "web" && <>
                    <Field label="Image search phrases" hint="The project topic is added by default. During generation, the system tries these phrases in order until it finds a usable cover image.">
                        <div style={{ display: "grid", gap: 8 }}>
                            {imageQueries.map((query, index) => <div key={`${index}-${query}`} style={{ display: "flex", gap: 8, alignItems: "center" }}>
                                <input value={query} onChange={e => setImageQueries(current => current.map((item, i) => i === index ? e.target.value : item))} aria-label={`Image search phrase ${index + 1}`} style={inputStyle} />
                                <button type="button" onClick={() => setImageQueries(current => current.filter((_, i) => i !== index))} aria-label={`Remove phrase ${index + 1}`} style={{ ...buttonStyle, color: "#b91c1c" }}>Remove</button>
                            </div>)}
                            <div style={{ display: "flex", gap: 8 }}>
                                <input value={newImageQuery} onChange={e => setNewImageQuery(e.target.value)} onKeyDown={e => { if (e.key === "Enter") { e.preventDefault(); addImageQuery() } }} placeholder="Add another phrase, e.g. close-up of EV battery cells" style={inputStyle} />
                                <button type="button" onClick={addImageQuery} style={buttonStyle}>Add phrase</button>
                            </div>
                        </div>
                    </Field>
                    {imageAttribution && <div style={{ fontSize: 12, color: "#166534" }}>Previously selected: {imageAttribution.title} · {imageAttribution.source_name}</div>}
                    {!imageQueries.length && <div style={{ fontSize: 12, color: "#996515" }}>Add at least one phrase. The system uses the first phrase that returns a usable image.</div>}
                </>}
                {imageMode === "generate" && <p style={{ margin: 0, color: "#777", fontSize: 12 }}>The image generator will use the blog topic and final headline to make a relevant cover.</p>}
            </Group>

            {error && <div style={{ padding: 12, marginBottom: 16, color: "#b91c1c", background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 8, fontSize: 13 }}>{error}</div>}
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
                <button onClick={() => navigate("/generate")} style={buttonStyle}>Cancel</button>
                <button onClick={save} disabled={imageMode === "upload" && !imageData || imageMode === "web" && !imageQueries.some(query => query.trim())} style={{ ...buttonStyle, color: "#fff", background: "#1a1a1a", opacity: imageMode === "upload" && !imageData || imageMode === "web" && !imageQueries.some(query => query.trim()) ? .5 : 1 }}>Save settings</button>
            </div>
        </div>
    </div>
}
