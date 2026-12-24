import { useState, useEffect } from "react"
import { useNavigate, useSearchParams } from "react-router-dom"
import Navbar from "../components/Navbar"
import { createProject, addFormatToProject, getProject } from "../services/projectService"
import { useProjectConfig } from "../context/ProjectConfigContext"
import { useBrandProfile } from "../context/BrandProfileContext"

const FORMATS = [
    { key: "video",    label: "Video",    sub: "YouTube, TikTok, Reels",         icon: "▶", available: true  },
    { key: "blog",     label: "Blog",     sub: "Articles, Medium, WordPress",    icon: "✍", available: true  },
    { key: "podcast",  label: "Podcast",  sub: "Spotify, RSS, MP3 download",     icon: "🎙", available: true  },
    { key: "social",   label: "Shorts & Reels", sub: "YouTube Shorts, Reels",      icon: "◈", available: true  },
]

const SCRIPT_TYPES = [
    { value: "educational",  label: "Educational"  },
    { value: "documentary",  label: "Documentary"  },
    { value: "storytelling", label: "Storytelling" },
    { value: "news",         label: "News"         },
    { value: "motivational", label: "Motivational" },
    { value: "brainrot",     label: "Brainrot"     },
]

const AI_MODELS = [
    { value: "cloud_ai", label: "Cloud AI (Gemini)" },
    { value: "local_ai", label: "Local AI (Ollama)" },
]

const LANGUAGES = ["English", "Hindi", "Spanish", "French", "German"]

const MODES = [
    { value: "autopilot", label: "Autopilot" },
    { value: "review",    label: "Review Mode" },
]

function Select({ value, onChange, options }) {
    return (
        <div style={{ position: "relative" }}>
            <select
                value={value}
                onChange={e => onChange(e.target.value)}
                style={{
                    width: "100%",
                    appearance: "none",
                    padding: "10px 36px 10px 14px",
                    fontSize: "13px",
                    fontWeight: "500",
                    fontFamily: "inherit",
                    color: "#1a1a1a",
                    background: "#f7f7f7",
                    border: "1px solid #e5e5e5",
                    borderRadius: "8px",
                    cursor: "pointer",
                    outline: "none",
                }}
            >
                {options.map(o => (
                    <option key={o.value} value={o.value}>{o.label}</option>
                ))}
            </select>
            <span style={{
                position: "absolute", right: "12px", top: "50%",
                transform: "translateY(-50%)", pointerEvents: "none",
                fontSize: "10px", color: "#999",
            }}>▼</span>
        </div>
    )
}

