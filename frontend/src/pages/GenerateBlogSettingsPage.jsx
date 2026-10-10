import { useState } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import { useProjectConfig } from "../context/ProjectConfigContext"
import { searchBlogCoverImages } from "../services/projectService"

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

const inputStyle = { width: "100%", boxSizing: "border-box", padding: "11px 13px", font: "inherit", fontSize: 13, border: "1px solid #e5e5e5", borderRadius: 8, background: "#fff" }
const buttonStyle = { padding: "9px 14px", border: "1px solid #e5e5e5", borderRadius: 8, background: "#fff", cursor: "pointer", fontWeight: 600 }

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
    const [imageUrl, setImageUrl] = useState(initial.imageUrl)
    const [savedImageQuery, setSavedImageQuery] = useState(initial.imageQuery)
    const [imageAttribution, setImageAttribution] = useState(initial.imageAttribution)
    const [imageQuery, setImageQuery] = useState(config.topic || "")
    const [imageResults, setImageResults] = useState([])
    const [searched, setSearched] = useState(false)
    const [searching, setSearching] = useState(false)
    const [error, setError] = useState("")

    const isReviewType = ["review", "comparison"].includes(articleType)
    const doSearch = async () => {
        if (!imageQuery.trim()) return
        setSearching(true); setError(""); setSearched(true)
        try { setImageResults(await searchBlogCoverImages(imageQuery.trim())) }
        catch (e) { setError(e?.response?.data?.detail || "Image search failed. Check the image-search configuration and try again.") }
        finally { setSearching(false) }
    }

    const onUpload = (file) => {
        setError("")
        if (!file) return
        if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) { setError("Choose a PNG, JPEG, or WebP image."); return }
        if (file.size > 8 * 1024 * 1024) { setError("The image must be 8 MB or smaller."); return }
        const reader = new FileReader()
        reader.onload = () => { setImageData(String(reader.result || "")); setImageUrl(""); setImageAttribution(null) }
        reader.onerror = () => setError("The selected image could not be read.")
        reader.readAsDataURL(file)
    }

    const save = () => {
        updateBlogSettings({
            articleType, suggestedTitle: suggestedTitle.trim(), audience: audience.trim(), tone,
            length, customInstructions: customInstructions.trim(), tableOfContents, keyTakeaways,
            faqs, prosCons, callouts, imageMode, imageData, imageUrl, imageAttribution,
            imageQuery: savedImageQuery,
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
                    <select value={articleType} onChange={e => setArticleType(e.target.value)} style={inputStyle}>{TYPES.map(([v, label]) => <option key={v} value={v}>{label}</option>)}</select>
                </Field>
                <Field label="Suggested title (optional)" hint="A headline idea; the topic remains the subject of the post.">
                    <input value={suggestedTitle} onChange={e => setSuggestedTitle(e.target.value)} maxLength={160} placeholder="Suggest a headline" style={inputStyle} />
                </Field>
                <Field label="Audience (optional)" hint="Describe who should find this post useful.">
                    <input value={audience} onChange={e => setAudience(e.target.value)} placeholder="e.g. first-time home gardeners" style={inputStyle} />
                </Field>
                <Field label="Tone">
                    <select value={tone} onChange={e => setTone(e.target.value)} style={inputStyle}>{TONES.map(v => <option key={v} value={v}>{v === "auto" ? "Choose for me" : v[0].toUpperCase() + v.slice(1)}</option>)}</select>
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
                    <Field label="Search images" hint="Search applies a reuse-rights filter; still verify the license on the source page before publishing.">
                        <div style={{ display: "flex", gap: 8 }}><input value={imageQuery} onChange={e => setImageQuery(e.target.value)} onKeyDown={e => e.key === "Enter" && doSearch()} placeholder="Image search terms" style={inputStyle} /><button onClick={doSearch} disabled={searching} style={buttonStyle}>{searching ? "Searching…" : "Search"}</button></div>
                    </Field>
                    {imageAttribution && <div style={{ fontSize: 12, color: "#166534" }}>Selected: {imageAttribution.title} · {imageAttribution.source_name}</div>}
                    {!!imageResults.length && <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill,minmax(170px,1fr))", gap: 10 }}>
                        {imageResults.map((item, i) => <button key={`${item.image_url}-${i}`} onClick={() => { setImageUrl(item.image_url); setSavedImageQuery(imageQuery.trim()); setImageData(""); setImageAttribution(item) }} style={{ textAlign: "left", border: imageUrl === item.image_url ? "2px solid #2563eb" : "1px solid #e5e5e5", borderRadius: 9, padding: 8, background: "#fff", cursor: "pointer" }}>
                            <img src={item.thumbnail_url || item.image_url} alt="" style={{ width: "100%", height: 105, objectFit: "cover", borderRadius: 5 }} />
                            <div style={{ fontSize: 11, fontWeight: 700, marginTop: 6 }}>{item.title}</div>
                            <div style={{ fontSize: 10, color: "#777", marginTop: 3 }}>{item.source_name}</div>
                            <div style={{ fontSize: 10, color: "#996515", marginTop: 3 }}>{item.license}</div>
                        </button>)}
                    </div>}
                    {searched && !searching && !imageResults.length && !error && <div style={{ fontSize: 12, color: "#777" }}>No reusable image results found for that search.</div>}
                </>}
                {imageMode === "generate" && <p style={{ margin: 0, color: "#777", fontSize: 12 }}>The image generator will use the blog topic and final headline to make a relevant cover.</p>}
            </Group>

            {error && <div style={{ padding: 12, marginBottom: 16, color: "#b91c1c", background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 8, fontSize: 13 }}>{error}</div>}
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
                <button onClick={() => navigate("/generate")} style={buttonStyle}>Cancel</button>
                <button onClick={save} disabled={imageMode === "upload" && !imageData || imageMode === "web" && !imageUrl} style={{ ...buttonStyle, color: "#fff", background: "#1a1a1a", opacity: imageMode === "upload" && !imageData || imageMode === "web" && !imageUrl ? .5 : 1 }}>Save settings</button>
            </div>
        </div>
    </div>
}
