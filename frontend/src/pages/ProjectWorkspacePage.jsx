import { useState, useEffect, useRef } from "react"
import { useParams, useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import {
    getProject, getProjectTracks, getTrackState,
    continueTrack, continueProject, regenerateTrackStage, regenerateStage,
    subscribeToTrackEvents, downloadPodcast, saveSocialPosts, downloadSocialPostsAssets,
} from "../services/projectService"

const VIDEO_STAGES = [
    { key: "research",             label: "Research"         },
    { key: "content_intent_graph", label: "Content graph"    },
    { key: "script",               label: "Script"           },
    { key: "scene_planning",       label: "Scene planning"   },
    { key: "image_generation",     label: "Image generation" },
    { key: "voice_generation",     label: "Voice"            },
    { key: "video_assembly",       label: "Video assembly"   },
    { key: "seo_generation",       label: "SEO"              },
]

const BLOG_STAGES = [
    { key: "research",             label: "Research"      },
    { key: "content_intent_graph", label: "Content graph" },
    { key: "blog_content",         label: "Blog content"  },
    { key: "blog_seo",             label: "SEO"            },
    { key: "blog_images",          label: "Images"         },
    { key: "blog_publishing",      label: "Publishing"     },
]

const SOCIAL_STAGES = [
    { key: "research",                     label: "Research"        },
    { key: "content_intent_graph",         label: "Content graph"   },
    { key: "social_script",                label: "Script"          },
    { key: "social_scene_planning",        label: "Scene planning"  },
    { key: "social_image_generation",      label: "Image generation"},
    { key: "social_voice_generation",      label: "Voice"           },
    { key: "social_video_assembly",        label: "Video assembly"  },
    { key: "social_seo_generation",        label: "SEO"             },
]

const SOCIAL_POSTS_STAGES = [
    { key: "research", label: "Research" },
    { key: "content_intent_graph", label: "Content plan" },
    { key: "social_posts_content", label: "Writing social drafts" },
    { key: "social_posts_visuals", label: "Designing post visuals" },
]

const PODCAST_STAGES = [
    { key: "research",             label: "Research"      },
    { key: "content_intent_graph", label: "Content graph" },
    { key: "podcast_script",       label: "Script"        },
    { key: "podcast_voice",        label: "Voice synthesis" },
    { key: "podcast_publishing",   label: "Publishing"    },
]

// One badge color per podcast host. Script turns carry host numbers 1-3
// (older scripts used "A"/"B", which still maps to the same slots).
const HOST_BADGE = [
    { bg: "rgb(12,12,12)", fg: "#fff" },
    { bg: "#e5e5e5",       fg: "#555" },
    { bg: "#3b82f6",       fg: "#fff" },
]

function hostBadge(host) {
    let idx = Number(host) - 1
    if (Number.isNaN(idx) && typeof host === "string" && /^[A-C]$/i.test(host)) {
        idx = host.toUpperCase().charCodeAt(0) - 65
    }
    if (!Number.isInteger(idx) || idx < 0) idx = 0
    return HOST_BADGE[idx % HOST_BADGE.length]
}

function stageStatus(stageKey, currentStep, stagesArr) {
    const idx = stagesArr.findIndex(s => s.key === stageKey)
    const curIdx = stagesArr.findIndex(s => s.key === currentStep)
    if (idx < curIdx) return "done"
    if (idx === curIdx) return "active"
    return "pending"
}

function isReadyToPublish(t) {
    return t.status === "completed" || t.status === "published" || t.status === "awaiting_publish"
}

function isAllDone(tracks) {
    return tracks.length > 0 && tracks.every(isReadyToPublish)
}

function getMoment(tracks) {
    if (tracks.length === 0) return 1
    const allDone = isAllDone(tracks)
    const allPublished = tracks.length > 0 && tracks.every(t => t.status === "published")
    if (allPublished) return 3
    if (allDone) return 2
    return 1
}

export default function ProjectWorkspacePage() {
    const { id } = useParams()
    const navigate = useNavigate()

    const [project, setProject] = useState(null)
    const [tracks, setTracks] = useState([])
    const [activeFormat, setActiveFormat] = useState(null)
    const [trackState, setTrackState] = useState(null)
    const [loading, setLoading] = useState(true)
    const [publishPlatforms, setPublishPlatforms] = useState({ youtube: true, wordpress: true })
    const [publishResult, setPublishResult] = useState(null)
    const [publishing, setPublishing] = useState(false)
    const [regenerating, setRegenerating] = useState(false)

    const esRefs = useRef({})
    const [publishedLinks, setPublishedLinks] = useState([])

    const loadTracks = async () => {
        try {
            const [proj, trkData] = await Promise.all([
                getProject(id),
                getProjectTracks(id),
            ])
            const trks = trkData.tracks ?? trkData
            setProject(proj)
            setTracks(trks)
            if (!activeFormat && trks.length > 0) {
                setActiveFormat(trks[0].format)
            }
            return trks
        } catch (e) {
            console.error(e)
        } finally {
            setLoading(false)
        }
    }

    const loadTrackState = async (format) => {
        try {
            const state = await getTrackState(id, format)
            setTrackState(state)
        } catch (e) {
            console.error(e)
        }
    }

    useEffect(() => {
        loadTracks()
        return () => Object.values(esRefs.current).forEach(es => es?.close())
    }, [id])

    // While no track exists yet (the shared research + Content Intent Graph
    // stage runs before ANY FormatTrack row is created), there's nothing
    // for the per-track SSE subscription below to attach to — activeFormat
    // stays null and the page would otherwise sit blank forever, never
    // re-checking. Poll the track list itself until at least one appears.
    useEffect(() => {
        if (tracks.length > 0) return
        const interval = setInterval(loadTracks, 3000)
        return () => clearInterval(interval)
    }, [tracks.length, id])

    useEffect(() => {
        if (!activeFormat) return
        loadTrackState(activeFormat)

        if (esRefs.current[activeFormat]) {
            esRefs.current[activeFormat].close()
        }
        const es = subscribeToTrackEvents(
            id, activeFormat,
            (data) => {
                setTrackState(data)
                loadTracks()
                if (data.status === "completed" || data.status === "failed") {
                    es.close()
                    delete esRefs.current[activeFormat]
                }
            },
            () => {}
        )
        esRefs.current[activeFormat] = es
        return () => { es.close(); delete esRefs.current[activeFormat] }
    }, [activeFormat, id])

    const handlePublish = async () => {
        setPublishing(true)
        setPublishResult(null)
        try {
            const platforms = Object.keys(publishPlatforms).filter(k => publishPlatforms[k])
            const pending = tracks.filter(t => t.status === "awaiting_publish")

            if (pending.length === 0) {
                setPublishResult({ success: false, error: "Nothing is waiting to be published right now." })
                return
            }

            await Promise.all(pending.map(t => {
                if (t.format === "video") return continueProject(id, "publishing", platforms)
                return continueTrack(id, t.format, `${t.format}_publishing`)
            }))

            setPublishResult({ success: true })
            // Publishing happens async in the pipeline worker — poll a few times
            // so the UI catches the status flip to "completed"/"published"
            // without the person needing to refresh.
            for (let i = 0; i < 5; i++) {
                await new Promise(r => setTimeout(r, 2000))
                await loadTracks()
            }
        } catch (e) {
            setPublishResult({ success: false, error: e?.response?.data?.detail ?? "Publish failed." })
        } finally {
            setPublishing(false)
        }
    }

    const handleRegenerate = async (format, stage) => {
        if (!stage) return
        setRegenerating(true)
        try {
            // /tracks/{format}/regenerate only implements "blog" on the
            // backend — video still uses the older format-less endpoint.
            if (format === "video") {
                await regenerateStage(id, stage)
            } else {
                await regenerateTrackStage(id, format, stage)
            }
            await loadTracks()
        } catch (e) {
            console.error(e)
        } finally {
            setRegenerating(false)
        }
    }

    const handleGenerateSocialVisuals = async () => {
        setRegenerating(true)
        try {
            await regenerateTrackStage(id, "social_posts", "social_posts_visuals")
            for (let attempt = 0; attempt < 180; attempt++) {
                await new Promise(resolve => setTimeout(resolve, 2000))
                const next = await getTrackState(id, "social_posts")
                setTrackState(next)
                await loadTracks()
                if (next.status === "completed") return
                if (next.status === "stage_failed" || next.status === "failed") throw new Error(next.last_error?.message || "Visual generation failed.")
            }
            throw new Error("Visual generation is still running. Refresh the project in a moment.")
        } catch (error) {
            console.error("Social post visual generation failed", error)
            setTrackState(current => ({ ...current, last_error: { message: error?.response?.data?.detail || error.message || "Could not generate the visual cards." } }))
        } finally {
            setRegenerating(false)
        }
    }

    // Every hook must run on every render, regardless of loading/empty
    // state — so `moment` and the Moment-3 published-links fetch live here,
    // above the early returns below, not after them. getMoment() already
    // handles an empty tracks array safely (returns 1).
    const moment = getMoment(tracks)

    useEffect(() => {
        if (moment !== 3) return
        (async () => {
            const states = await Promise.all(
                tracks.map(t => getTrackState(id, t.format).catch(() => null))
            )
            const links = []
            states.forEach((s, i) => {
                const format = tracks[i]?.format ?? ""
                const platforms = s?.publish_data?.platforms ?? {}
                Object.entries(platforms).forEach(([platform, url]) => {
                    // "download" is a local MP3 path (podcast), not a link to open.
                    if (url && platform !== "download") links.push({ platform, url, format })
                })
            })
            setPublishedLinks(links)
        })()
    }, [moment, tracks.length, id])

    if (loading) return (
        <Shell>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "calc(100vh - 56px)", color: "#999", fontSize: "14px" }}>
                Loading workspace...
            </div>
        </Shell>
    )

    if (tracks.length === 0) return (
        <Shell>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "calc(100vh - 56px)", gap: "14px" }}>
                <span style={{ fontSize: "20px", animation: "spin 1.5s linear infinite", display: "inline-block", color: "#3b82f6" }}>◌</span>
                <div style={{ fontSize: "14px", fontWeight: "600", color: "#555" }}>Setting up your project…</div>
                <div style={{ fontSize: "12.5px", color: "#999", maxWidth: "320px", textAlign: "center" }}>
                    Running shared research and content analysis before your format tracks start — this can take a couple of minutes.
                </div>
            </div>
            <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
        </Shell>
    )

    const activeTrack = tracks.find(t => t.format === activeFormat)
    const stages = activeFormat === "blog" ? BLOG_STAGES
        : activeFormat === "social" ? SOCIAL_STAGES
        : activeFormat === "social_posts" ? SOCIAL_POSTS_STAGES
        : activeFormat === "podcast" ? PODCAST_STAGES
        : VIDEO_STAGES
    return (
        <Shell>
            <div style={{ display: "flex", height: "calc(100vh - 56px)" }}>

                {/* LEFT SIDEBAR */}
                <div style={{
                    width: "220px",
                    flexShrink: 0,
                    borderRight: "1px solid #ececec",
                    background: "#fafafa",
                    display: "flex",
                    flexDirection: "column",
                    padding: "24px 16px",
                    gap: "20px",
                }}>

                    {/* Project title */}
                    <div>
                        <div style={{ fontSize: "15px", fontWeight: "700", color: "#1a1a1a", lineHeight: 1.3, marginBottom: "4px" }}>
                            {project?.topic}
                        </div>
                    </div>

                    {/* Format tracks */}
                    <div>
                        <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.1em", textTransform: "uppercase", color: "#999", marginBottom: "10px" }}>
                            Format Tracks
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
                            {tracks.map(track => {
                                const active = track.format === activeFormat
                                const done = track.status === "completed" || track.status === "published"
                                const stageFailed = track.status === "stage_failed"
                                const inProgress = !done && !stageFailed && track.status !== "queued" && track.status !== "failed"
                                return (
                                    <div
                                        key={track.format}
                                        onClick={() => setActiveFormat(track.format)}
                                        style={{
                                            padding: "10px 12px",
                                            borderRadius: "8px",
                                            background: active ? "#fff" : "transparent",
                                            border: active ? (stageFailed ? "1px solid rgba(239,68,68,0.4)" : "1px solid #e5e5e5") : "1px solid transparent",
                                            boxShadow: active ? "0 1px 3px rgba(0,0,0,0.04)" : "none",
                                            cursor: "pointer",
                                        }}
                                    >
                                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: done || inProgress || stageFailed ? "6px" : "0" }}>
                                            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                                                {active && <span style={{ color: stageFailed ? "#ef4444" : "#3b82f6", fontSize: "10px" }}>▶</span>}
                                                <span style={{ fontSize: "13.5px", fontWeight: "600", color: active ? "#1a1a1a" : "#777" }}>
                                                    {track.format === "social_posts" ? "Social Posts" : track.format === "social" ? "Shorts & Reels" : track.format.charAt(0).toUpperCase() + track.format.slice(1)}
                                                </span>
                                            </div>
                                            {done && (
                                                <span style={{ fontSize: "11px", fontWeight: "700", color: "#22c55e" }}>Done</span>
                                            )}
                                            {stageFailed && (
                                                <span style={{ fontSize: "11px", fontWeight: "700", color: "#ef4444" }}>Failed</span>
                                            )}
                                        </div>
                                        {inProgress && !done && (
                                            <>
                                                <div style={{ background: "#eaeaea", borderRadius: "999px", height: "3px", overflow: "hidden", marginBottom: "4px" }}>
                                                    <div style={{ height: "100%", width: `${track.progress ?? 0}%`, background: "#3b82f6", borderRadius: "999px", transition: "width 0.5s ease" }} />
                                                </div>
                                                <div style={{ fontSize: "10.5px", color: "#999" }}>
                                                    {track.current_step?.replace(/_/g, " ") ?? "Processing..."}
                                                </div>
                                            </>
                                        )}
                                        {stageFailed && (
                                            <div style={{ fontSize: "10.5px", color: "#ef4444" }}>
                                                Stuck at {track.current_step?.replace(/_/g, " ") ?? "unknown stage"}
                                            </div>
                                        )}
                                        {done && (
                                            <div style={{ background: "rgba(34,197,94,0.2)", borderRadius: "999px", height: "3px" }}>
                                                <div style={{ height: "100%", width: "100%", background: "#22c55e", borderRadius: "999px" }} />
                                            </div>
                                        )}
                                    </div>
                                )
                            })}
                        </div>
                    </div>

                    {/* Moment 2 — Publish panel */}
                    {moment === 2 && (
                        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                            <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.1em", textTransform: "uppercase", color: "#999", marginBottom: "2px" }}>
                                Publish
                            </div>

                            {/* Podcast track — download button, no platform checkbox */}
                            {tracks.some(t => t.format === "podcast" && isReadyToPublish(t)) && (
                                <button
                                    onClick={() => downloadPodcast(id).catch(e => console.error("Podcast download failed", e))}
                                    style={{
                                        display: "block",
                                        width: "100%",
                                        padding: "11px",
                                        fontSize: "13px",
                                        fontWeight: "700",
                                        color: "#1a1a1a",
                                        background: "#f3f3f3",
                                        border: "1px solid #e5e5e5",
                                        borderRadius: "8px",
                                        textAlign: "center",
                                        boxSizing: "border-box",
                                        cursor: "pointer",
                                    }}
                                >
                                    ⬇ Download Podcast MP3
                                </button>
                            )}

                            {/* Video / blog platform checkboxes */}
                            {(tracks.some(t => (t.format === "video" || t.format === "blog" || t.format === "social") && isReadyToPublish(t))
                                || tracks.some(t => t.format === "podcast" && t.status === "awaiting_publish")) && (
                                <>
                                    {tracks.some(t => (t.format === "video" || t.format === "blog" || t.format === "social") && isReadyToPublish(t)) && [
                                        { key: "youtube",   label: "YouTube",   hint: "video + shorts" },
                                        { key: "wordpress", label: "WordPress", hint: "blog"  },
                                    ].map(p => (
                                        <label key={p.key} style={{ display: "flex", alignItems: "center", gap: "8px", cursor: "pointer" }}>
                                            <input
                                                type="checkbox"
                                                checked={!!publishPlatforms[p.key]}
                                                onChange={e => setPublishPlatforms(prev => ({ ...prev, [p.key]: e.target.checked }))}
                                                style={{ accentColor: "#3b82f6", width: "14px", height: "14px" }}
                                            />
                                            <span style={{ fontSize: "13px", fontWeight: "500", color: "#444" }}>{p.label}</span>
                                            {p.hint && <span style={{ fontSize: "10px", color: "#aaa" }}>({p.hint})</span>}
                                        </label>
                                    ))}
                                    <div style={{ height: "4px" }} />
                                    <button
                                        onClick={handlePublish}
                                        disabled={publishing}
                                        style={{ width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "700", color: "#fff", background: "#1a1a1a", border: "none", borderRadius: "8px", cursor: publishing ? "not-allowed" : "pointer", opacity: publishing ? 0.6 : 1 }}
                                    >
                                        {publishing ? "Publishing..." : "Publish now"}
                                    </button>
                                    <button
                                        onClick={() => navigate(`/calendar?project_id=${id}`)}
                                        style={{ width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "600", color: "#1a1a1a", background: "#f7f7f7", border: "1px solid #ececec", borderRadius: "8px", cursor: "pointer" }}
                                    >
                                        Schedule
                                    </button>
                                </>
                            )}
                        </div>
                    )}

                    {/* Moment 3 — Published links */}
                    {moment === 3 && (
                        <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                            <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.1em", textTransform: "uppercase", color: "#999", marginBottom: "2px" }}>
                                Published
                            </div>
                            {publishedLinks.map(({ platform, url, format }) => (
                                <a
                                    key={`${format}-${platform}`}
                                    href={url}
                                    target="_blank"
                                    rel="noreferrer"
                                    style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "13px", color: "#3b82f6", textDecoration: "none" }}
                                >
                                    <span>{platform === "youtube" ? "▶" : platform === "wordpress" ? "✍" : "↗"}</span>
                                    <span style={{ textTransform: "capitalize" }}>{platform}{format === "social" ? " (Shorts)" : ""} ↗</span>
                                </a>
                            ))}
                            {publishedLinks.length === 0 && !tracks.some(t => t.format === "podcast") && (
                                <div style={{ fontSize: "12px", color: "#bbb" }}>No platform was connected, so nothing was actually posted.</div>
                            )}
                        </div>
                    )}

                    {/* Bottom actions */}
                    <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: "8px" }}>
                        {moment >= 2 && (
                            <button
                                onClick={() => navigate(`/projects/${id}`)}
                                style={{ width: "100%", padding: "10px 14px", fontSize: "12.5px", fontWeight: "600", color: "#555", background: "#f3f3f3", border: "1px solid #e5e5e5", borderRadius: "8px", cursor: "pointer", display: "flex", alignItems: "center", gap: "8px", justifyContent: "center" }}
                            >
                                ⊞ View project
                            </button>
                        )}
                        <button
                            onClick={() => navigate(`/generate?project_id=${id}&mode=add_format`)}
                            style={{ width: "100%", padding: "10px 14px", fontSize: "12.5px", fontWeight: "600", color: "#999", background: "transparent", border: "1px dashed #d5d5d5", borderRadius: "8px", cursor: "pointer" }}
                        >
                            + Add format
                        </button>
                    </div>
                </div>

                {/* MAIN PANEL */}
                <div style={{ flex: 1, overflowY: "auto", padding: "28px 36px", background: "#fff" }}>

                    {/* Moment 1 — Generating */}
                    {moment === 1 && activeTrack && (
                        <div>
                            <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.1em", textTransform: "uppercase", color: "#999", marginBottom: "20px" }}>
                                {(activeFormat === "social_posts" ? "SOCIAL POSTS" : activeFormat === "social" ? "SHORTS & REELS" : activeFormat?.toUpperCase())} TRACK · {activeTrack.current_step?.replace(/_/g, " ").toUpperCase() ?? "QUEUED"}
                            </div>

                            {activeTrack.status === "stage_failed" && (
                                <div style={{ marginBottom: "20px", padding: "14px 16px", borderRadius: "10px", background: "rgba(239,68,68,0.06)", border: "1px solid rgba(239,68,68,0.25)" }}>
                                    <div style={{ fontSize: "13px", fontWeight: "700", color: "#c0392b", marginBottom: "4px" }}>
                                        Stopped at {activeTrack.current_step?.replace(/_/g, " ")}
                                    </div>
                                    {trackState?.last_error?.message && (
                                        <div style={{ fontSize: "12px", color: "#a33", marginBottom: "10px", fontFamily: "monospace" }}>
                                            {trackState.last_error.message}
                                        </div>
                                    )}
                                    <button
                                        onClick={() => handleRegenerate(activeFormat, activeTrack.current_step)}
                                        disabled={regenerating}
                                        style={{ padding: "8px 16px", fontSize: "12.5px", fontWeight: "700", color: "#fff", background: regenerating ? "#e08585" : "#c0392b", border: "none", borderRadius: "8px", cursor: regenerating ? "not-allowed" : "pointer" }}
                                    >
                                        {regenerating ? "Regenerating..." : "Regenerate this stage"}
                                    </button>
                                </div>
                            )}

                            <div style={{ display: "flex", flexDirection: "column" }}>
                                {stages.map((stage, i) => {
                                    const ss = stageStatus(stage.key, activeTrack.current_step, stages)
                                    const isImg = stage.key === "image_generation"
                                    return (
                                        <div key={stage.key} style={{ display: "flex", alignItems: "center", padding: "12px 0", borderBottom: i < stages.length - 1 ? "1px solid #f0f0f0" : "none" }}>
                                            <div style={{ width: "20px", marginRight: "14px", flexShrink: 0, textAlign: "center" }}>
                                                {ss === "done" && <span style={{ color: "#22c55e", fontSize: "12px" }}>✓</span>}
                                                {ss === "active" && <span style={{ color: "#3b82f6", fontSize: "14px", animation: "spin 1.5s linear infinite", display: "inline-block" }}>◌</span>}
                                                {ss === "pending" && <span style={{ color: "#ddd", fontSize: "12px" }}>—</span>}
                                            </div>
                                            <span style={{
                                                fontSize: "14px",
                                                fontWeight: ss === "active" ? "600" : "400",
                                                color: ss === "done" ? "#999"
                                                    : ss === "active" ? "#1a1a1a"
                                                    : "#ccc",
                                            }}>
                                                {stage.label}
                                            </span>
                                            {ss === "active" && isImg && trackState?.image_urls?.length > 0 && (
                                                <span style={{ marginLeft: "auto", fontSize: "12px", fontWeight: "700", color: "#3b82f6" }}>
                                                    {trackState.image_urls.length}/{(trackState.scene_plan ?? []).length || "?"}
                                                </span>
                                            )}
                                        </div>
                                    )
                                })}
                            </div>

                            {/* Stage output preview */}
                            {trackState && (
                                <div style={{ marginTop: "28px" }}>
                                    <TrackOutput state={trackState} format={activeFormat} projectId={id} visualGenerating={regenerating} onGenerateSocialVisuals={handleGenerateSocialVisuals} onSocialPostsSave={async posts => { await saveSocialPosts(id, posts); setTrackState(current => ({ ...current, posts })) }} />
                                </div>
                            )}
                        </div>
                    )}

                    {/* Moment 2 — Ready to publish */}
                    {moment === 2 && (
                        <div>
                            {/* Format tabs */}
                            <div style={{ display: "flex", gap: "8px", marginBottom: "24px" }}>
                                {tracks.map(t => (
                                    <button
                                        key={t.format}
                                        onClick={() => setActiveFormat(t.format)}
                                        style={{
                                            padding: "8px 18px",
                                            fontSize: "13px",
                                            fontWeight: "600",
                                            borderRadius: "8px",
                                            border: "none",
                                            cursor: "pointer",
                                            background: activeFormat === t.format ? "#1a1a1a" : "#f3f3f3",
                                            color: activeFormat === t.format ? "#fff" : "#777",
                                        }}
                                    >
                                        {t.format.charAt(0).toUpperCase() + t.format.slice(1)}
                                    </button>
                                ))}
                            </div>
                            {trackState && <TrackOutput state={trackState} format={activeFormat} projectId={id} visualGenerating={regenerating} onGenerateSocialVisuals={handleGenerateSocialVisuals} onSocialPostsSave={async posts => { await saveSocialPosts(id, posts); setTrackState(current => ({ ...current, posts })) }} />}
                            {publishResult && (
                                <div style={{ marginTop: "16px", padding: "14px 16px", borderRadius: "10px", background: publishResult.success ? "rgba(34,197,94,0.08)" : "rgba(239,68,68,0.08)", border: `1px solid ${publishResult.success ? "rgba(34,197,94,0.3)" : "rgba(239,68,68,0.3)"}` }}>
                                    <span style={{ fontSize: "13px", fontWeight: "600", color: publishResult.success ? "#16a34a" : "#c0392b" }}>
                                        {publishResult.success ? "Published successfully!" : publishResult.error}
                                    </span>
                                </div>
                            )}
                        </div>
                    )}

                    {/* Moment 3 — Published */}
                    {moment === 3 && (
                        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", height: "100%", gap: "16px", textAlign: "center" }}>
                            <div style={{ width: "56px", height: "56px", borderRadius: "50%", background: "rgba(34,197,94,0.12)", border: "2px solid #22c55e", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "22px", color: "#22c55e" }}>✓</div>
                            <div>
                                <div style={{ fontSize: "20px", fontWeight: "700", color: "#1a1a1a", marginBottom: "8px" }}>Published successfully</div>
                                <div style={{ fontSize: "13px", color: "#999" }}>
                                    {[
                                        tracks.some(t => t.format === "video") && "Video on YouTube",
                                        tracks.some(t => t.format === "social") && "Shorts on YouTube",
                                        tracks.some(t => t.format === "blog") && "Blog on WordPress",
                                        tracks.some(t => t.format === "podcast") && "Podcast MP3 ready",
                                    ].filter(Boolean).join(" · ")}
                                </div>
                            </div>
                            <button
                                onClick={() => navigate(`/projects/${id}`)}
                                style={{ marginTop: "8px", padding: "12px 28px", fontSize: "14px", fontWeight: "700", color: "#fff", background: "#1a1a1a", border: "none", borderRadius: "8px", cursor: "pointer" }}
                            >
                                View project →
                            </button>
                        </div>
                    )}
                </div>
            </div>

            <style>{`
                @keyframes spin { to { transform: rotate(360deg); } }
            `}</style>
        </Shell>
    )
}

