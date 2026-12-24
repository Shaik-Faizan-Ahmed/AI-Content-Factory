import { useState } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import { useProjectConfig } from "../context/ProjectConfigContext"

const PLATFORMS = [["linkedin", "LinkedIn"], ["instagram", "Instagram"], ["facebook", "Facebook"], ["x", "X"], ["tiktok", "TikTok"]]
const inputStyle = { width: "100%", boxSizing: "border-box", padding: "11px 13px", font: "inherit", fontSize: 13, color: "#1a1a1a", border: "1px solid #e5e5e5", borderRadius: 8, background: "#fff", colorScheme: "light" }

function Field({ title, hint, children }) {
    return <label style={{ display: "grid", gap: 7 }}><strong style={{ fontSize: 13 }}>{title}</strong>{hint && <span style={{ color: "#888", fontSize: 11 }}>{hint}</span>}{children}</label>
}

export default function GenerateSocialPostsSettingsPage() {
    const navigate = useNavigate()
    const { config, updateSocialPostsSettings } = useProjectConfig()
    const initial = config.socialPostsSettings
    const [platforms, setPlatforms] = useState(initial.platforms)
    const [postType, setPostType] = useState(initial.postType)
    const [postCount, setPostCount] = useState(initial.postCount)
    const [length, setLength] = useState(initial.length)
    const [approach, setApproach] = useState(initial.approach)
    const [cta, setCta] = useState(initial.cta)
    const [hashtagMode, setHashtagMode] = useState(initial.hashtagMode)
    const [customHashtags, setCustomHashtags] = useState(initial.customHashtags || "")
    const [visualMode, setVisualMode] = useState(initial.visualMode || "generate")
    const [visualStyle, setVisualStyle] = useState(initial.visualStyle || "editorial")
    const [customInstructions, setCustomInstructions] = useState(initial.customInstructions)
    const [error, setError] = useState("")
    const toggle = key => setPlatforms(current => current.includes(key) ? current.filter(x => x !== key) : [...current, key])
    const save = () => {
        if (!platforms.length) { setError("Choose at least one platform."); return }
        updateSocialPostsSettings({ platforms, postType, postCount: Number(postCount), length, approach, cta, hashtagMode, customHashtags: customHashtags.trim(), visualMode, visualStyle, customInstructions: customInstructions.trim() })
        navigate("/generate")
    }
    return <div style={{ minHeight: "100vh", background: "#fff", color: "#1a1a1a" }}>
        <Navbar /><div style={{ height: 56 }} />
        <main style={{ maxWidth: 800, margin: "0 auto", padding: "38px 24px 60px" }}>
            <div style={{ color: "#999", fontSize: 11, fontWeight: 700, letterSpacing: ".1em", textTransform: "uppercase" }}>FORMAT SETTINGS</div>
            <h1 style={{ fontSize: 32, margin: "8px 0" }}>Social Posts</h1>
            <p style={{ color: "#777", lineHeight: 1.65, margin: "0 0 26px" }}>Choose the destinations and post shape. Nova will adapt each draft to the selected platform using this project’s research and Brand Profile.</p>
            <section style={{ border: "1px solid #e8e8e8", borderRadius: 16, padding: 22, marginBottom: 16 }}>
                <Field title="Platforms" hint="Choose one or more destinations. A separate draft is made for each selected platform.">
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 9 }}>{PLATFORMS.map(([key, label]) => <button key={key} type="button" onClick={() => toggle(key)} style={{ padding: "9px 13px", borderRadius: 999, border: platforms.includes(key) ? "1px solid #1a1a1a" : "1px solid #ddd", background: platforms.includes(key) ? "#1a1a1a" : "#fff", color: platforms.includes(key) ? "#fff" : "#444", cursor: "pointer", fontWeight: 600 }}>{label}</button>)}</div>
                </Field>
            </section>
            <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))", gap: 18, border: "1px solid #e8e8e8", borderRadius: 16, padding: 22, marginBottom: 16 }}>
                <Field title="Post type" hint="Controls the structure Nova generates."><select style={inputStyle} value={postType} onChange={e => setPostType(e.target.value)}><option value="single">Single post</option><option value="carousel">Carousel copy</option><option value="thread">Thread / post series</option><option value="caption">Caption for an image or video</option></select></Field>
                <Field title="Drafts per platform" hint="Nova makes this many distinct angles for each selected destination."><select style={inputStyle} value={postCount} onChange={e => setPostCount(e.target.value)}>{[1,2,3,4,5].map(n => <option key={n} value={n}>{n} {n === 1 ? "draft" : "drafts"} per platform</option>)}</select></Field>
                <Field title="Length"><select style={inputStyle} value={length} onChange={e => setLength(e.target.value)}><option value="short">Short</option><option value="standard">Standard</option><option value="detailed">Detailed</option></select></Field>
                <Field title="Content approach"><select style={inputStyle} value={approach} onChange={e => setApproach(e.target.value)}><option value="explain">Explain an idea</option><option value="key_fact">Lead with a key fact</option><option value="practical_advice">Practical advice</option><option value="discussion">Invite discussion</option><option value="announcement">Announcement</option><option value="summary">Project summary</option></select></Field>
                <Field title="Call to action"><select style={inputStyle} value={cta} onChange={e => setCta(e.target.value)}><option value="none">No CTA</option><option value="read_blog">Read the blog</option><option value="watch_video">Watch the video</option><option value="listen_podcast">Listen to the podcast</option><option value="custom">Use the instruction below</option></select></Field>
                <Field title="Hashtags"><select style={inputStyle} value={hashtagMode} onChange={e => setHashtagMode(e.target.value)}><option value="suggest">Suggest relevant hashtags</option><option value="none">No hashtags</option><option value="custom">Use my hashtags below</option></select></Field>
            </section>
            {hashtagMode === "custom" && <section style={{ border: "1px solid #e8e8e8", borderRadius: 16, padding: 22, marginBottom: 16 }}><Field title="Your hashtags" hint="Separate hashtags with spaces or commas."><input style={inputStyle} value={customHashtags} onChange={e => setCustomHashtags(e.target.value)} placeholder="#YourBrand #Topic" /></Field></section>}
            {postType !== "thread" && postType !== "caption" && <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))", gap: 18, border: "1px solid #e8e8e8", borderRadius: 16, padding: 22, marginBottom: 16 }}>
                <Field title="Visuals" hint="Carousel slides and visual posts are exported as image cards."><select style={inputStyle} value={visualMode} onChange={e => setVisualMode(e.target.value)}><option value="generate">Generate artwork and design the cards</option><option value="design">Designed cards with graphic backgrounds</option><option value="text_only">Text only</option></select></Field>
                <Field title="Visual style"><select style={inputStyle} value={visualStyle} onChange={e => setVisualStyle(e.target.value)}><option value="editorial">Editorial and clean</option><option value="bold">Bold and high contrast</option><option value="cinematic">Cinematic</option><option value="playful">Playful and colorful</option></select></Field>
            </section>}
            <section style={{ border: "1px solid #e8e8e8", borderRadius: 16, padding: 22 }}>
                <Field title="Additional instructions (optional)" hint="For example, provide three carousel slide concepts and keep the voice warm and practical.">
                    <textarea rows={5} style={{ ...inputStyle, resize: "vertical" }} value={customInstructions} onChange={e => setCustomInstructions(e.target.value)} placeholder="Add any details specific to these social drafts…" />
                </Field>
            </section>
            {error && <p style={{ color: "#bf3030", fontSize: 13 }}>{error}</p>}
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 20 }}>
                <button onClick={() => navigate("/generate")} style={{ padding: "11px 18px", border: "1px solid #ddd", borderRadius: 8, background: "#fff", cursor: "pointer" }}>Back</button>
                <button onClick={save} style={{ padding: "11px 20px", border: 0, borderRadius: 8, background: "#1a1a1a", color: "#fff", fontWeight: 700, cursor: "pointer" }}>Save settings</button>
            </div>
        </main>
    </div>
}
