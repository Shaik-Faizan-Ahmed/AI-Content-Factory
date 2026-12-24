import { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import {
    getProject, getProjectTracks, getTrackState,
    republishProject, republishTrack, downloadPodcast, downloadSocialPostsAssets, regenerateTrackStage,
} from "../services/projectService"

const FORMAT_LABEL = { video: "Video", blog: "Blog", podcast: "Podcast", social: "Shorts & Reels", social_posts: "Social Posts", presentation: "Presentation" }
const FORMAT_ICON  = { video: "▶", blog: "✍", podcast: "🎙", social: "◈", social_posts: "✦", presentation: "▣" }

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

function isTrackDone(t) {
    return t.status === "completed" || t.status === "published"
}

export default function ProjectDetailsPage() {
    const { id } = useParams()
    const navigate = useNavigate()

    const [project, setProject]               = useState(null)
    const [tracks, setTracks]                 = useState([])
    const [trackStates, setTrackStates]       = useState({})
    const [activeFormat, setActiveFormat]     = useState(null)
    const [loading, setLoading]               = useState(true)
    const [republishing, setRepublishing]     = useState(false)
    const [republishResult, setRepublishResult] = useState(null)
    const [showRepublishChoice, setShowRepublishChoice] = useState(false)
    const [visualGenerating, setVisualGenerating] = useState(false)

    useEffect(() => {
        (async () => {
            try {
                const [proj, trackData] = await Promise.all([
                    getProject(id),
                    getProjectTracks(id),
                ])
                setProject(proj)
                const trks = trackData.tracks ?? trackData
                setTracks(trks)

                const doneTracks = trks.filter(isTrackDone)
                if (doneTracks.length > 0) setActiveFormat(doneTracks[0].format)

                const states = {}
                await Promise.all(trks.map(async t => {
                    try { states[t.format] = await getTrackState(id, t.format) }
                    catch (e) { console.error(e) }
                }))
                setTrackStates(states)
            } catch (e) {
                console.error(e)
            } finally {
                setLoading(false)
            }
        })()
    }, [id])

    const handleRepublish = async () => {
        setRepublishing(true)
        setRepublishResult(null)
        try {
            const jobs = []
            if (trackStates.video) jobs.push(republishProject(id, ["youtube"]))
            if (trackStates.blog)  jobs.push(republishTrack(id, "blog"))
            if (trackStates.social) jobs.push(republishTrack(id, "social"))
            if (trackStates.podcast) jobs.push(republishTrack(id, "podcast"))

            const results = await Promise.allSettled(jobs)
            const failures = results.filter(r => r.status === "rejected")

            if (failures.length === 0) {
                setRepublishResult({ success: true })
            } else if (failures.length === results.length) {
                setRepublishResult({ success: false, error: failures[0].reason?.response?.data?.detail ?? "Re-publish failed." })
            } else {
                setRepublishResult({ success: true, error: "One track re-published, the other failed — check it individually." })
            }

            const proj = await getProject(id)
            setProject(proj)
            const trackData = await getProjectTracks(id)
            setTracks(trackData.tracks ?? trackData)
            const refreshed = {}
            if (trackStates.video) refreshed.video = await getTrackState(id, "video")
            if (trackStates.blog)  refreshed.blog  = await getTrackState(id, "blog")
            if (trackStates.social) refreshed.social = await getTrackState(id, "social")
            if (trackStates.podcast) refreshed.podcast = await getTrackState(id, "podcast")
            setTrackStates(prev => ({ ...prev, ...refreshed }))
        } catch (e) {
            setRepublishResult({ success: false, error: e?.response?.data?.detail ?? "Re-publish failed." })
        } finally {
            setRepublishing(false)
        }
    }

    const handlePodcastDownload = async () => {
        try { await downloadPodcast(id) }
        catch (e) { console.error("Podcast download failed", e) }
    }

    const handleGenerateSocialVisuals = async () => {
        setVisualGenerating(true)
        try {
            await regenerateTrackStage(id, "social_posts", "social_posts_visuals")
            for (let attempt = 0; attempt < 180; attempt++) {
                await new Promise(resolve => setTimeout(resolve, 2000))
                const state = await getTrackState(id, "social_posts")
                setTrackStates(current => ({ ...current, social_posts: state }))
                if (state.status === "completed" && (state.posts || []).every(post => post.image_url || !(post.slides || []).length || post.slides.every(slide => slide.image_url))) return
                if (state.status === "stage_failed" || state.status === "failed") throw new Error(state.last_error?.message || "Visual generation failed.")
            }
        } catch (e) {
            console.error("Social post visual generation failed", e)
        } finally {
            setVisualGenerating(false)
        }
    }

    const handleDownloadAll = async () => {
        const urls = []
        if (trackStates.video?.video_url) urls.push(trackStates.video.video_url)
        if (trackStates.video?.thumbnail_urls?.length) urls.push(...trackStates.video.thumbnail_urls)
        urls.forEach(url => {
            const a = document.createElement("a")
            a.href = url
            a.download = ""
            a.target = "_blank"
            document.body.appendChild(a)
            a.click()
            a.remove()
        })

        // Podcast has no video_url -- its MP3 comes from the authenticated
        // download endpoint, same as the single "Download MP3" button.
        if (trackStates.podcast) {
            try { await downloadPodcast(id) }
            catch (e) { console.error("Podcast download failed", e) }
        }
        if (trackStates.social_posts) {
            try { await downloadSocialPostsAssets(id) }
            catch (e) { console.error("Social post assets download failed", e) }
        }
    }

    if (loading) return (
        <Shell>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "calc(100vh - 56px)", color: "#bbb", fontSize: "14px" }}>
                Loading project...
            </div>
        </Shell>
    )

    const doneTracks       = tracks.filter(isTrackDone)
    const videoState       = trackStates.video
    const blogState        = trackStates.blog
    const socialState      = trackStates.social

    // Merge every track's real publish results -- video's PublishService,
    // blog's BlogPublishService, and social's PublishService (reused from
    // video, uploads to YouTube as a Short) each write their own
    // publish_data.platforms map, so "published to" reflects whatever
    // actually went out, not a guess about which platforms exist.
    const publishedEntries = [
        ...(videoState?.publish_data?.status === "published" ? Object.entries(videoState.publish_data.platforms ?? {}) : []),
        ...(blogState?.publish_data?.status === "published" ? Object.entries(blogState.publish_data.platforms ?? {}) : []),
        ...(socialState?.publish_data?.status === "published" ? Object.entries(socialState.publish_data.platforms ?? {}).map(([platform, url]) => [`${platform} (Shorts)`, url]) : []),
    ].filter(([, url]) => !!url)

    const isPublished  = publishedEntries.length > 0 || tracks.some(t => t.status === "published")
    const statusLabel  = isPublished ? "Published"
        : (doneTracks.length === tracks.length && tracks.length > 0 ? "Ready" : "Generating")
    const statusColor  = isPublished ? "#16a34a"
        : statusLabel === "Ready" ? "#2563eb" : "#999"
    const statusBg     = isPublished ? "#f0fdf4"
        : statusLabel === "Ready" ? "#eff6ff" : "#f5f5f5"
    const statusBorder = isPublished ? "#bbf7d0"
        : statusLabel === "Ready" ? "#bfdbfe" : "#e5e5e5"

    const createdDate = project?.created_at
        ? new Date(project.created_at).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })
        : ""

    return (
        <Shell>
            <div style={{ display: "flex", height: "calc(100vh - 56px)" }}>

                {/* LEFT SIDEBAR */}
                <div style={{
                    width: "260px",
                    flexShrink: 0,
                    borderRight: "1px solid #ececec",
                    display: "flex",
                    flexDirection: "column",
                    padding: "28px 20px",
                    gap: "24px",
                    overflowY: "auto",
                    background: "#fff",
                }}>

                    {/* Title + status */}
                    <div>
                        <div style={{ fontSize: "16px", fontWeight: "700", color: "#1a1a1a", lineHeight: 1.3, marginBottom: "10px" }}>
                            {project?.topic}
                        </div>
                        <span style={{
                            display: "inline-block",
                            fontSize: "11px",
                            fontWeight: "700",
                            color: statusColor,
                            background: statusBg,
                            border: `1px solid ${statusBorder}`,
                            borderRadius: "999px",
                            padding: "3px 10px",
                            marginBottom: "8px",
                        }}>
                            {statusLabel}
                        </span>
                        <div style={{ fontSize: "12px", color: "#aaa" }}>{createdDate}</div>
                    </div>

                    {/* Format outputs */}
                    <div>
                        <SideLabel>Format Outputs</SideLabel>
                        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                            {tracks.map(t => {
                                const done = isTrackDone(t)
                                return (
                                    <div key={t.format} style={{
                                        display: "flex",
                                        alignItems: "center",
                                        justifyContent: "space-between",
                                        padding: "12px 14px",
                                        borderRadius: "10px",
                                        background: "#f7f7f7",
                                        border: "1px solid #ececec",
                                    }}>
                                        <div>
                                            <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "3px" }}>
                                                <span style={{ fontSize: "12px", color: "#888" }}>{FORMAT_ICON[t.format] ?? "•"}</span>
                                                <span style={{ fontSize: "14px", fontWeight: "700", color: "#1a1a1a" }}>
                                                    {FORMAT_LABEL[t.format] ?? t.format}
                                                </span>
                                            </div>
                                            <span style={{ fontSize: "11px", fontWeight: "600", color: done ? "#16a34a" : "#aaa" }}>
                                                {done ? "Done" : (t.current_step?.replace(/_/g, " ") || "In progress")}
                                            </span>
                                        </div>
                                        {done && (
                                            <button
                                                onClick={() => setActiveFormat(t.format)}
                                                style={{
                                                    padding: "6px 14px",
                                                    fontSize: "12px",
                                                    fontWeight: "600",
                                                    color: activeFormat === t.format ? "#fff" : "#1a1a1a",
                                                    background: activeFormat === t.format ? "#1a1a1a" : "#fff",
                                                    border: "1px solid #e5e5e5",
                                                    borderRadius: "999px",
                                                    cursor: "pointer",
                                                    whiteSpace: "nowrap",
                                                }}
                                            >
                                                View
                                            </button>
                                        )}
                                    </div>
                                )
                            })}
                        </div>

                        <button
                            onClick={() => navigate(`/generate?project_id=${id}&mode=add_format`)}
                            style={{
                                width: "100%", marginTop: "10px", padding: "10px 14px",
                                fontSize: "12.5px", fontWeight: "600", color: "#888",
                                background: "transparent", border: "1px dashed #d5d5d5",
                                borderRadius: "8px", cursor: "pointer",
                            }}
                        >
                            + Add format
                        </button>
                    </div>

                    {/* Published to */}
                    {publishedEntries.length > 0 && (
                        <div>
                            <SideLabel>Published To</SideLabel>
                            <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                                {publishedEntries.map(([platform, url]) => (
                                    <a
                                        key={platform}
                                        href={url}
                                        target="_blank"
                                        rel="noreferrer"
                                        style={{
                                            display: "flex", alignItems: "center", gap: "8px",
                                            fontSize: "13.5px", fontWeight: "600", color: "#2563eb",
                                            textDecoration: "none",
                                        }}
                                    >
                                        <span>{platform === "youtube" ? "▶" : platform === "wordpress" ? "✍" : "↗"}</span>
                                        <span style={{ textTransform: "capitalize" }}>{platform}</span>
                                        <span style={{ fontSize: "11px" }}>↗</span>
                                    </a>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Bottom actions */}
                    <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: "8px" }}>
                        {republishResult && (
                            <div style={{
                                fontSize: "12px", fontWeight: "600",
                                color: republishResult.success ? "#16a34a" : "#dc2626",
                                marginBottom: "2px",
                            }}>
                                {republishResult.success
                                    ? (republishResult.error ?? "Re-published successfully.")
                                    : republishResult.error}
                            </div>
                        )}
                        <button
                            onClick={() => setShowRepublishChoice(true)}
                            disabled={republishing || doneTracks.length === 0}
                            style={{
                                width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "700",
                                color: "#1a1a1a", background: "#f3f3f3",
                                border: "1px solid #e5e5e5", borderRadius: "8px",
                                cursor: republishing ? "not-allowed" : "pointer",
                                opacity: republishing || doneTracks.length === 0 ? 0.5 : 1,
                                display: "flex", alignItems: "center", justifyContent: "center", gap: "8px",
                            }}
                        >
                            ↻ {republishing ? "Re-publishing..." : "Re-publish"}
                        </button>
                        <button
                            onClick={handleDownloadAll}
                            disabled={doneTracks.length === 0}
                            style={{
                                width: "100%", padding: "11px", fontSize: "13.5px", fontWeight: "700",
                                color: "#fff", background: "#1a1a1a",
                                border: "none", borderRadius: "8px",
                                cursor: doneTracks.length === 0 ? "not-allowed" : "pointer",
                                opacity: doneTracks.length === 0 ? 0.5 : 1,
                                display: "flex", alignItems: "center", justifyContent: "center", gap: "8px",
                            }}
                        >
                            ⬇ Download all
                        </button>
                    </div>
                </div>

                {/* MAIN PANEL */}
                <div style={{ flex: 1, overflowY: "auto", padding: "32px 40px", background: "#fafafa" }}>
                    {doneTracks.length === 0 ? (
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100%", color: "#bbb", fontSize: "14px", textAlign: "center" }}>
                            No outputs are ready yet.<br />
                            <span
                                onClick={() => navigate(`/projects/${id}/workspace`)}
                                style={{ marginTop: "8px", display: "block", color: "#2563eb", cursor: "pointer", fontWeight: "600" }}
                            >
                                View workspace →
                            </span>
                        </div>
                    ) : (
                        <>
                            {/* Format tabs */}
                            <div style={{ display: "flex", gap: "8px", marginBottom: "24px" }}>
                                {doneTracks.map(t => (
                                    <button
                                        key={t.format}
                                        onClick={() => setActiveFormat(t.format)}
                                        style={{
                                            padding: "8px 20px",
                                            fontSize: "13px",
                                            fontWeight: "600",
                                            borderRadius: "8px",
                                            border: "none",
                                            cursor: "pointer",
                                            background: activeFormat === t.format ? "#1a1a1a" : "#ececec",
                                            color: activeFormat === t.format ? "#fff" : "#555",
                                            transition: "all 0.15s ease",
                                        }}
                                    >
                                        {FORMAT_LABEL[t.format] ?? t.format}
                                    </button>
                                ))}
                            </div>

                            {/* Output content */}
                            <FormatOutput
                                format={activeFormat}
                                state={trackStates[activeFormat]}
                                onPodcastDownload={handlePodcastDownload}
                                onGenerateSocialVisuals={handleGenerateSocialVisuals}
                                visualGenerating={visualGenerating}
                            />

                            {/* Analytics */}
                            {activeFormat === "video" && (
                                <div style={{ marginTop: "28px" }}>
                                    <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#aaa", marginBottom: "12px" }}>Analytics</div>
                                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px", marginBottom: "12px" }}>
                                        {[
                                            ["Views",      videoState?.analytics?.views],
                                            ["Watch time", videoState?.analytics?.watch_time],
                                            ["CTR",        videoState?.analytics?.ctr],
                                            ["Likes",      videoState?.analytics?.likes],
                                        ].map(([label, value]) => (
                                            <div key={label} style={{
                                                padding: "18px 20px",
                                                borderRadius: "12px",
                                                background: "#fff",
                                                border: "1px solid #ececec",
                                            }}>
                                                <div style={{ fontSize: "11.5px", fontWeight: "600", color: "#aaa", marginBottom: "8px" }}>{label}</div>
                                                <div style={{ fontSize: "22px", fontWeight: "700", color: "#1a1a1a" }}>{value ?? "—"}</div>
                                            </div>
                                        ))}
                                    </div>
                                    <div style={{ fontSize: "12px", color: "#bbb" }}>
                                        Analytics available once YouTube data syncs · Phase 7
                                    </div>
                                </div>
                            )}
                        </>
                    )}
                </div>
            </div>
            {showRepublishChoice && (
                <div
                    onMouseDown={e => { if (e.target === e.currentTarget) setShowRepublishChoice(false) }}
                    style={{ position: "fixed", inset: 0, zIndex: 2000, background: "rgba(0,0,0,0.42)", display: "flex", alignItems: "center", justifyContent: "center", padding: "20px" }}
                >
                    <div style={{ position: "relative", width: "min(440px, 100%)", padding: "28px", borderRadius: "14px", background: "#fff", boxShadow: "0 16px 48px rgba(0,0,0,0.2)" }}>
                        <button onClick={() => setShowRepublishChoice(false)} aria-label="Close" style={{ position: "absolute", top: "12px", right: "14px", border: 0, background: "transparent", color: "#777", fontSize: "23px", cursor: "pointer" }}>×</button>
                        <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.1em", color: "#999", textTransform: "uppercase" }}>Republish project</div>
                        <h2 style={{ margin: "8px 0", fontSize: "23px" }}>When should it publish?</h2>
                        <p style={{ margin: "0 0 22px", color: "#777", fontSize: "13px", lineHeight: 1.55 }}>
                            Publish all ready formats now, or choose one format and a future time in Calendar.
                        </p>
                        <div style={{ display: "flex", flexDirection: "column", gap: "9px" }}>
                            <button
                                onClick={() => { setShowRepublishChoice(false); handleRepublish() }}
                                disabled={republishing}
                                style={{ width: "100%", padding: "12px", border: 0, borderRadius: "7px", background: "#171717", color: "white", fontWeight: "700", cursor: republishing ? "wait" : "pointer" }}
                            >
                                {republishing ? "Publishing…" : "Publish now"}
                            </button>
                            <button
                                onClick={() => navigate(`/calendar?project_id=${id}`)}
                                style={{ width: "100%", padding: "12px", border: "1px solid #e2e2e2", borderRadius: "7px", background: "#fff", color: "#222", fontWeight: "700", cursor: "pointer" }}
                            >
                                Choose a time
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </Shell>
    )
}

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&(?!(?:amp|lt|gt|quot|#39);)/g, "&amp;")
        .replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;")
}

function simpleMarkdownToHtml(md) {
    // Render only the small, deterministic Markdown vocabulary assembled by
    // BlogCompilerService. Source text is escaped before adding HTML elements.
    const escaped = escapeHtml(md || "")
    const withInline = escaped
        .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.+?)\*/g, "<em>$1</em>")
    const lines = withInline.split("\n")
    const html = []
    let paragraph = []
    let listItems = []
    let listType = "ul"
    const flush = () => {
        if (paragraph.length) {
            html.push(`<p>${paragraph.join(" ")}</p>`)
            paragraph = []
        }
    }
    const flushList = () => {
        if (listItems.length) {
            html.push(`<${listType}>\n${listItems.map(item => `<li>${item}</li>`).join("\n")}\n</${listType}>`)
            listItems = []
        }
    }
    for (const line of lines) {
        const trimmed = line.trim()
        if (!trimmed) { flush(); flushList(); continue }
        const listItem = trimmed.match(/^[-*+]\s+(.*)/)
        const numberedItem = trimmed.match(/^\d+[.)]\s+(.*)/)
        if (listItem || numberedItem) {
            flush()
            const nextType = numberedItem ? "ol" : "ul"
            if (listItems.length && listType !== nextType) flushList()
            listType = nextType
            listItems.push((listItem || numberedItem)[1])
            continue
        }
        flushList()
        if (trimmed.startsWith("> ")) {
            flush()
            html.push(`<blockquote style="border-left:4px solid #f59e0b;padding:12px 16px;background:#fffbeb;border-radius:8px;margin:16px 0"><p>${trimmed.slice(2)}</p></blockquote>`)
            continue
        }
        const h2 = trimmed.match(/^##\s+(.*)/)
        const h3 = trimmed.match(/^###\s+(.*)/)
        const h1 = trimmed.match(/^#\s+(.*)/)
        if (h2) { flush(); html.push(`<h2 id="${slugifyHeading(h2[1])}">${h2[1]}</h2>`); continue }
        if (h3) { flush(); html.push(`<h3 id="${slugifyHeading(h3[1])}">${h3[1]}</h3>`); continue }
        if (h1) { flush(); html.push(`<h1 id="${slugifyHeading(h1[1])}">${h1[1]}</h1>`); continue }
        paragraph.push(trimmed)
    }
    flush()
    flushList()
    return html.join("\n")
}

function slugifyHeading(value) {
    const decoded = String(value || "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"')
    return decoded.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "section"
}

function articleSectionHeadings(blog = {}) {
    return (blog.sections || [])
        .filter(section => section.heading && (section.blocks || []).some(block => block.text || block.items?.length))
        .map(section => section.heading)
}

function markdownForBlog(blog = {}) {
    const chunks = []
    const headings = blog.layout?.table_of_contents ? articleSectionHeadings(blog) : []
    if (headings.length >= 2) chunks.push(`## Contents\n\n${headings.map(h => `- [${h}](#${slugifyHeading(h)})`).join("\n")}`)
    if (blog.layout?.key_takeaways && blog.key_takeaways?.length) {
        chunks.push(`## Key Takeaways\n\n${blog.key_takeaways.map(item => `- ${item}`).join("\n")}`)
    }
    if (blog.body) chunks.push(blog.body)
    if (blog.pros_cons && (blog.pros_cons.pros?.length || blog.pros_cons.cons?.length)) {
        chunks.push(`## Pros and Cons\n\n### Pros\n${(blog.pros_cons.pros || []).map(x => `- ${x}`).join("\n")}\n\n### Cons\n${(blog.pros_cons.cons || []).map(x => `- ${x}`).join("\n")}`)
    }
    if (blog.layout?.faqs && blog.faqs?.length) {
        chunks.push(`## Frequently Asked Questions\n\n${blog.faqs.map(f => `### ${f.question}\n\n${f.answer}`).join("\n\n")}`)
    }
    return chunks.join("\n\n")
}

function blogExtrasHtml(blog = {}) {
    const takeaways = blog.layout?.key_takeaways && blog.key_takeaways?.length
        ? `<aside class="key-takeaways" style="border-left:4px solid #3b82f6;padding:16px 20px;background:#eff6ff;border-radius:8px;margin:20px 0"><h2>Key Takeaways</h2><ul>${blog.key_takeaways.map(x => `<li>${escapeHtml(x)}</li>`).join("")}</ul></aside>` : ""
    const headings = blog.layout?.table_of_contents ? articleSectionHeadings(blog) : []
    const toc = headings.length >= 2
        ? `<nav class="table-of-contents"><strong>Contents</strong><ul>${headings.map(h => `<li><a href="#${slugifyHeading(h)}">${escapeHtml(h)}</a></li>`).join("")}</ul></nav>` : ""
    return `${toc}${takeaways}`
}

function blogEndingHtml(blog = {}) {
    const pros = blog.pros_cons?.pros || []
    const cons = blog.pros_cons?.cons || []
    const prosCons = pros.length || cons.length
        ? `<section><h2>Pros and Cons</h2><table><thead><tr><th>Pros</th><th>Cons</th></tr></thead><tbody>${Array.from({ length: Math.max(pros.length, cons.length) }, (_, i) => `<tr><td>${escapeHtml(pros[i] || "")}</td><td>${escapeHtml(cons[i] || "")}</td></tr>`).join("")}</tbody></table></section>` : ""
    const faqs = blog.layout?.faqs && blog.faqs?.length
        ? `<section><h2>Frequently Asked Questions</h2>${blog.faqs.map(f => `<details><summary>${escapeHtml(f.question)}</summary><p>${escapeHtml(f.answer)}</p></details>`).join("")}</section>` : ""
    return `${prosCons}${faqs}`
}

function BlogActions({ state }) {
    const [copied, setCopied] = useState("")

    const copy = async (text, label) => {
        try {
            await navigator.clipboard.writeText(text)
            setCopied(label)
            setTimeout(() => setCopied(""), 1800)
        } catch (e) { console.error(e) }
    }

    const downloadHtml = () => {
        const title = state.blog_content?.title || "blog-post"
        const escapedTitle = escapeHtml(title)
        const escapedDescription = escapeHtml(state.blog_content?.meta_description || "")
        const blog = state.blog_content || {}
        const bodyHtml = simpleMarkdownToHtml(blog.body)
        const extras = blogExtrasHtml(blog)
        const image = state.cover_image_url ? `<figure><img src="${escapeHtml(state.cover_image_url)}" alt="" style="max-width:100%">${state.cover_image_attribution?.source_name ? `<figcaption>Cover image: ${escapeHtml(state.cover_image_attribution.title || "Online image")} — ${state.cover_image_attribution.source_url ? `<a href="${escapeHtml(state.cover_image_attribution.source_url)}" rel="noreferrer">${escapeHtml(state.cover_image_attribution.source_name)}</a>` : escapeHtml(state.cover_image_attribution.source_name)}. ${escapeHtml(state.cover_image_attribution.license || "Verify the image license at its source.")}</figcaption>` : ""}</figure>` : ""
        const doc = `<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>${escapedTitle}</title><meta name="description" content="${escapedDescription}"></head><body>\n<h1>${escapedTitle}</h1>\n${escapedDescription ? `<p><em>${escapedDescription}</em></p>\n` : ""}${image}${extras}${bodyHtml}${blogEndingHtml(blog)}\n</body></html>`
        const blob = new Blob([doc], { type: "text/html" })
        const url = URL.createObjectURL(blob)
        const a = document.createElement("a")
        a.href = url
        a.download = `${(state.seo?.slug || "blog-post")}.html`
        document.body.appendChild(a)
        a.click()
        a.remove()
        URL.revokeObjectURL(url)
    }

    const publishedUrl = state.publish_data?.platforms?.wordpress

    return (
        <div style={{ display: "flex", gap: "8px", marginBottom: "20px", flexWrap: "wrap" }}>
            <button
                onClick={() => copy(markdownForBlog(state.blog_content || {}), "markdown")}
                style={{ padding: "7px 14px", fontSize: "12.5px", fontWeight: "600", color: "#1a1a1a", background: "#f3f3f3", border: "1px solid #e5e5e5", borderRadius: "999px", cursor: "pointer" }}
            >
                {copied === "markdown" ? "Copied!" : "Copy Markdown"}
            </button>
            <button
                onClick={downloadHtml}
                style={{ padding: "7px 14px", fontSize: "12.5px", fontWeight: "600", color: "#1a1a1a", background: "#f3f3f3", border: "1px solid #e5e5e5", borderRadius: "999px", cursor: "pointer" }}
            >
                Download HTML
            </button>
            {publishedUrl && (
                <button
                    onClick={() => copy(publishedUrl, "url")}
                    style={{ padding: "7px 14px", fontSize: "12.5px", fontWeight: "600", color: "#1a1a1a", background: "#f3f3f3", border: "1px solid #e5e5e5", borderRadius: "999px", cursor: "pointer" }}
                >
                    {copied === "url" ? "Copied!" : "Copy URL"}
                </button>
            )}
        </div>
    )
}

function FormatOutput({ format, state, onPodcastDownload, onGenerateSocialVisuals, visualGenerating }) {
    if (!state) return (
        <div style={{ color: "#ccc", fontSize: "13px" }}>No output available.</div>
    )

    if (format === "video") {
        return (
            <div style={{ background: "#fff", border: "1px solid #ececec", borderRadius: "14px", padding: "24px" }}>
                {state.video_url ? (
                    <video controls src={state.video_url} style={{ width: "100%", borderRadius: "10px", maxHeight: "420px", background: "#000" }} />
                ) : (
                    <div style={{ width: "100%", height: "260px", borderRadius: "10px", background: "#f0f0f0", display: "flex", alignItems: "center", justifyContent: "center", color: "#ccc", fontSize: "32px" }}>
                        ▶
                    </div>
                )}
                <div style={{ marginTop: "12px", fontSize: "13px", color: "#888" }}>
                    {[state.topic, state.duration ? `${state.duration}s` : null, state.video_type?.replace(/_/g, " "), state.style?.replace(/_/g, " ")].filter(Boolean).join(" · ")}
                </div>
            </div>
        )
    }

    if (format === "blog") {
        return (
            <div>
                <BlogActions state={state} />
                <div style={{ background: "#fff", border: "1px solid #ececec", borderRadius: "14px", padding: "32px", maxWidth: "720px" }}>
                {state.cover_image_url && (
                    <figure style={{ margin: "0 0 22px" }}>
                        <img src={state.cover_image_url} alt="" style={{ width: "100%", maxHeight: "320px", objectFit: "cover", borderRadius: "10px" }} />
                        {state.cover_image_attribution?.source_name && <figcaption style={{ fontSize: 11, color: "#888", marginTop: 6 }}>Cover image: {state.cover_image_attribution.title} — {state.cover_image_attribution.source_url ? <a href={state.cover_image_attribution.source_url} target="_blank" rel="noreferrer">{state.cover_image_attribution.source_name}</a> : state.cover_image_attribution.source_name}. {state.cover_image_attribution.license}</figcaption>}
                    </figure>
                )}
                {state.blog_content?.article_type && (
                    <div style={{ display: "inline-block", marginBottom: "10px", padding: "4px 9px", borderRadius: "999px", background: "#f3f4f6", color: "#555", fontSize: "11px", fontWeight: "700", textTransform: "capitalize" }}>
                        {state.blog_content.article_type.replace(/_/g, " ")}
                    </div>
                )}
                <h1 style={{ fontSize: "22px", fontWeight: "700", color: "#1a1a1a", margin: "0 0 8px", lineHeight: 1.3 }}>
                    {state.blog_content?.title}
                </h1>
                {state.blog_content?.meta_description && (
                    <div style={{ fontSize: "14px", fontStyle: "italic", color: "#999", marginBottom: "20px" }}>
                        {state.blog_content.meta_description}
                    </div>
                )}
                {state.blog_content?.word_count && (
                    <div style={{ fontSize: 11, color: state.blog_content.length_warning ? "#b45309" : "#888", marginBottom: 14 }}>
                        {state.blog_content.word_count} words · requested {state.blog_content.requested_length?.replace("_", " ") || "standard"} ({state.blog_content.target_word_range} words)
                        {state.blog_content.length_warning ? ` · ${state.blog_content.length_warning}` : ""}
                    </div>
                )}
                {state.blog_content?.layout?.table_of_contents && articleSectionHeadings(state.blog_content).length >= 2 && (
                    <nav aria-label="Table of contents" style={{ margin: "20px 0", padding: "16px 20px", border: "1px solid #e5e5e5", background: "#fafafa", borderRadius: 10 }}>
                        <strong>Contents</strong><ul style={{ margin: "8px 0 0", paddingLeft: 20 }}>
                            {articleSectionHeadings(state.blog_content).map((heading, i) => <li key={`${heading}-${i}`}><a href={`#${slugifyHeading(heading)}`}>{heading}</a></li>)}
                        </ul>
                    </nav>
                )}
                {state.blog_content?.layout?.key_takeaways && state.blog_content?.key_takeaways?.length > 0 && (
                    <aside style={{ margin: "20px 0", padding: "16px 20px", borderLeft: "4px solid #3b82f6", background: "#eff6ff", borderRadius: "8px" }}>
                        <strong>Key Takeaways</strong><ul style={{ marginBottom: 0 }}>{state.blog_content.key_takeaways.map((item, i) => <li key={i}>{item}</li>)}</ul>
                    </aside>
                )}
                {state.blog_content?.body ? (
                    <div
                        className="blog-article-body"
                        style={{ fontSize: "15px", lineHeight: 1.85, color: "#444" }}
                        dangerouslySetInnerHTML={{ __html: simpleMarkdownToHtml(state.blog_content.body) }}
                    />
                ) : (
                    <div style={{ padding: "16px", color: "#92400e", background: "#fffbeb", border: "1px solid #fde68a", borderRadius: "8px" }}>
                        This blog has no usable article body. Regenerate the Blog content stage before publishing or downloading it.
                    </div>
                )}
                {(state.blog_content?.pros_cons?.pros?.length > 0 || state.blog_content?.pros_cons?.cons?.length > 0) && (
                    <section style={{ marginTop: 24 }}><h2>Pros and Cons</h2><table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left" }}>
                        <thead><tr><th style={{ padding: 10, borderBottom: "1px solid #ddd" }}>Pros</th><th style={{ padding: 10, borderBottom: "1px solid #ddd" }}>Cons</th></tr></thead>
                        <tbody>{Array.from({ length: Math.max(state.blog_content.pros_cons.pros?.length || 0, state.blog_content.pros_cons.cons?.length || 0) }, (_, i) => <tr key={i}><td style={{ padding: 10, borderBottom: "1px solid #eee" }}>{state.blog_content.pros_cons.pros?.[i] || ""}</td><td style={{ padding: 10, borderBottom: "1px solid #eee" }}>{state.blog_content.pros_cons.cons?.[i] || ""}</td></tr>)}</tbody>
                    </table></section>
                )}
                {state.blog_content?.layout?.faqs && state.blog_content?.faqs?.length > 0 && (
                    <section style={{ marginTop: 24 }}><h2>Frequently Asked Questions</h2>{state.blog_content.faqs.map((faq, i) => <details key={i} style={{ padding: "12px 0", borderBottom: "1px solid #eee" }}><summary style={{ cursor: "pointer", fontWeight: 600 }}>{faq.question}</summary><p>{faq.answer}</p></details>)}</section>
                )}
                {state.blog_content?.tags?.length > 0 && (
                    <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", marginTop: "24px" }}>
                        {state.blog_content.tags.map(tag => (
                            <span key={tag} style={{ padding: "5px 12px", fontSize: "12px", fontWeight: "600", color: "#555", background: "#f3f3f3", borderRadius: "999px" }}>{tag}</span>
                        ))}
                    </div>
                )}
                {state.seo?.slug && (
                    <div style={{ marginTop: "24px", padding: "16px 18px", background: "#fafafa", border: "1px solid #ececec", borderRadius: "10px" }}>
                        <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#aaa", marginBottom: "8px" }}>SEO</div>
                        <div style={{ fontSize: "13px", color: "#555", lineHeight: 1.9 }}>
                            <div><strong style={{ color: "#1a1a1a" }}>Slug:</strong> /{state.seo.slug}</div>
                            {state.seo.focus_keyword && <div><strong style={{ color: "#1a1a1a" }}>Focus keyword:</strong> {state.seo.focus_keyword}</div>}
                            {state.seo.canonical_url && <div><strong style={{ color: "#1a1a1a" }}>URL:</strong> {state.seo.canonical_url}</div>}
                        </div>
                    </div>
                )}
                </div>
            </div>
        )
    }

    if (format === "podcast") {
        const mp3Url = state.audio_url
        return (
            <div>
                <div style={{ display: "flex", gap: "8px", marginBottom: "20px", flexWrap: "wrap" }}>
                    {mp3Url && (
                        <button
                            onClick={onPodcastDownload}
                            style={{ padding: "7px 14px", fontSize: "12.5px", fontWeight: "600", color: "#1a1a1a", background: "#f3f3f3", border: "1px solid #e5e5e5", borderRadius: "999px", textDecoration: "none" }}
                        >
                            ⬇ Download MP3
                        </button>
                    )}
                </div>
                <div style={{ background: "#fff", border: "1px solid #ececec", borderRadius: "14px", padding: "28px 32px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "16px", marginBottom: "20px" }}>
                        <div style={{ width: "56px", height: "56px", borderRadius: "14px", background: "rgb(12,12,12)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "26px", flexShrink: 0 }}>
                            🎙
                        </div>
                        <div>
                            <div style={{ fontSize: "18px", fontWeight: "700", color: "#1a1a1a", lineHeight: 1.2 }}>
                                {state.episode_title || state.topic}
                            </div>
                            {state.episode_description && (
                                <div style={{ fontSize: "13px", color: "#888", marginTop: "4px" }}>
                                    {state.episode_description}
                                </div>
                            )}
                        </div>
                    </div>

                    {mp3Url ? (
                        <audio
                            controls
                            src={mp3Url}
                            style={{ width: "100%", marginBottom: "20px" }}
                        />
                    ) : (
                        <div style={{ padding: "20px", background: "#f7f7f7", borderRadius: "10px", fontSize: "13px", color: "#aaa", marginBottom: "20px", textAlign: "center" }}>
                            Audio not yet available
                        </div>
                    )}

                    {state.script?.length > 0 && (
                        <div>
                            <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.08em", textTransform: "uppercase", color: "#aaa", marginBottom: "12px" }}>Script</div>
                            <div style={{ display: "flex", flexDirection: "column", gap: "10px", maxHeight: "320px", overflowY: "auto" }}>
                                {state.script.map((turn, i) => (
                                    <div key={i} style={{ display: "flex", gap: "10px", alignItems: "flex-start" }}>
                                        <span style={{
                                            flexShrink: 0,
                                            width: "24px",
                                            height: "24px",
                                            borderRadius: "50%",
                                            background: hostBadge(turn.host).bg,
                                            color: hostBadge(turn.host).fg,
                                            fontSize: "11px",
                                            fontWeight: "700",
                                            display: "flex",
                                            alignItems: "center",
                                            justifyContent: "center",
                                        }}>{turn.host}</span>
                                        <span style={{ fontSize: "13.5px", color: "#333", lineHeight: 1.6 }}>{turn.line}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            </div>
        )
    }

    if (format === "social") {
        return (
            <div style={{ background: "#fff", border: "1px solid #ececec", borderRadius: "14px", padding: "24px", display: "flex", flexDirection: "column", alignItems: "center" }}>
                {state.video_url ? (
                    <video controls src={state.video_url} style={{ width: "260px", aspectRatio: "9/16", borderRadius: "14px", background: "#000" }} />
                ) : (
                    <div style={{ width: "260px", aspectRatio: "9/16", borderRadius: "14px", background: "#f0f0f0", display: "flex", alignItems: "center", justifyContent: "center", color: "#ccc", fontSize: "32px" }}>
                        ▶
                    </div>
                )}
                <div style={{ marginTop: "12px", fontSize: "13px", color: "#888", textAlign: "center" }}>
                    {[state.topic, state.duration ? `${state.duration}s` : null, "9:16", "centered captions"].filter(Boolean).join(" · ")}
                </div>
            </div>
        )
    }

    if (format === "social_posts") {
        const posts = state.posts || []
        const visualsPending = (state.settings?.visual_mode || "generate") !== "text_only" && posts.some(post => (post.slides?.length && post.slides.some(slide => !slide.image_url)) || (["single", "post"].includes(post.format) && !post.image_url))
        return <div style={{ display: "grid", gap: 14 }}>
            {posts.map((post, index) => <article key={index} style={{ background: "#fff", border: "1px solid #ececec", borderRadius: 12, padding: 18 }}>
                <div style={{ color: "#888", fontSize: 11, fontWeight: 700, textTransform: "uppercase", marginBottom: 8 }}>{post.platform} · {post.format}</div>
                {post.title && <h3 style={{ margin: "0 0 8px" }}>{post.title}</h3>}
                {post.caption && <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.65, color: "#444" }}>{post.caption}</p>}
                {post.image_url && <img src={post.image_url} alt={`${post.platform} social post graphic`} style={{ display: "block", width: "min(100%, 480px)", aspectRatio: "4/5", objectFit: "cover", borderRadius: 10, margin: "14px auto" }} />}
                {post.slides?.length > 0 && <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(180px,1fr))", gap: 10, marginTop: 12 }}>{post.slides.map((slide, i) => slide.image_url ? <img key={i} src={slide.image_url} alt={`${post.platform} carousel slide ${i + 1}`} style={{ width: "100%", aspectRatio: "4/5", objectFit: "cover", borderRadius: 9, border: "1px solid #ececec" }} /> : <div key={i} style={{ padding: 12, background: "#f7f7f7", borderRadius: 8 }}><small style={{ color: "#999" }}>SLIDE {i + 1}</small><div style={{ fontWeight: 700 }}>{slide.heading}</div><div style={{ color: "#555", marginTop: 4 }}>{slide.body}</div></div>)}</div>}
                {post.thread_posts?.map((item, i) => <p key={i} style={{ margin: "8px 0", color: "#444" }}>{i + 1}. {item}</p>)}
                {post.hashtags?.length > 0 && <div style={{ color: "#5879a8", marginTop: 10 }}>{post.hashtags.map(tag => tag.startsWith("#") ? tag : `#${tag}`).join(" ")}</div>}
            </article>)}
            {visualsPending && <button disabled={visualGenerating} onClick={onGenerateSocialVisuals} style={{ justifySelf: "start", border: 0, borderRadius: 8, background: "#1a1a1a", color: "#fff", padding: "11px 16px", cursor: visualGenerating ? "wait" : "pointer", fontWeight: 700 }}>{visualGenerating ? "Designing visual cards…" : "Generate visual cards"}</button>}
            {posts.length === 0 && <div style={{ color: "#888" }}>Social post drafts are being prepared. Open the workspace to follow generation.</div>}
        </div>
    }

    return <div style={{ color: "#ccc", fontSize: "13px" }}>Unsupported format.</div>
}

function SideLabel({ children }) {
    return (
        <div style={{ fontSize: "10px", fontWeight: "700", letterSpacing: "0.1em", textTransform: "uppercase", color: "#aaa", marginBottom: "10px" }}>
            {children}
        </div>
    )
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
