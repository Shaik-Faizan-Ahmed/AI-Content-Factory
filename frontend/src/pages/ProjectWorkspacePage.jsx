import { useState, useEffect, useRef } from "react"
import { useParams, useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import { getProjectState, continueProject, regenerateStage, republishProject, skipPublish, subscribeToProjectEvents } from "../services/projectService"

const STAGES = [
    { key: "research",              label: "Research",          progress: 10  },
    { key: "script",                label: "Script",            progress: 20  },
    { key: "scene_planning",        label: "Scene Planning",    progress: 30  },
    { key: "image_generation",      label: "Image Generation",  progress: 50  },
    { key: "voice_generation",      label: "Voice Generation",  progress: 65  },
    { key: "subtitle_generation",   label: "Subtitles",         progress: 75  },
    { key: "video_assembly",        label: "Video Assembly",    progress: 80  },
    { key: "video_review",          label: "Video Review",      progress: 85  },
    { key: "thumbnail_generation",  label: "Thumbnails",        progress: 90  },
    { key: "seo_generation",        label: "SEO",               progress: 95  },
    { key: "publishing",            label: "Publishing",        progress: 99  },
]

const COMPLETED_SEGMENTS = [
    { key: "research",             label: "Research",    icon: "🔍" },
    { key: "script",               label: "Script",      icon: "📝" },
    { key: "scene_planning",       label: "Scenes",      icon: "🎬" },
    { key: "image_generation",     label: "Images",      icon: "🖼️"  },
    { key: "voice_generation",     label: "Voice",       icon: "🎙️"  },
    { key: "video_review",         label: "Video",       icon: "▶️"  },
    { key: "thumbnail_generation", label: "Thumbnails",  icon: "🖼️"  },
    { key: "seo_generation",       label: "SEO",         icon: "📊" },
    { key: "publishing",           label: "Publishing",  icon: "🚀" },
]

const STATUS_LABEL = {
    queued:               "Queued...",
    researching:          "Researching...",
    writing_script:       "Writing script...",
    planning_scenes:      "Planning scenes...",
    generating_images:    "Generating images...",
    generating_voice:     "Generating voice...",
    generating_subtitles: "Generating subtitles...",
    assembling_video:     "Assembling video...",
    video_ready:          "Video ready",
    generating_thumbnail: "Generating thumbnails...",
    generating_seo:       "Generating SEO...",
    awaiting_publish:     "Ready to publish",
    awaiting_review:      "Waiting for your review...",
    completed:            "Completed",
    failed:               "Failed",
}

function getStageState(stageKey, currentStep, progress) {
    const stage = STAGES.find(s => s.key === stageKey)
    if (!stage) return "pending"
    if (progress >= 100) return "done"
    if (stage.progress < progress) return "done"
    if (currentStep === stageKey) return "active"
    if (stage.progress === progress) return "active"
    return "pending"
}

async function downloadFile(url, filename) {
    try {
        const res = await fetch(url)
        const blob = await res.blob()
        const a = document.createElement("a")
        a.href = URL.createObjectURL(blob)
        a.download = filename
        document.body.appendChild(a)
        a.click()
        a.remove()
        URL.revokeObjectURL(a.href)
    } catch (e) {
        console.error("Download failed", e)
    }
}

export default function ProjectWorkspacePage() {
    const { id } = useParams()
    const navigate = useNavigate()
    const [state, setState] = useState(null)
    const [loading, setLoading] = useState(true)
    const [acting, setActing] = useState(false)
    const [selectedThumbnail, setSelectedThumbnail] = useState(0)
    const [publishPlatforms, setPublishPlatforms] = useState({ youtube: true, instagram: false, tiktok: false, facebook: false })
    const audioRef = useRef(null)
    const eventSourceRef = useRef(null)

    const fetchState = async () => {
        try {
            const data = await getProjectState(id)
            setState(data)
        } catch (e) {
            console.error(e)
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        fetchState()

        eventSourceRef.current = subscribeToProjectEvents(
            id,
            (data) => {
                setState(data)
                setLoading(false)
                if (data.status === "completed" || data.status === "failed") {
                    eventSourceRef.current?.close()
                }
            },
            () => {
                console.error("Project event stream error - browser will retry automatically")
            }
        )

        return () => eventSourceRef.current?.close()
    }, [id])

    const handleContinue = async (stage, platforms) => {
        setActing(true)
        try { await continueProject(id, stage, platforms) } catch (e) { console.error(e) }
        setActing(false)
    }

    const handleRegenerate = async (stage) => {
        setActing(true)
        try { await regenerateStage(id, stage) } catch (e) { console.error(e) }
        setActing(false)
    }

    const handleSkip = async () => {
        setActing(true)
        try { await skipPublish(id) } catch (e) { console.error(e) }
        setActing(false)
        fetchState()
    }

    if (loading) return (
        <Shell>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "calc(100vh - 56px)", color: "#888", fontSize: "16px" }}>
                Loading project...
            </div>
        </Shell>
    )

    if (state?.status === "failed") return (
        <Shell>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "calc(100vh - 56px)", flexDirection: "column", gap: "16px" }}>
                <div style={{ fontSize: "48px" }}>⚠️</div>
                <div style={{ fontSize: "20px", fontWeight: "700", color: "#1a1a1a" }}>Pipeline Failed</div>
                <div style={{ fontSize: "14px", color: "#888" }}>An error occurred during generation.</div>
                <button onClick={() => navigate("/dashboard")} style={{ marginTop: "16px", padding: "12px 24px", background: "#1a1a1a", color: "#fff", border: "none", borderRadius: "10px", fontSize: "14px", fontWeight: "700", cursor: "pointer" }}>Back to Dashboard</button>
            </div>
        </Shell>
    )

    if (state?.status === "completed") {
        return <CompletedProjectView state={state} navigate={navigate} projectId={id} />
    }

    const currentStep = state?.current_step ?? "queued"
    const progress = state?.progress ?? 0
    const isReview = state?.mode === "review"
    const isAwaiting = state?.status === "awaiting_review" || state?.status === "awaiting_publish"

    return (
        <Shell>
            <div style={{ display: "flex", width: "100%", height: "calc(100vh - 56px)" }}>

                <div style={{ width: "30%", minWidth: "300px", height: "100%", overflowY: "auto", boxSizing: "border-box", padding: "28px 24px", borderRight: "1px solid #ececec", display: "flex", flexDirection: "column", gap: "28px" }}>
                    <div>
                        <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999", marginBottom: "6px" }}>Project</div>
                        <div style={{ fontSize: "17px", fontWeight: "700", color: "#1a1a1a", marginBottom: "14px" }}>{state?.topic}</div>
                        <div style={{ background: "#f0f0f0", borderRadius: "999px", height: "6px", overflow: "hidden" }}>
                            <div style={{ height: "100%", width: `${progress}%`, background: "#1a1a1a", borderRadius: "999px", transition: "width 0.6s ease" }} />
                        </div>
                        <div style={{ fontSize: "12px", color: "#999", marginTop: "6px" }}>{progress}%</div>
                    </div>

                    <div>
                        <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999", marginBottom: "12px" }}>Pipeline</div>
                        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
                            {STAGES.map(stage => {
                                const s = getStageState(stage.key, currentStep, progress)
                                return (
                                    <div key={stage.key} style={{ display: "flex", alignItems: "center", gap: "10px", padding: "7px 10px", borderRadius: "8px", background: s === "active" ? "#f0f0f0" : "transparent" }}>
                                        <span style={{ fontSize: "13px", width: "18px", textAlign: "center", flexShrink: 0 }}>
                                            {s === "done" ? "✓" : s === "active" ? "⏳" : "⬜"}
                                        </span>
                                        <span style={{ fontSize: "13px", fontWeight: s === "active" ? "700" : "500", color: s === "pending" ? "#ccc" : "#1a1a1a" }}>
                                            {stage.label}
                                        </span>
                                    </div>
                                )
                            })}
                        </div>
                    </div>

                    <StageControls
                        state={state}
                        currentStep={currentStep}
                        isReview={isReview}
                        isAwaiting={isAwaiting}
                        acting={acting}
                        onContinue={handleContinue}
                        onRegenerate={handleRegenerate}
                        onSkip={handleSkip}
                        publishPlatforms={publishPlatforms}
                        setPublishPlatforms={setPublishPlatforms}
                        audioRef={audioRef}
                    />
                </div>

                <div style={{ flex: 1, height: "100%", overflowY: "auto", boxSizing: "border-box", padding: "32px 40px", background: "#fafafa" }}>
                    <StageOutput
                        state={state}
                        currentStep={currentStep}
                        selectedThumbnail={selectedThumbnail}
                        setSelectedThumbnail={setSelectedThumbnail}
                        audioRef={audioRef}
                    />
                </div>

            </div>
        </Shell>
    )
}