export default function GenerateProjectPage() {
    const navigate = useNavigate()
    const [searchParams] = useSearchParams()
    const { config, updateConfig } = useProjectConfig()
    const { profile: brandProfile, loading: brandProfileLoading } = useBrandProfile()

    const addFormatMode = searchParams.get("mode") === "add_format" || config.addFormatMode
    const targetProjectId = searchParams.get("project_id") || config.targetProjectId

    const [generating, setGenerating] = useState(false)
    const [error, setError] = useState("")
    const [existingFormats, setExistingFormats] = useState([])

    useEffect(() => {
        if (brandProfileLoading || config.brandDefaultsApplied) return
        const video = brandProfile.video || {}
        const podcast = brandProfile.podcast || {}
        const blog = brandProfile.blog || {}
        updateConfig({
            brandDefaultsApplied: true,
            ...(video.script_type ? { scriptType: video.script_type } : {}),
            videoSettings: {
                ...config.videoSettings,
                ...(video.visual_style ? { style: video.visual_style } : {}),
                ...(video.voice ? { voice: video.voice } : {}),
            },
            podcastSettings: {
                ...config.podcastSettings,
                hostVoices: [podcast.host_voice_1 || "narrator", podcast.host_voice_2 || "energetic", "male"],
            },
            blogSettings: {
                ...config.blogSettings,
                ...(blog.article_type ? { articleType: blog.article_type } : {}),
            },
        })
    }, [brandProfileLoading, config.brandDefaultsApplied])

    // In add_format mode, fetch the project's existing formats so we can
    // grey out what's already there and pre-select only the new ones.
    // Also persist addFormatMode/targetProjectId/topic into context, since
    // /generate/video has no query string of its own to read this from.
    useEffect(() => {
        if (!addFormatMode || !targetProjectId) return
        updateConfig({ addFormatMode: true, targetProjectId })
        getProject(targetProjectId)
            .then(p => {
                const fmt = p.formats || ["video"]
                setExistingFormats(fmt)
                // Pre-select only formats not already on the project
                const available = FORMATS.filter(f => f.available && !fmt.includes(f.key)).map(f => f.key)
                updateConfig({ topic: p.topic || "", formats: available.length > 0 ? [available[0]] : [] })
            })
            .catch(console.error)
    }, [addFormatMode, targetProjectId])

    const topic           = config.topic
    const selectedFormats = config.formats
    const mode             = config.mode
    const deferPublishing  = config.deferPublishing
    const scriptType       = config.scriptType
    const aiModel          = config.aiModel
    const language          = config.language

    const setTopic           = (v) => updateConfig({ topic: v })
    const setMode             = (v) => updateConfig({ mode: v })
    const setScriptType       = (v) => updateConfig({ scriptType: v })
    const setAiModel          = (v) => updateConfig({ aiModel: v })
    const setLanguage         = (v) => updateConfig({ language: v })

    const toggleFormat = (key) => {
        if (!FORMATS.find(f => f.key === key)?.available) return
        const next = selectedFormats.includes(key)
            ? (selectedFormats.length > 1 ? selectedFormats.filter(f => f !== key) : selectedFormats)
            : [...selectedFormats, key]
        updateConfig({ formats: next })
    }

    const estTime = selectedFormats.length * 4
    const outputs = selectedFormats.length

    const handleGenerate = async () => {
        if (generating) return
        if (!addFormatMode && !topic.trim()) return
        setGenerating(true)
        setError("")
        try {
            if (addFormatMode && targetProjectId) {
                for (const fmt of selectedFormats) {
                    if (fmt === "video") {
                        const vs = config.videoSettings
                        await addFormatToProject(targetProjectId, "video", {
                            defer_publishing: deferPublishing,
                            duration:      vs.duration,
                            voice:         vs.voice,
                            style:         vs.style,
                            subtitles:     vs.subtitles,
                            image_source:  vs.imageSource,
                            aspect_ratio:  vs.aspectRatio,
                            custom_script: vs.customScript || null,
                            video_type:    vs.videoType,
                            brand_profile: brandProfile,
                            include_brand_opening: vs.includeBrandOpening,
                            include_brand_closing: vs.includeBrandClosing,
                        })
                    } else if (fmt === "podcast") {
                        const ps = config.podcastSettings
                        await addFormatToProject(targetProjectId, "podcast", {
                            podcast_settings: {
                                num_hosts:          ps.numHosts,
                                host_voices:        ps.hostVoices.slice(0, ps.numHosts),
                                duration:           ps.duration,
                                conversation_style: ps.conversationStyle,
                                custom_script:      ps.customScript || null,
                                include_brand_opening: ps.includeBrandOpening,
                                include_brand_closing: ps.includeBrandClosing,
                            },
                            brand_profile: brandProfile,
                        })
                    } else if (fmt === "blog") {
                        const bs = config.blogSettings
                        await addFormatToProject(targetProjectId, "blog", { defer_publishing: deferPublishing, blog_settings: toBlogSettingsPayload(bs), brand_profile: brandProfile })
                    } else if (fmt === "social_posts") {
                        await addFormatToProject(targetProjectId, "social_posts", { social_posts_settings: toSocialPostsPayload(config.socialPostsSettings), brand_profile: brandProfile })
                    } else {
                        await addFormatToProject(targetProjectId, fmt, { defer_publishing: deferPublishing, brand_profile: brandProfile })
                    }
                }
                navigate(`/projects/${targetProjectId}/workspace`)
            } else {
                const vs = config.videoSettings
                const ps = config.podcastSettings
                const bs = config.blogSettings
                const payload = {
                    topic,
                    formats: selectedFormats,
                    mode,
                    defer_publishing: deferPublishing,
                    video_type: scriptType,
                    ai_model: aiModel,
                    language: language.toLowerCase(),
                    duration: vs.duration,
                    voice: vs.voice,
                    style: vs.style,
                    subtitles: vs.subtitles,
                    image_source: vs.imageSource,
                    aspect_ratio: vs.aspectRatio,
                    custom_script: vs.customScript || null,
                    brand_profile: brandProfile,
                    include_brand_opening: vs.includeBrandOpening,
                    include_brand_closing: vs.includeBrandClosing,
                    podcast_settings: selectedFormats.includes("podcast") ? {
                        num_hosts:          ps.numHosts,
                        host_voices:        ps.hostVoices.slice(0, ps.numHosts),
                        duration:           ps.duration,
                        conversation_style: ps.conversationStyle,
                        custom_script:      ps.customScript || null,
                        include_brand_opening: ps.includeBrandOpening,
                        include_brand_closing: ps.includeBrandClosing,
                    } : null,
                    blog_settings: selectedFormats.includes("blog") ? toBlogSettingsPayload(bs) : null,
                    social_posts_settings: selectedFormats.includes("social_posts") ? toSocialPostsPayload(config.socialPostsSettings) : null,
                }
                const result = await createProject(payload)
                navigate(`/projects/${result.project_id}/workspace`)
            }
        } catch (err) {
            console.error(err)
            setError(err?.response?.data?.detail ?? "Failed. Is the backend running?")
            setGenerating(false)
        }
    }

    return (
        <div style={{ fontFamily: "system-ui, -apple-system, sans-serif", background: "#fff", minHeight: "100vh", color: "#1a1a1a" }}>
            <Navbar />
            <div style={{ height: "56px" }} />

            <div style={{ display: "flex", height: "calc(100vh - 56px)" }}>

                {/* LEFT PANEL */}
                <div style={{
                    width: "300px",
                    flexShrink: 0,
                    borderRight: "1px solid #ececec",
                    background: "#fafafa",
                    display: "flex",
                    flexDirection: "column",
                    overflowY: "auto",
                }}>

                    <div style={{ flex: 1, padding: "28px 20px 16px 20px", display: "flex", flexDirection: "column", gap: "24px" }}>

                        {/* Topic */}
                        <div>
                            <Label>Topic</Label>
                            {addFormatMode ? (
                                <div style={{ width: "100%", boxSizing: "border-box", padding: "12px 14px", fontSize: "14px", color: topic.trim() ? "#1a1a1a" : "#bbb", background: "#f0f0f0", border: "1px solid #e5e5e5", borderRadius: "8px" }}>
                                    {topic.trim() || "Loading..."}
                                </div>
                            ) : (
                                <textarea
                                    value={topic}
                                    onChange={e => setTopic(e.target.value)}
                                    placeholder="What do you want to create?"
                                    rows={3}
                                    style={{
                                        width: "100%",
                                        boxSizing: "border-box",
                                        padding: "12px 14px",
                                        fontSize: "14px",
                                        fontFamily: "inherit",
                                        color: "#1a1a1a",
                                        background: "#fff",
                                        border: "1px solid #e5e5e5",
                                        borderRadius: "8px",
                                        resize: "vertical",
                                        outline: "none",
                                    }}
                                />
                            )}
                            {addFormatMode && (
                                <p style={{ fontSize: "11px", color: "#999", margin: "6px 0 0 0" }}>
                                    Reused from the existing project — topic can't be changed when adding a format.
                                </p>
                            )}
                        </div>

                        {/* Formats */}
                        <div>
                            <Label>{addFormatMode ? "Add Format" : "Formats"}</Label>
                            <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                                {FORMATS.map(f => {
                                    const alreadyExists = addFormatMode && existingFormats.includes(f.key)
                                    const selected = selectedFormats.includes(f.key)
                                    const disabled = !f.available || alreadyExists
                                    const isVideoConfigured = f.key === "video" && config.videoSettings.configured
                                    const isBlogConfigured = f.key === "blog" && config.blogSettings.configured
                                    const isSocialPostsConfigured = f.key === "social_posts" && config.socialPostsSettings.configured
                                    return (
                                        <div
                                            key={f.key}
                                            onClick={() => !disabled && toggleFormat(f.key)}
                                            style={{
                                                display: "flex",
                                                alignItems: "center",
                                                gap: "12px",
                                                padding: "12px 14px",
                                                borderRadius: "8px",
                                                border: selected ? "1px solid #3b82f6" : "1px solid #e5e5e5",
                                                background: selected ? "rgba(59,130,246,0.06)" : "#fff",
                                                cursor: disabled ? "default" : "pointer",
                                                opacity: disabled ? 0.45 : 1,
                                            }}
                                        >
                                            <div style={{
                                                width: "18px",
                                                height: "18px",
                                                borderRadius: "4px",
                                                border: selected ? "none" : "1px solid #ccc",
                                                background: selected ? "#3b82f6" : "transparent",
                                                display: "flex",
                                                alignItems: "center",
                                                justifyContent: "center",
                                                flexShrink: 0,
                                            }}>
                                                {selected && <span style={{ color: "#fff", fontSize: "10px", fontWeight: "800" }}>✓</span>}
                                            </div>
                                            <div style={{ flex: 1 }}>
                                                <div style={{ fontSize: "13.5px", fontWeight: "600", color: disabled ? "#aaa" : "#1a1a1a" }}>
                                                    {f.label}
                                                </div>
                                                <div style={{ fontSize: "11px", color: "#999", marginTop: "1px" }}>
                                                    {f.sub}
                                                </div>
                                            </div>
                                            {!f.available && (
                                                <span style={{ fontSize: "10px", fontWeight: "700", color: "#bbb", letterSpacing: "0.06em" }}>SOON</span>
                                            )}
                                            {f.available && selected && f.key === "video" && (
                                            <button
                                            onClick={e => { e.stopPropagation(); navigate("/generate/video") }}
                                            style={{
                                            padding: "4px 10px",
                                            fontSize: "11px",
                                            fontWeight: "600",
                                            color: isVideoConfigured ? "#16a34a" : "#1a1a1a",
                                            background: isVideoConfigured ? "rgba(22,163,74,0.08)" : "#f3f3f3",
                                            border: isVideoConfigured ? "1px solid rgba(22,163,74,0.35)" : "1px solid #e5e5e5",
                                            borderRadius: "6px",
                                            cursor: "pointer",
                                            whiteSpace: "nowrap",
                                            }}
                                            >
                                            {isVideoConfigured ? "Configured ✓" : "Configure"}
                                            </button>
                                            )}
                                            {f.available && selected && f.key === "podcast" && (() => {
                                            const isPodcastConfigured = config.podcastSettings.configured
                                            return (
                                                <button
                                                    onClick={e => { e.stopPropagation(); navigate("/generate/podcast") }}
                                                        style={{
                                                            padding: "4px 10px",
                                                            fontSize: "11px",
                                                            fontWeight: "600",
                                                            color: isPodcastConfigured ? "#16a34a" : "#1a1a1a",
                                                            background: isPodcastConfigured ? "rgba(22,163,74,0.08)" : "#f3f3f3",
                                                            border: isPodcastConfigured ? "1px solid rgba(22,163,74,0.35)" : "1px solid #e5e5e5",
                                                            borderRadius: "6px",
                                                            cursor: "pointer",
                                                            whiteSpace: "nowrap",
                                                        }}
                                                    >
                                                        {isPodcastConfigured ? "Configured ✓" : "Configure"}
                                                    </button>
                                                )
                                            })()}
                                            {f.available && selected && f.key === "blog" && (
                                            <button
                                            onClick={e => { e.stopPropagation(); navigate("/generate/blog") }}
                                            style={{
                                            padding: "4px 10px", fontSize: "11px", fontWeight: "600",
                                            color: isBlogConfigured ? "#16a34a" : "#1a1a1a",
                                            background: isBlogConfigured ? "rgba(22,163,74,0.08)" : "#f3f3f3",
                                            border: isBlogConfigured ? "1px solid rgba(22,163,74,0.35)" : "1px solid #e5e5e5",
                                            borderRadius: "6px", cursor: "pointer", whiteSpace: "nowrap",
                                            }}
                                            >{isBlogConfigured ? "Configured ✓" : "Configure"}</button>
                                            )}
                                            {f.available && selected && f.key === "social_posts" && (
                                                <button onClick={e => { e.stopPropagation(); navigate("/generate/social-posts") }} style={{ padding: "4px 10px", fontSize: "11px", fontWeight: "600", color: isSocialPostsConfigured ? "#16a34a" : "#1a1a1a", background: isSocialPostsConfigured ? "rgba(22,163,74,0.08)" : "#f3f3f3", border: isSocialPostsConfigured ? "1px solid rgba(22,163,74,0.35)" : "1px solid #e5e5e5", borderRadius: "6px", cursor: "pointer", whiteSpace: "nowrap" }}>{isSocialPostsConfigured ? "Configured ✓" : "Configure"}</button>
                                            )}
                                        </div>
                                    )
                                })}
                            </div>
                        </div>

                        {/* Shared Settings — frozen/reused in add-format mode, hidden */}
                        {!addFormatMode && (
                            <div>
                                <Label>Shared Settings</Label>
                                <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                                    <Select value={mode} onChange={setMode} options={MODES} />
                                    <Select value={deferPublishing ? "scheduled" : "immediate"} onChange={v => updateConfig({ deferPublishing: v === "scheduled" })} options={[
                                        { value: "immediate", label: "Publish when generation finishes" },
                                        { value: "scheduled", label: "Keep ready to schedule later" },
                                    ]} />
                                    <Select value={scriptType} onChange={setScriptType} options={SCRIPT_TYPES} />
                                    <Select value={aiModel} onChange={setAiModel} options={AI_MODELS} />
                                    <Select value={language} onChange={setLanguage} options={LANGUAGES.map(l => ({ value: l, label: l }))} />
                                </div>
                            </div>
                        )}

                    </div>

                    {/* Sticky footer */}
                    <div style={{ padding: "16px 20px 20px 20px", borderTop: "1px solid #ececec" }}>
                        {error && (
                            <div style={{ marginBottom: "10px", padding: "10px 12px", background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.25)", borderRadius: "8px", fontSize: "12px", color: "#c0392b" }}>
                                {error}
                            </div>
                        )}
                        <button
                            onClick={handleGenerate}
                            disabled={
                                generating ||
                                (!addFormatMode && !topic.trim()) ||
                                (addFormatMode && selectedFormats.length === 0) ||
                                (addFormatMode && selectedFormats.includes("video") && !config.videoSettings.configured) ||
                                (addFormatMode && selectedFormats.includes("podcast") && !config.podcastSettings.configured) ||
                                (addFormatMode && selectedFormats.includes("blog") && !config.blogSettings.configured) ||
                                (addFormatMode && selectedFormats.includes("social_posts") && !config.socialPostsSettings.configured)
                            }
                            style={{
                                width: "100%",
                                padding: "13px",
                                fontSize: "14px",
                                fontWeight: "700",
                                color: "#fff",
                                background: (generating || (!addFormatMode && !topic.trim()) || (addFormatMode && selectedFormats.length === 0)) ? "#ccc" : "#1a1a1a",
                                border: "none",
                                borderRadius: "8px",
                                cursor: (generating || (!addFormatMode && !topic.trim())) ? "not-allowed" : "pointer",
                            }}
                        >
                            {generating ? (addFormatMode ? "Adding..." : "Generating...") : (addFormatMode ? "Add format" : "Generate project")}
                        </button>
                        {addFormatMode && selectedFormats.includes("video") && !config.videoSettings.configured && (
                            <p style={{ fontSize: "11px", color: "#c0392b", margin: "8px 0 0 0" }}>
                                Click "Configure" on Video above before adding it.
                            </p>
                        )}
                        {addFormatMode && selectedFormats.includes("podcast") && !config.podcastSettings.configured && (
                            <p style={{ fontSize: "11px", color: "#c0392b", margin: "8px 0 0 0" }}>
                                Click "Configure" on Podcast above before adding it.
                            </p>
                        )}
                        {addFormatMode && selectedFormats.includes("blog") && !config.blogSettings.configured && (
                            <p style={{ fontSize: "11px", color: "#c0392b", margin: "8px 0 0 0" }}>
                                Click "Configure" on Blog above before adding it.
                            </p>
                        )}
                        {addFormatMode && selectedFormats.includes("social_posts") && !config.socialPostsSettings.configured && (
                            <p style={{ fontSize: "11px", color: "#c0392b", margin: "8px 0 0 0" }}>Click "Configure" on Social Posts above before adding it.</p>
                        )}
                    </div>
                </div>

                {/* RIGHT PANEL — preview */}
                <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", padding: "40px" }}>
                    <div style={{
                        width: "340px",
                        background: "#fff",
                        border: "1px solid #e5e5e5",
                        borderRadius: "14px",
                        overflow: "hidden",
                        boxShadow: "0 8px 24px rgba(0,0,0,0.06)",
                    }}>
                        <div style={{ padding: "20px 20px 16px 20px", borderBottom: "1px solid #ececec" }}>
                            <p style={{ margin: "0 0 16px 0", fontSize: "13px", fontWeight: "600", color: "#888" }}>What you're creating</p>
                            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "20px" }}>
                                <span style={{ fontSize: "13px", color: "#888" }}>📄 Topic</span>
                                <span style={{ fontSize: "13px", color: topic.trim() ? "#1a1a1a" : "#bbb" }}>
                                    {topic.trim() ? (topic.length > 22 ? topic.slice(0, 22) + "..." : topic) : "not set"}
                                </span>
                            </div>
                            <div style={{ display: "flex", gap: "6px", marginBottom: "20px" }}>
                                {selectedFormats.map(f => (
                                    <span key={f} style={{ padding: "4px 10px", fontSize: "11px", fontWeight: "600", background: "#3b82f6", color: "#fff", borderRadius: "999px" }}>
                                        {f.charAt(0).toUpperCase() + f.slice(1)}
                                    </span>
                                ))}
                            </div>
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px" }}>
                                {[
                                    ["Mode", MODES.find(m => m.value === mode)?.label],
                                    ["Script", SCRIPT_TYPES.find(s => s.value === scriptType)?.label],
                                    ["AI", aiModel === "cloud_ai" ? "Cloud" : "Local"],
                                    ["Language", language],
                                ].map(([k, v]) => (
                                    <div key={k}>
                                        <div style={{ fontSize: "10px", fontWeight: "700", color: "#bbb", letterSpacing: "0.08em", marginBottom: "2px" }}>{k.toUpperCase()}</div>
                                        <div style={{ fontSize: "12.5px", fontWeight: "600", color: "#555" }}>{v}</div>
                                    </div>
                                ))}
                            </div>
                        </div>
                        <div style={{ padding: "14px 20px", display: "flex", alignItems: "center", justifyContent: "center", background: "#fafafa" }}>
                            <span style={{ fontSize: "12px", color: "#999" }}>
                                Est. ~{estTime} min · {outputs} {outputs === 1 ? "output" : "outputs"}
                            </span>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    )
}