function TrackOutput({ state, format, projectId, visualGenerating, onSocialPostsSave, onGenerateSocialVisuals }) {
    const [editing, setEditing] = useState(null)
    const [draftPosts, setDraftPosts] = useState([])
    const [saveError, setSaveError] = useState("")
    useEffect(() => { setDraftPosts(Array.isArray(state?.posts) ? state.posts : []); setEditing(null) }, [state?.posts])
    if (!state) return null

    if (format === "social_posts") {
        const posts = Array.isArray(state.posts) ? state.posts : []
        const sourceById = Object.fromEntries((state.sources || []).filter(s => s && (s.id || s.source_id)).map(s => [s.id || s.source_id, s]))
        const visualMode = state.settings?.visual_mode || "generate"
        const visualsPending = visualMode !== "text_only" && posts.some(post => (post.slides?.length && post.slides.some(slide => !slide.image_url)) || (["single", "post"].includes(post.format) && !post.image_url))
        if (posts.length) return <div style={{ display: "grid", gap: 16 }}>
            <div style={{ color: "#777", fontSize: 12 }}>Drafts generated from this project’s research and shared content plan. Review and edit before posting.</div>
            {draftPosts.map((post, index) => {
                const copy = [post.title, post.caption, ...(post.thread_posts || []), ...(post.slides || []).flatMap(s => [s.heading, s.body]), ...(post.hashtags || []).join(" ")].filter(Boolean).join("\n\n")
                return <article key={index} style={{ border: "1px solid #e8e8e8", borderRadius: 12, padding: 18, background: "#fff" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center", marginBottom: 12 }}>
                        <div style={{ fontSize: 11, fontWeight: 700, color: "#888", textTransform: "uppercase", letterSpacing: ".08em" }}>{post.platform} · {post.format}</div>
                        <div style={{ display: "flex", gap: 8 }}>
                            <button onClick={() => navigator.clipboard?.writeText(copy)} style={{ border: "1px solid #ddd", borderRadius: 7, background: "#fff", padding: "7px 11px", cursor: "pointer", fontWeight: 600 }}>Copy draft</button>
                            <button onClick={() => { setEditing(editing === index ? null : index); setSaveError("") }} style={{ border: "1px solid #ddd", borderRadius: 7, background: "#fff", padding: "7px 11px", cursor: "pointer", fontWeight: 600 }}>{editing === index ? "Close editor" : "Edit"}</button>
                        </div>
                    </div>
                    {editing === index && <div style={{ display: "grid", gap: 9, marginBottom: 14 }}>
                        <label style={{ display: "grid", gap: 4, fontSize: 11, color: "#888" }}>Caption<textarea value={post.caption || ""} onChange={e => setDraftPosts(current => current.map((item, i) => i === index ? { ...item, caption: e.target.value } : item))} rows={4} style={{ padding: 10, border: "1px solid #ddd", borderRadius: 7, font: "inherit", resize: "vertical" }} /></label>
                        {(post.slides || []).map((slide, slideIndex) => <div key={slideIndex} style={{ display: "grid", gridTemplateColumns: "1fr 2fr", gap: 8 }}><input aria-label={`Slide ${slideIndex + 1} heading`} value={slide.heading} onChange={e => setDraftPosts(current => current.map((item, i) => i === index ? { ...item, slides: item.slides.map((s, j) => j === slideIndex ? { ...s, heading: e.target.value } : s) } : item))} style={{ padding: 9, border: "1px solid #ddd", borderRadius: 7 }} /><textarea aria-label={`Slide ${slideIndex + 1} body`} value={slide.body} onChange={e => setDraftPosts(current => current.map((item, i) => i === index ? { ...item, slides: item.slides.map((s, j) => j === slideIndex ? { ...s, body: e.target.value } : s) } : item))} rows={2} style={{ padding: 9, border: "1px solid #ddd", borderRadius: 7, font: "inherit" }} /></div>)}
                        {(post.thread_posts || []).map((line, lineIndex) => <textarea key={lineIndex} aria-label={`Thread post ${lineIndex + 1}`} value={line} onChange={e => setDraftPosts(current => current.map((item, i) => i === index ? { ...item, thread_posts: item.thread_posts.map((x, j) => j === lineIndex ? e.target.value : x) } : item))} rows={2} style={{ padding: 9, border: "1px solid #ddd", borderRadius: 7, font: "inherit" }} />)}
                        <div style={{ display: "flex", gap: 8 }}><button onClick={async () => { try { await onSocialPostsSave?.(draftPosts); setEditing(null); setSaveError("") } catch (e) { setSaveError(e?.response?.data?.detail || "Could not save this draft.") } }} style={{ padding: "8px 12px", border: 0, borderRadius: 7, background: "#1a1a1a", color: "#fff", cursor: "pointer", fontWeight: 600 }}>Save edits</button><button onClick={() => { setDraftPosts(posts); setEditing(null) }} style={{ padding: "8px 12px", border: "1px solid #ddd", borderRadius: 7, background: "#fff", cursor: "pointer" }}>Cancel</button></div>
                        {saveError && <span style={{ fontSize: 12, color: "#b42318" }}>{saveError}</span>}
                    </div>}
                    {post.title && <h3 style={{ margin: "0 0 8px", fontSize: 17 }}>{post.title}</h3>}
                    {post.caption && <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.7, color: "#444", margin: "0 0 12px" }}>{post.caption}</p>}
                    {post.image_url && <img src={post.image_url} alt={`${post.platform} social post graphic`} style={{ display: "block", width: "min(100%, 420px)", aspectRatio: "4/5", objectFit: "cover", borderRadius: 10, margin: "14px auto", background: "#edf0f3" }} />}
                    {post.slides?.length > 0 && <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(180px,1fr))", gap: 10, margin: "14px 0" }}>{post.slides.map((slide, i) => <div key={i} style={{ overflow: "hidden", borderRadius: 10, border: "1px solid #e5e5e5", background: "#f7f7f7" }}>{slide.image_url ? <img src={slide.image_url} alt={`${post.platform} carousel slide ${i + 1}`} style={{ display: "block", width: "100%", aspectRatio: "4/5", objectFit: "cover" }} /> : <div style={{ padding: 12 }}><div style={{ fontSize: 10, color: "#999", fontWeight: 700, marginBottom: 5 }}>SLIDE {i + 1}</div><strong>{slide.heading}</strong><div style={{ marginTop: 5, color: "#555", lineHeight: 1.55 }}>{slide.body}</div></div>}</div>)}</div>}
                    {post.thread_posts?.length > 0 && <ol style={{ paddingLeft: 20, color: "#444", lineHeight: 1.65 }}>{post.thread_posts.map((item, i) => <li key={i} style={{ padding: "4px 0" }}>{item}</li>)}</ol>}
                    {post.hashtags?.length > 0 && <div style={{ color: "#5879a8", marginTop: 10 }}>{post.hashtags.map(tag => tag.startsWith("#") ? tag : `#${tag}`).join(" ")}</div>}
                    {post.source_refs?.length > 0 && <div style={{ marginTop: 12, color: "#999", fontSize: 11 }}>Research references: {post.source_refs.map((ref, refIndex) => { const source = sourceById[ref]; return <span key={ref}>{refIndex > 0 ? ", " : ""}{source?.url ? <a href={source.url} target="_blank" rel="noreferrer" style={{ color: "#5879a8" }}>{source.title || ref}</a> : ref}</span> })}</div>}
                </article>
            })}
            <button onClick={() => {
                const blob = new Blob([draftPosts.map((post, i) => `# Draft ${i + 1}: ${post.platform}\n\n${[post.title, post.caption, ...(post.thread_posts || []), ...(post.slides || []).flatMap(s => [`## ${s.heading}`, s.body]), ...(post.hashtags || []).join(" ")].filter(Boolean).join("\n\n")}`).join("\n\n---\n\n")], { type: "text/markdown;charset=utf-8" })
                const url = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = url; a.download = "social-post-drafts.md"; a.click(); URL.revokeObjectURL(url)
            }} style={{ justifySelf: "start", border: "1px solid #ddd", borderRadius: 8, background: "#f7f7f7", padding: "10px 14px", cursor: "pointer", fontWeight: 600 }}>Download drafts</button>
            {visualsPending && <button disabled={visualGenerating} onClick={onGenerateSocialVisuals} style={{ justifySelf: "start", border: 0, borderRadius: 8, background: "#1a1a1a", color: "#fff", padding: "10px 14px", cursor: visualGenerating ? "wait" : "pointer", fontWeight: 600 }}>{visualGenerating ? "Designing slides…" : "Generate visual cards"}</button>}
            {draftPosts.some(post => post.image_url || (post.slides || []).some(slide => slide.image_url)) && <button onClick={() => downloadSocialPostsAssets(projectId).catch(e => setSaveError(e?.response?.data?.detail || "Could not download the social post images."))} style={{ justifySelf: "start", border: "1px solid #ddd", borderRadius: 8, background: "#fff", padding: "10px 14px", cursor: "pointer", fontWeight: 600 }}>Download image assets</button>}
        </div>
        if (state.status === "failed" || state.status === "stage_failed") return <div style={{ color: "#b42318" }}>{state.last_error?.message || "Social post generation failed. Regenerate the content stage to retry."}</div>
        return <div style={{ color: "#777" }}>Preparing social post drafts…</div>
    }

    if (format === "video") {
        if (state.video_url) return (
            <div>
                <video controls src={state.video_url} style={{ width: "100%", borderRadius: "10px", maxHeight: "400px", background: "#000" }} />
                <div style={{ marginTop: "10px", fontSize: "12.5px", color: "#999" }}>
                    {state.topic} · {state.duration}s · {state.video_type?.replace(/_/g, " ")} · {state.style?.replace(/_/g, " ")}
                </div>
            </div>
        )
        if (state.image_urls?.length > 0) return (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(160px, 1fr))", gap: "8px" }}>
                {state.image_urls.map((img, i) => (
                    <div key={i} style={{ aspectRatio: "16/9", borderRadius: "6px", overflow: "hidden", background: "#f3f3f3", border: "1px solid #eaeaea" }}>
                        <img src={img.url} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                    </div>
                ))}
            </div>
        )
        if (state.script) return (
            <div style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#555", whiteSpace: "pre-wrap", fontFamily: "monospace" }}>
                {state.script.slice(0, 600)}{state.script.length > 600 ? "..." : ""}
            </div>
        )
        if (state.research) return (
            <div style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#555" }}>
                {state.research.slice(0, 500)}{state.research.length > 500 ? "..." : ""}
            </div>
        )
    }

    if (format === "social") {
        if (state.video_url) return (
            <div>
                <video
                    controls
                    src={state.video_url}
                    style={{ width: "220px", aspectRatio: "9/16", borderRadius: "14px", background: "#000", display: "block", margin: "0 auto" }}
                />
                <div style={{ marginTop: "10px", fontSize: "12.5px", color: "#999", textAlign: "center" }}>
                    {state.topic} · {state.duration}s · 9:16 · centered captions
                </div>
            </div>
        )
        if (state.image_urls?.length > 0) return (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(120px, 1fr))", gap: "8px" }}>
                {state.image_urls.map((img, i) => (
                    <div key={i} style={{ aspectRatio: "9/16", borderRadius: "6px", overflow: "hidden", background: "#f3f3f3", border: "1px solid #eaeaea" }}>
                        <img src={img.url} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                    </div>
                ))}
            </div>
        )
        if (state.script) return (
            <div style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#555", whiteSpace: "pre-wrap", fontFamily: "monospace" }}>
                {state.script}
            </div>
        )
        if (state.research) return (
            <div style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#555" }}>
                {state.research.slice(0, 500)}{state.research.length > 500 ? "..." : ""}
            </div>
        )
    }

    if (format === "podcast") {
        if (state.audio_url) return (
            <div>
                <audio controls src={state.audio_url} style={{ width: "100%", marginBottom: "16px" }} />
                {state.episode_title && (
                    <div style={{ fontSize: "15px", fontWeight: "700", color: "#1a1a1a", marginBottom: "4px" }}>{state.episode_title}</div>
                )}
                {state.episode_description && (
                    <div style={{ fontSize: "13px", color: "#888", marginBottom: "14px" }}>{state.episode_description}</div>
                )}
                {state.script?.length > 0 && (
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px", maxHeight: "260px", overflowY: "auto" }}>
                        {state.script.map((turn, i) => (
                            <div key={i} style={{ display: "flex", gap: "10px", alignItems: "flex-start" }}>
                                <span style={{
                                    flexShrink: 0, width: "22px", height: "22px", borderRadius: "50%",
                                    background: hostBadge(turn.host).bg,
                                    color: hostBadge(turn.host).fg,
                                    fontSize: "10px", fontWeight: "700",
                                    display: "flex", alignItems: "center", justifyContent: "center",
                                }}>{turn.host}</span>
                                <span style={{ fontSize: "13px", color: "#444", lineHeight: 1.6 }}>{turn.line}</span>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        )
        if (state.script?.length > 0) return (
            <div style={{ display: "flex", flexDirection: "column", gap: "8px", maxHeight: "320px", overflowY: "auto" }}>
                {state.script.map((turn, i) => (
                    <div key={i} style={{ display: "flex", gap: "10px", alignItems: "flex-start" }}>
                        <span style={{
                            flexShrink: 0, width: "22px", height: "22px", borderRadius: "50%",
                            background: hostBadge(turn.host).bg,
                            color: hostBadge(turn.host).fg,
                            fontSize: "10px", fontWeight: "700",
                            display: "flex", alignItems: "center", justifyContent: "center",
                        }}>{turn.host}</span>
                        <span style={{ fontSize: "13px", color: "#444", lineHeight: 1.6 }}>{turn.line}</span>
                    </div>
                ))}
            </div>
        )
        if (state.research) return (
            <div style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#555" }}>
                {state.research.slice(0, 500)}{state.research.length > 500 ? "..." : ""}
            </div>
        )
    }

    if (format === "blog") {
        if (state.blog_content?.body) return (
            <div>
                {state.cover_image_url && (
                    <img src={state.cover_image_url} alt="" style={{ width: "100%", maxHeight: "260px", objectFit: "cover", borderRadius: "10px", marginBottom: "18px" }} />
                )}
                <div style={{ fontSize: "18px", fontWeight: "700", color: "#1a1a1a", marginBottom: "10px" }}>{state.blog_content.title}</div>
                {state.blog_content.article_type && (
                    <div style={{ fontSize: "11px", color: "#888", textTransform: "capitalize", marginBottom: "8px" }}>
                        {state.blog_content.article_type.replace(/_/g, " ")}
                    </div>
                )}
                {state.blog_content.meta_description && (
                    <div style={{ fontSize: "13px", fontStyle: "italic", color: "#999", marginBottom: "14px" }}>{state.blog_content.meta_description}</div>
                )}
                <div style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#555" }}>
                    {(state.blog_content.introduction || state.blog_content.body).slice(0, 800)}
                    {(state.blog_content.introduction || state.blog_content.body).length > 800 ? "..." : ""}
                </div>
                {state.blog_content.tags?.length > 0 && (
                    <div style={{ display: "flex", gap: "6px", flexWrap: "wrap", marginTop: "14px" }}>
                        {state.blog_content.tags.map(tag => (
                            <span key={tag} style={{ padding: "4px 10px", fontSize: "11px", fontWeight: "600", color: "#555", background: "#f3f3f3", borderRadius: "999px" }}>{tag}</span>
                        ))}
                    </div>
                )}
                {state.seo?.slug && (
                    <div style={{ marginTop: "20px", padding: "14px 16px", background: "#fafafa", border: "1px solid #ececec", borderRadius: "10px" }}>
                        <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#999", marginBottom: "8px" }}>SEO</div>
                        <div style={{ fontSize: "12.5px", color: "#555", lineHeight: 1.9 }}>
                            <div><strong style={{ color: "#1a1a1a" }}>Slug:</strong> /{state.seo.slug}</div>
                            {state.seo.focus_keyword && <div><strong style={{ color: "#1a1a1a" }}>Focus keyword:</strong> {state.seo.focus_keyword}</div>}
                        </div>
                    </div>
                )}
            </div>
        )
        if (state.research) return (
            <div style={{ fontSize: "13.5px", lineHeight: 1.8, color: "#555" }}>
                {state.research.slice(0, 500)}{state.research.length > 500 ? "..." : ""}
            </div>
        )
    }

    return <div style={{ color: "#bbb", fontSize: "13px" }}>Generating...</div>
}

function Shell({ children }) {
    return (
        <div style={{ fontFamily: "system-ui, -apple-system, sans-serif", background: "#fff", minHeight: "100vh", color: "#1a1a1a" }}>
            <Navbar />
            <div style={{ height: "56px" }} />
            {children}
        </div>
    )
}