function CompletedProjectView({ state, navigate, projectId }) {
    const [activeSegment, setActiveSegment] = useState("video_review")
    const audioRef = useRef(null)
    const [selectedThumbnail, setSelectedThumbnail] = useState(0)
    const [republishPlatforms, setRepublishPlatforms] = useState({ youtube: true, instagram: false, tiktok: false, facebook: false })
    const [publishing, setPublishing] = useState(false)
    const [publishResult, setPublishResult] = useState(null)

    const handleRepublish = async () => {
        setPublishing(true)
        setPublishResult(null)
        try {
            const platforms = Object.keys(republishPlatforms).filter(k => republishPlatforms[k])
            const result = await republishProject(projectId, platforms)
            setPublishResult({ success: true, data: result })
        } catch (e) {
            setPublishResult({ success: false, error: e?.response?.data?.detail ?? "Publish failed." })
        } finally {
            setPublishing(false)
        }
    }

    return (
        <Shell>
            <div style={{ display: "flex", width: "100%", height: "calc(100vh - 56px)" }}>

                <div style={{ width: "30%", minWidth: "280px", height: "100%", overflowY: "auto", boxSizing: "border-box", padding: "28px 20px", borderRight: "1px solid #ececec", display: "flex", flexDirection: "column", gap: "24px" }}>

                    <div>
                        <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999", marginBottom: "6px" }}>Project</div>
                        <div style={{ fontSize: "16px", fontWeight: "700", color: "#1a1a1a", lineHeight: 1.3, marginBottom: "10px" }}>{state.topic}</div>
                        <span style={{ display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "11.5px", fontWeight: "700", background: "#f0fdf4", color: "#16a34a", border: "1px solid #bbf7d0", padding: "5px 12px", borderRadius: "999px" }}>
                            <span style={{ width: "6px", height: "6px", borderRadius: "50%", background: "#22c55e", flexShrink: 0 }} />
                            Completed
                        </span>
                    </div>

                    <div>
                        <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999", marginBottom: "10px" }}>Contents</div>
                        <div style={{ display: "flex", flexDirection: "column", gap: "2px" }}>
                            {COMPLETED_SEGMENTS.map(seg => {
                                const active = activeSegment === seg.key
                                return (
                                    <button
                                        key={seg.key}
                                        onClick={() => setActiveSegment(seg.key)}
                                        style={{ display: "flex", alignItems: "center", gap: "12px", padding: "10px 12px", borderRadius: "10px", border: "none", cursor: "pointer", textAlign: "left", background: active ? "#1a1a1a" : "transparent", transition: "background 0.15s ease" }}
                                        onMouseEnter={e => { if (!active) e.currentTarget.style.background = "#f5f5f5" }}
                                        onMouseLeave={e => { if (!active) e.currentTarget.style.background = "transparent" }}
                                    >
                                        <span style={{ fontSize: "15px", width: "22px", textAlign: "center", flexShrink: 0 }}>{seg.icon}</span>
                                        <span style={{ fontSize: "13.5px", fontWeight: "600", color: active ? "#fff" : "#1a1a1a" }}>{seg.label}</span>
                                        <span style={{ marginLeft: "auto", fontSize: "11px", color: active ? "rgba(255,255,255,0.5)" : "#22c55e", fontWeight: "700" }}>✓</span>
                                    </button>
                                )
                            })}
                        </div>
                    </div>

                    <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: "8px" }}>
                        {state.video_url && (
                            <button onClick={() => downloadFile(state.video_url, `${state.topic ?? "video"}.mp4`)}
                                style={{ width: "100%", padding: "11px", fontSize: "13px", fontWeight: "700", color: "#1a1a1a", background: "#f3f3f3", border: "none", borderRadius: "10px", cursor: "pointer" }}>
                                ⬇ Download Video
                            </button>
                        )}
                        <button onClick={() => navigate("/generate")} style={{ width: "100%", padding: "11px", fontSize: "13px", fontWeight: "700", color: "#fff", background: "#1a1a1a", border: "none", borderRadius: "10px", cursor: "pointer" }}>
                            + New Project
                        </button>
                        <button onClick={() => navigate("/projects")} style={{ width: "100%", padding: "11px", fontSize: "13px", fontWeight: "700", color: "#1a1a1a", background: "#f3f3f3", border: "none", borderRadius: "10px", cursor: "pointer" }}>
                            All Projects
                        </button>
                    </div>
                </div>

                <div style={{ flex: 1, height: "100%", overflowY: "auto", boxSizing: "border-box", padding: "32px 40px", background: "#fafafa" }}>
                    {activeSegment === "publishing"
                        ? <RepublishPanel
                            state={state}
                            platforms={republishPlatforms}
                            setPlatforms={setRepublishPlatforms}
                            onPublish={handleRepublish}
                            publishing={publishing}
                            result={publishResult}
                          />
                        : <StageOutput
                            state={state}
                            currentStep={activeSegment}
                            selectedThumbnail={selectedThumbnail}
                            setSelectedThumbnail={setSelectedThumbnail}
                            audioRef={audioRef}
                          />
                    }
                </div>

            </div>
        </Shell>
    )
}