function Label({ children }) {
    return (
        <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.1em", textTransform: "uppercase", color: "#999", marginBottom: "10px" }}>
            {children}
        </div>
    )
}

function toBlogSettingsPayload(settings) {
    return {
        article_type: settings.articleType,
        suggested_title: settings.suggestedTitle,
        audience: settings.audience,
        tone: settings.tone,
        length: ["short", "standard", "in_depth"][settings.length] || "standard",
        custom_instructions: settings.customInstructions,
        table_of_contents: settings.tableOfContents,
        key_takeaways: settings.keyTakeaways,
        faqs: settings.faqs,
        pros_cons: settings.prosCons,
        callouts: settings.callouts,
        image_mode: settings.imageMode,
        image_data: settings.imageData,
        image_search_queries: settings.imageQueries,
    }
}

function toSocialPostsPayload(settings = {}) {
    return {
        platforms: settings.platforms || ["linkedin"],
        post_type: settings.postType || "single",
        post_count: Number(settings.postCount || 1),
        length: settings.length || "standard",
        approach: settings.approach || "explain",
        cta: settings.cta || "none",
        hashtag_mode: settings.hashtagMode || "suggest",
        custom_hashtags: (settings.customHashtags || "").split(/[\s,]+/).map(x => x.trim()).filter(Boolean),
        visual_mode: settings.visualMode || "generate",
        visual_style: settings.visualStyle || "editorial",
        custom_instructions: settings.customInstructions || "",
    }
}