function RepublishPanel({ state, platforms, setPlatforms, onPublish, publishing, result }) {
    const seo = state.seo_data ?? {}
    const publishedUrls = state.publish_data?.platforms ?? {}

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>

            <Card>
                <SectionLabel>Video Preview</SectionLabel>
                {state.video_url
                    ? <video controls src={state.video_url} style={{ width: "100%", borderRadius: "10px" }} />
                    : <div style={{ color: "#bbb", fontSize: "14px" }}>No video available.</div>
                }
            </Card>

            <Card>
                <SectionLabel>Publish Details</SectionLabel>
                <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                    {(state.thumbnail_urls ?? [])[0] && (
                        <img src={state.thumbnail_urls[0]} alt="Thumbnail" style={{ width: "100%", borderRadius: "10px" }} />
                    )}
                    <div>
                        <div style={{ fontSize: "11px", fontWeight: "700", color: "#bbb", marginBottom: "4px" }}>TITLE</div>
                        <div style={{ fontSize: "15px", fontWeight: "700", color: "#1a1a1a" }}>{seo.title || "—"}</div>
                    </div>
                    <div>
                        <div style={{ fontSize: "11px", fontWeight: "700", color: "#bbb", marginBottom: "4px" }}>DESCRIPTION</div>
                        <div style={{ fontSize: "13.5px", color: "#555", lineHeight: 1.6 }}>{seo.description || "—"}</div>
                    </div>
                </div>
            </Card>

            <Card>
                <SectionLabel>Select Platforms</SectionLabel>
                <div style={{ display: "flex", flexDirection: "column", gap: "12px", marginBottom: "20px" }}>
                    {["youtube", "instagram", "tiktok", "facebook"].map(p => (
                        <label key={p} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", cursor: "pointer", padding: "12px 14px", background: platforms[p] ? "#f7f7f7" : "#fff", border: `1px solid ${platforms[p] ? "#1a1a1a" : "#e5e5e5"}`, borderRadius: "10px" }}>
                            <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                                <input
                                    type="checkbox"
                                    checked={platforms[p]}
                                    onChange={e => setPlatforms(prev => ({ ...prev, [p]: e.target.checked }))}
                                    style={{ width: "16px", height: "16px", accentColor: "#1a1a1a" }}
                                />
                                <span style={{ fontSize: "14px", fontWeight: "600", color: "#1a1a1a", textTransform: "capitalize" }}>{p}</span>
                            </div>
                            {publishedUrls[p] && (
                                <a href={publishedUrls[p]} target="_blank" rel="noreferrer" style={{ fontSize: "11px", color: "#3b82f6", fontWeight: "700", textDecoration: "none" }}>
                                    Previously published ↗
                                </a>
                            )}
                        </label>
                    ))}
                </div>

                {result && (
                    <div style={{ marginBottom: "14px", padding: "12px 16px", borderRadius: "10px", background: result.success ? "#f0fdf4" : "#fff0f0", border: `1px solid ${result.success ? "#bbf7d0" : "#fca5a5"}` }}>
                        {result.success ? (
                            <div>
                                <div style={{ fontSize: "13px", fontWeight: "700", color: "#16a34a", marginBottom: "6px" }}>Published successfully!</div>
                                {Object.entries(result.data?.platforms ?? {}).map(([platform, url]) => (
                                    <a key={platform} href={url} target="_blank" rel="noreferrer" style={{ display: "block", fontSize: "13px", color: "#3b82f6", textDecoration: "none", fontWeight: "600", textTransform: "capitalize" }}>
                                        {platform}: {url} ↗
                                    </a>
                                ))}
                            </div>
                        ) : (
                            <div style={{ fontSize: "13px", fontWeight: "700", color: "#b91c1c" }}>{result.error}</div>
                        )}
                    </div>
                )}

                <button
                    onClick={onPublish}
                    disabled={publishing || !Object.values(platforms).some(Boolean)}
                    style={{ width: "100%", padding: "14px", fontSize: "14px", fontWeight: "700", color: "#fff", background: "#1a1a1a", border: "none", borderRadius: "10px", cursor: publishing ? "not-allowed" : "pointer", opacity: publishing ? 0.6 : 1 }}
                >
                    {publishing ? "Publishing..." : "Publish Now"}
                </button>
            </Card>

        </div>
    )
}

function Shell({ children }) {
    return (
        <div style={{ fontFamily: "system-ui, -apple-system, sans-serif", margin: 0, padding: 0, background: "#fff" }}>
            <Navbar />
            <div style={{ height: "56px" }} />
            {children}
        </div>
    )
}

function Btn({ label, onClick, secondary, disabled }) {
    return (
        <button onClick={onClick} disabled={disabled} style={{ width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "700", color: secondary ? "#1a1a1a" : "#fff", background: secondary ? "#f3f3f3" : "#1a1a1a", border: "none", borderRadius: "10px", cursor: disabled ? "not-allowed" : "pointer", opacity: disabled ? 0.5 : 1 }}>
            {label}
        </button>
    )
}

function Card({ children }) {
    return <div style={{ background: "#fff", border: "1px solid #ececec", borderRadius: "14px", padding: "28px" }}>{children}</div>
}

function SectionLabel({ children }) {
    return <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999", marginBottom: "14px" }}>{children}</div>
}

function StageControls({ state, currentStep, isReview, isAwaiting, acting, onContinue, onRegenerate, onSkip, publishPlatforms, setPublishPlatforms, audioRef }) {
    const isPubStage = currentStep === "publishing" || state?.status === "awaiting_publish"

    if (isPubStage) {
        return (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999" }}>Platforms</div>
                {["youtube", "instagram", "tiktok", "facebook"].map(p => (
                    <label key={p} style={{ display: "flex", alignItems: "center", gap: "10px", cursor: "pointer", fontSize: "14px", fontWeight: "600", color: "#1a1a1a", textTransform: "capitalize" }}>
                        <input type="checkbox" checked={publishPlatforms[p]} onChange={e => setPublishPlatforms(prev => ({ ...prev, [p]: e.target.checked }))} />
                        {p}
                    </label>
                ))}
                <div style={{ height: "8px" }} />
                <Btn label="Publish Now" onClick={() => onContinue("publishing", Object.keys(publishPlatforms).filter(k => publishPlatforms[k]))} disabled={acting} />
                <Btn label="Schedule" onClick={() => {}} secondary disabled={acting} />
                <button
                    onClick={onSkip}
                    disabled={acting}
                    style={{
                        width: "100%",
                        padding: "12px",
                        fontSize: "13px",
                        fontWeight: "600",
                        color: "#888",
                        background: "transparent",
                        border: "1px dashed #ccc",
                        borderRadius: "10px",
                        cursor: acting ? "not-allowed" : "pointer",
                        opacity: acting ? 0.5 : 1,
                        marginTop: "4px",
                    }}
                >
                    Skip Publishing
                </button>
            </div>
        )
    }

    if (!isReview || !isAwaiting) {
        return (
            <div>
                <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999", marginBottom: "8px" }}>Status</div>
                <div style={{ fontSize: "15px", fontWeight: "600", color: "#1a1a1a" }}>{STATUS_LABEL[state?.status] ?? "Processing..."}</div>
            </div>
        )
    }

    const controls = {
        research:         <><Btn label="Continue" onClick={() => onContinue("research")} disabled={acting} /><Btn label="Regenerate" onClick={() => onRegenerate("research")} secondary disabled={acting} /></>,
        script:           <><Btn label="Continue" onClick={() => onContinue("script")} disabled={acting} /><Btn label="Regenerate" onClick={() => onRegenerate("script")} secondary disabled={acting} /></>,
        scene_planning:   <><Btn label="Continue" onClick={() => onContinue("scene_planning")} disabled={acting} /><Btn label="Regenerate All" onClick={() => onRegenerate("scene_planning")} secondary disabled={acting} /></>,
        image_generation: <><Btn label="Continue" onClick={() => onContinue("image_generation")} disabled={acting} /><Btn label="Regenerate All" onClick={() => onRegenerate("image_generation")} secondary disabled={acting} /></>,
        voice_generation: (
            <>
                <button onClick={() => audioRef.current?.play()} style={{ width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "700", color: "#fff", background: "#1a1a1a", border: "none", borderRadius: "10px", cursor: "pointer" }}>▶ Play</button>
                <button onClick={() => audioRef.current?.pause()} style={{ width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "700", color: "#1a1a1a", background: "#f3f3f3", border: "none", borderRadius: "10px", cursor: "pointer" }}>⏸ Pause</button>
                <Btn label="Continue" onClick={() => onContinue("voice_generation")} disabled={acting} />
                <Btn label="Regenerate" onClick={() => onRegenerate("voice_generation")} secondary disabled={acting} />
            </>
        ),
        video_review: (
            <>
                <Btn label="Continue" onClick={() => onContinue("video_review")} disabled={acting} />
                <Btn label="Regenerate Video" onClick={() => onRegenerate("video_review")} secondary disabled={acting} />
                {state?.video_url && (
                    <button onClick={() => downloadFile(state.video_url, `${state.topic ?? "video"}.mp4`)}
                        style={{ width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "700", color: "#1a1a1a", background: "#f3f3f3", border: "none", borderRadius: "10px", cursor: "pointer" }}>
                        ⬇ Download Video
                    </button>
                )}
            </>
        ),
        thumbnail_generation: <><Btn label="Continue" onClick={() => onContinue("thumbnail_generation")} disabled={acting} /><Btn label="Generate More" onClick={() => onRegenerate("thumbnail_generation")} secondary disabled={acting} /></>,
        seo_generation:       <><Btn label="Continue" onClick={() => onContinue("seo_generation")} disabled={acting} /><Btn label="Regenerate SEO" onClick={() => onRegenerate("seo_generation")} secondary disabled={acting} /></>,
    }

    const content = controls[currentStep]
    if (!content) return null
    return <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>{content}</div>
}

function ImageCarousel({ images, expectedTotal }) {
    const [index, setIndex] = useState(0)
    const total = images.length
    if (total === 0) return <div style={{ color: "#bbb", fontSize: "14px", padding: "20px 0" }}>Generating images... check back in 30 seconds.</div>

    const prev = () => setIndex(i => (i - 1 + total) % total)
    const next = () => setIndex(i => (i + 1) % total)
    const img = images[index]
    const stillGenerating = expectedTotal > 0 && total < expectedTotal

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div style={{ position: "relative", width: "100%", aspectRatio: "16/9", borderRadius: "12px", overflow: "hidden", background: "#eee" }}>
                <img src={img.url} alt={`Scene ${img.scene_number}`} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                <div style={{ position: "absolute", top: "12px", left: "12px", background: "rgba(0,0,0,0.55)", color: "#fff", fontSize: "11px", fontWeight: "700", padding: "4px 10px", borderRadius: "999px" }}>
                    Scene {img.scene_number}
                </div>
                {total > 1 && (
                    <>
                        <button onClick={prev} style={{ position: "absolute", left: "12px", top: "50%", transform: "translateY(-50%)", width: "36px", height: "36px", borderRadius: "50%", background: "rgba(0,0,0,0.45)", color: "#fff", border: "none", fontSize: "16px", cursor: "pointer" }}>‹</button>
                        <button onClick={next} style={{ position: "absolute", right: "12px", top: "50%", transform: "translateY(-50%)", width: "36px", height: "36px", borderRadius: "50%", background: "rgba(0,0,0,0.45)", color: "#fff", border: "none", fontSize: "16px", cursor: "pointer" }}>›</button>
                    </>
                )}
            </div>
            <div style={{ display: "flex", gap: "8px", overflowX: "auto", paddingBottom: "4px" }}>
                {images.map((img, i) => (
                    <div key={i} onClick={() => setIndex(i)} style={{ flexShrink: 0, width: "72px", height: "48px", borderRadius: "6px", overflow: "hidden", border: i === index ? "2px solid #1a1a1a" : "2px solid transparent", cursor: "pointer" }}>
                        <img src={img.url} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                    </div>
                ))}
                {stillGenerating && (
                    <div style={{ flexShrink: 0, width: "72px", height: "48px", borderRadius: "6px", background: "#f0f0f0", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "10px", color: "#bbb" }}>...</div>
                )}
            </div>
            <div style={{ fontSize: "12px", color: "#999", textAlign: "center" }}>
                {total}{expectedTotal > 0 ? ` of ${expectedTotal}` : ""} images generated
            </div>
        </div>
    )
}

function StageOutput({ state, currentStep, selectedThumbnail, setSelectedThumbnail, audioRef }) {
    const empty = <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#ccc", fontSize: "15px" }}>Pipeline starting...</div>
    if (!state) return empty

    if (currentStep === "research" && state.research) return (
        <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
            <Card>
                <SectionLabel>Research</SectionLabel>
                <div style={{ fontSize: "15px", lineHeight: 1.75, color: "#333", whiteSpace: "pre-wrap" }}>{state.research}</div>
            </Card>
            {(state.sources ?? []).length > 0 && (
                <Card>
                    <SectionLabel>Sources</SectionLabel>
                    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                        {state.sources.map((src, i) => (
                            <a
                                key={i}
                                href={src.url}
                                target="_blank"
                                rel="noreferrer"
                                style={{
                                    display: "block",
                                    padding: "12px 14px",
                                    background: "#f7f7f7",
                                    borderRadius: "10px",
                                    textDecoration: "none",
                                    borderLeft: "3px solid #1a1a1a",
                                }}
                            >
                                <div style={{ fontSize: "13.5px", fontWeight: "700", color: "#1a1a1a", marginBottom: "4px" }}>
                                    {src.title || src.url}
                                </div>
                                {src.snippet && (
                                    <div style={{ fontSize: "12.5px", color: "#666", lineHeight: 1.5 }}>
                                        {src.snippet}
                                    </div>
                                )}
                                <div style={{ fontSize: "11px", color: "#3b82f6", marginTop: "4px", wordBreak: "break-all" }}>
                                    {src.url}
                                </div>
                            </a>
                        ))}
                    </div>
                </Card>
            )}
        </div>
    )

    if (currentStep === "script" && state.script) return (
        <Card><SectionLabel>Script</SectionLabel><div style={{ fontSize: "14.5px", lineHeight: 1.75, color: "#333", whiteSpace: "pre-wrap", fontFamily: "monospace" }}>{state.script}</div></Card>
    )

    if (currentStep === "scene_planning") return (
        <Card>
            <SectionLabel>Scene Plan</SectionLabel>
            <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                {(state.scene_plan ?? []).map((scene, i) => (
                    <div key={i} style={{ padding: "16px", background: "#f7f7f7", borderRadius: "10px" }}>
                        <div style={{ fontSize: "11px", fontWeight: "700", color: "#aaa", marginBottom: "6px" }}>SCENE {scene.scene_number}</div>
                        <div style={{ fontSize: "14px", fontWeight: "600", color: "#1a1a1a", marginBottom: "6px", lineHeight: 1.4 }}>{scene.narration}</div>
                        <div style={{ fontSize: "13px", color: "#666", marginBottom: "4px" }}>{scene.visual_description}</div>
                        <div style={{ fontSize: "11px", color: "#bbb" }}>{scene.duration}s</div>
                    </div>
                ))}
            </div>
        </Card>
    )

    if (currentStep === "image_generation") {
        const expectedTotal = (state.scene_plan ?? []).length
        return (
            <Card>
                <SectionLabel>Generated Images</SectionLabel>
                <ImageCarousel images={state.image_urls ?? []} expectedTotal={expectedTotal} />
            </Card>
        )
    }

    if (currentStep === "voice_generation") return (
        <Card>
            <SectionLabel>Voice</SectionLabel>
            {state.audio_url
                ? <audio ref={audioRef} controls src={state.audio_url} style={{ width: "100%", marginTop: "8px" }} />
                : <div style={{ color: "#bbb", fontSize: "14px" }}>Audio not available.</div>
            }
        </Card>
    )

    if (currentStep === "subtitle_generation") return (
        <Card><SectionLabel>Generating Subtitles</SectionLabel><div style={{ color: "#888", fontSize: "14px" }}>Creating subtitle file...</div></Card>
    )

    if (currentStep === "video_assembly") return (
        <Card>
            <SectionLabel>Video Assembly</SectionLabel>
            <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
                {["Combining Images", "Adding Voice", "Burning Subtitles", "Finalizing Video"].map((s, i) => (
                    <div key={i} style={{ display: "flex", alignItems: "center", gap: "12px", fontSize: "15px", color: "#555" }}>
                        <span>⏳</span>{s}
                    </div>
                ))}
            </div>
        </Card>
    )

    if (currentStep === "video_review") return (
        <Card>
            <SectionLabel>Video</SectionLabel>
            {state.video_url
                ? <video controls src={state.video_url} style={{ width: "100%", borderRadius: "10px" }} />
                : <div style={{ color: "#bbb", fontSize: "14px" }}>Video not ready yet...</div>
            }
        </Card>
    )

    if (currentStep === "thumbnail_generation") {
        const thumbs = state.thumbnail_urls ?? []
        return (
            <Card>
                <SectionLabel>Thumbnails</SectionLabel>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "12px" }}>
                    {thumbs.map((url, i) => (
                        <div key={i} onClick={() => setSelectedThumbnail(i)} style={{ borderRadius: "8px", overflow: "hidden", aspectRatio: "16/9", border: selectedThumbnail === i ? "3px solid #1a1a1a" : "3px solid transparent", cursor: "pointer" }}>
                            <img src={url} alt={`Thumbnail ${i + 1}`} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                        </div>
                    ))}
                    {thumbs.length === 0 && <div style={{ color: "#bbb", fontSize: "14px" }}>No thumbnails available.</div>}
                </div>
            </Card>
        )
    }

    if (currentStep === "seo_generation") {
        const seo = state.seo_data ?? {}
        return (
            <div style={{ display: "flex", gap: "24px" }}>
                <div style={{ flex: 1 }}>
                    <Card>
                        <SectionLabel>SEO</SectionLabel>
                        <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
                            {[["Title", seo.title], ["Description", seo.description], ["Tags", Array.isArray(seo.tags) ? seo.tags.join(", ") : seo.tags], ["Category", seo.category], ["Hashtags", Array.isArray(seo.hashtags) ? seo.hashtags.join(" ") : seo.hashtags]].map(([k, v]) => (
                                <div key={k}>
                                    <div style={{ fontSize: "11px", fontWeight: "700", color: "#bbb", marginBottom: "4px" }}>{k.toUpperCase()}</div>
                                    <div style={{ fontSize: "14px", color: v ? "#333" : "#ddd", lineHeight: 1.5 }}>{v || "—"}</div>
                                </div>
                            ))}
                        </div>
                    </Card>
                </div>
                {state.video_url && (
                    <div style={{ width: "340px", flexShrink: 0 }}>
                        <video controls src={state.video_url} style={{ width: "100%", borderRadius: "12px" }} />
                    </div>
                )}
            </div>
        )
    }

    if (currentStep === "publishing" || state?.status === "awaiting_publish") {
        const seo = state.seo_data ?? {}
        return (
            <Card>
                <SectionLabel>Publishing</SectionLabel>
                {state.video_url && <video controls src={state.video_url} style={{ width: "100%", borderRadius: "10px", marginBottom: "16px" }} />}
                {(state.thumbnail_urls ?? [])[0] && <img src={state.thumbnail_urls[0]} alt="Thumbnail" style={{ width: "100%", borderRadius: "10px", marginBottom: "16px" }} />}
                <div style={{ fontSize: "16px", fontWeight: "700", marginBottom: "8px" }}>{seo.title}</div>
                <div style={{ fontSize: "13.5px", color: "#555", lineHeight: 1.5 }}>{seo.description}</div>
            </Card>
        )
    }

    if (state.research) return (
        <Card><SectionLabel>Research</SectionLabel><div style={{ fontSize: "15px", lineHeight: 1.75, color: "#333", whiteSpace: "pre-wrap" }}>{state.research}</div></Card>
    )

    return empty
}
