import { useCallback, useEffect, useRef, useState } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import { useAuth } from "../context/AuthContext"
import { getCalendarPublications, getProjects } from "../services/projectService"
import "./DashboardPage.css"

const HERO_VIDEOS = Object.entries(
    import.meta.glob("../../../assets/hero/*.mp4", {
        eager: true,
        query: "?url",
        import: "default",
    }),
)
    .sort(([pathA], [pathB]) => pathA.localeCompare(pathB))
    .map(([, videoUrl]) => videoUrl)

const HERO_VIDEO_SESSION_KEY = "nova.dashboard.heroVideo"
const ATTENTION_STATUSES = new Set(["failed", "stage_failed", "awaiting_review", "awaiting_publish"])
const FINISHED_STATUSES = new Set(["completed", "published", "cancelled"])
const FORMAT_LABELS = { video: "Video", social: "Shorts & Reels", blog: "Blog", podcast: "Podcast", newsletter: "Newsletter", presentation: "Presentation" }
const STATUS_LABELS = {
    failed: "Generation failed",
    stage_failed: "Stage failed",
    awaiting_review: "Needs review",
    awaiting_publish: "Ready to publish",
    queued: "Queued",
    researching: "Researching",
    building_content_graph: "Building content plan",
    writing_script: "Writing script",
    planning_scenes: "Planning scenes",
    generating_images: "Generating images",
    generating_voice: "Generating voice",
    synthesising_audio: "Creating audio",
    assembling_video: "Assembling video",
    generating_seo: "Preparing SEO",
    tracks_running: "Generating",
    completed: "Completed",
    published: "Published",
}

function selectVideoForPageLoad() {
    if (HERO_VIDEOS.length === 0) return null

    const isRefresh = window.performance?.getEntriesByType("navigation")?.[0]?.type === "reload"
    try {
        const previousVideo = window.sessionStorage.getItem(HERO_VIDEO_SESSION_KEY)
        if (!isRefresh && HERO_VIDEOS.includes(previousVideo)) return previousVideo

        const candidates = HERO_VIDEOS.length > 1 && previousVideo
            ? HERO_VIDEOS.filter((video) => video !== previousVideo)
            : HERO_VIDEOS
        const selectedVideo = candidates[Math.floor(Math.random() * candidates.length)]
        window.sessionStorage.setItem(HERO_VIDEO_SESSION_KEY, selectedVideo)
        return selectedVideo
    } catch {
        return HERO_VIDEOS[Math.floor(Math.random() * HERO_VIDEOS.length)]
    }
}

// Keep the chosen clip for this browser page session; a full refresh selects another.
const HERO_VIDEO_FOR_PAGE_LOAD = selectVideoForPageLoad()

function projectFormats(project) {
    if (Array.isArray(project.formats)) return project.formats
    if (typeof project.formats === "string") {
        try { return JSON.parse(project.formats) }
        catch { return ["video"] }
    }
    return ["video"]
}

function projectTracks(project) {
    const formats = projectFormats(project)
    const savedTracks = project.track_summaries || []
    return formats.map((format) => {
        const saved = savedTracks.find((track) => track.format === format)
        if (format === "video") {
            return {
                format,
                status: project.status || "queued",
                current_step: project.current_step || project.status || "queued",
                progress: project.progress || 0,
            }
        }
        return saved || {
            format,
            status: formats.length === 1 ? project.status || "queued" : "queued",
            current_step: formats.length === 1 ? project.current_step || project.status || "queued" : "queued",
            progress: formats.length === 1 ? project.progress || 0 : 0,
        }
    }).map((track) => ({ ...track, project }))
}

function statusLabel(status) {
    return STATUS_LABELS[status] || String(status || "Generating").replace(/[_-]/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function formatDateTime(value) {
    if (!value) return "Time not available"
    const date = new Date(value)
    if (Number.isNaN(date.getTime())) return "Time not available"
    return date.toLocaleString(undefined, {
        weekday: "short",
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
    })
}

function publicationDate(event) {
    return event.published_at || event.scheduled_at || event.event_at
}

function StatusPill({ status }) {
    return <span className={`dashboard-status dashboard-status--${status || "default"}`}>{statusLabel(status)}</span>
}

function FormatIcon({ format }) {
    const paths = {
        video: <><rect x="3" y="5" width="13" height="14" rx="3"/><path d="m16 10 5-3v10l-5-3z"/><path d="m8 9 4 3-4 3z"/></>,
        social: <><path d="m8 3-2 18M16 3l-2 18M4 9h16M3 15h16"/></>,
        blog: <><path d="M6 4v16M8 5h5a4 4 0 0 1 0 8H8M8 13h6a3.5 3.5 0 0 1 0 7H8"/></>,
        podcast: <><rect x="9" y="3" width="6" height="12" rx="3"/><path d="M5 11v1a7 7 0 0 0 14 0v-1M12 19v3M9 22h6"/></>,
        newsletter: <><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 7 8 6 8-6"/></>,
        presentation: <><rect x="3" y="4" width="18" height="13" rx="2"/><path d="M12 17v4M8 21h8M7 13l3-3 2 2 4-5"/></>,
    }
    return <span className={`format-icon format-icon--${format}`} aria-label={`${FORMAT_LABELS[format] || format} format`}><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[format] || paths.blog}</svg></span>
}

function DashboardPage() {
    const navigate = useNavigate()
    const { user } = useAuth()
    const heroVideoRef = useRef(null)
    const [projects, setProjects] = useState([])
    const [publications, setPublications] = useState([])
    const [loading, setLoading] = useState(true)
    const [loadError, setLoadError] = useState(false)
    const [hasScrolled, setHasScrolled] = useState(() => window.scrollY > 32)
    const [attentionExpanded, setAttentionExpanded] = useState(false)
    const greetingName = user?.name?.trim()?.split(/\s+/)[0] || "there"

    const loadDashboardData = useCallback(async () => {
        const now = new Date()
        const start = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000)
        const end = new Date(now.getTime() + 365 * 24 * 60 * 60 * 1000)
        const results = await Promise.allSettled([
            getProjects(),
            getCalendarPublications({
                start: start.toISOString(),
                end: end.toISOString(),
                format: "all",
                platform: "all",
                status: "all",
            }),
        ])

        const [projectResult, publicationResult] = results
        if (projectResult.status === "fulfilled") {
            const rows = Array.isArray(projectResult.value) ? projectResult.value : []
            setProjects(rows.slice().sort((a, b) => new Date(b.created_at || 0) - new Date(a.created_at || 0)))
        }
        if (publicationResult.status === "fulfilled") {
            setPublications(Array.isArray(publicationResult.value) ? publicationResult.value : [])
        }
        setLoadError(results.some((result) => result.status === "rejected"))
        setLoading(false)
    }, [])

    useEffect(() => {
        loadDashboardData()
        const interval = window.setInterval(loadDashboardData, 60_000)
        return () => window.clearInterval(interval)
    }, [loadDashboardData])

    useEffect(() => {
        const updateNavbar = () => {
            const scrolled = window.scrollY > 12
            setHasScrolled(scrolled)
            if (scrolled) heroVideoRef.current?.pause()
        }
        window.addEventListener("scroll", updateNavbar, { passive: true })
        return () => window.removeEventListener("scroll", updateNavbar)
    }, [])

    const projectTrackRows = projects.flatMap(projectTracks)
    const needsAttention = projectTrackRows.filter((track) => ATTENTION_STATUSES.has(track.status))
    const visibleAttention = attentionExpanded ? needsAttention : needsAttention.slice(0, 5)
    const inProgress = projectTrackRows.filter((track) => !ATTENTION_STATUSES.has(track.status) && !FINISHED_STATUSES.has(track.status))
    const now = Date.now()
    const upcoming = publications
        .filter((event) => ["scheduled", "scheduling"].includes(event.status) && new Date(event.scheduled_at).getTime() >= now)
        .sort((a, b) => new Date(a.scheduled_at) - new Date(b.scheduled_at))
    const recentActivity = publications
        .filter((event) => ["published", "failed"].includes(event.status))
        .sort((a, b) => new Date(publicationDate(b) || 0) - new Date(publicationDate(a) || 0))
    const recentPublished = recentActivity.filter((event) => event.status === "published")
    const recentProjects = projects.slice(0, 6)
    const openProject = (projectId) => navigate(`/projects/${projectId}`)
    const scrollTo = (id) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" })

    useEffect(() => {
        const elements = document.querySelectorAll(".dashboard-reveal:not(.is-visible)")
        if (!("IntersectionObserver" in window)) {
            elements.forEach((element) => element.classList.add("is-visible"))
            return
        }
        const observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible")
                    observer.unobserve(entry.target)
                }
            })
        }, { threshold: 0.12, rootMargin: "0px 0px -24px 0px" })
        elements.forEach((element) => observer.observe(element))
        return () => observer.disconnect()
    }, [projects, publications, loading, attentionExpanded, needsAttention.length])

    return (
        <main className="dashboard-page">
            <div className="dashboard-backdrop" aria-hidden="true">
                {HERO_VIDEO_FOR_PAGE_LOAD && (
                    <video
                        ref={heroVideoRef}
                        key={HERO_VIDEO_FOR_PAGE_LOAD}
                        className="dashboard-hero__video"
                        autoPlay
                        muted
                        playsInline
                        preload="auto"
                        loop
                        tabIndex={-1}
                    >
                        <source src={HERO_VIDEO_FOR_PAGE_LOAD} type="video/mp4" />
                    </video>
                )}
                <div className="dashboard-backdrop__shade" />
            </div>
            <Navbar transparent={!hasScrolled} glass={hasScrolled} hidden={hasScrolled} />

            <section className={`dashboard-hero ${hasScrolled ? "is-collapsing" : ""}`} aria-label="Nova dashboard welcome">
                <div className="dashboard-hero__content">
                    <p className="dashboard-hero__greeting">Good to see you, {greetingName}.</p>
                    <h1>What are we creating today?</h1>
                    <button className="dashboard-generate-btn" type="button" onClick={() => navigate("/generate")}>
                        <svg className="dashboard-generate-btn__sparkle" height="24" width="24" fill="#FFFFFF" viewBox="0 0 24 24" aria-hidden="true">
                            <path d="M10,21.236,6.755,14.745.264,11.5,6.755,8.255,10,1.764l3.245,6.491L19.736,11.5l-6.491,3.245ZM18,21l1.5,3L21,21l3-1.5L21,18l-1.5-3L18,18l-3,1.5ZM19.333,4.667,20.5,7l1.167-2.333L24,3.5,21.667,2.333,20.5,0,19.333,2.333,17,3.5Z" />
                        </svg>
                        <span className="dashboard-generate-btn__text">Generate</span>
                    </button>
                    <span className="dashboard-hero__scroll-cue" aria-hidden="true">Scroll to your workspace <span>↓</span></span>
                </div>
            </section>

            <div className="dashboard-content">
                <div className="dashboard-content__inner">
                    {loadError && (
                        <div className="dashboard-data-alert" role="status">
                            <span>Some dashboard information could not be loaded.</span>
                            <button type="button" onClick={loadDashboardData}>Try again</button>
                        </div>
                    )}

                    <section className="dashboard-section dashboard-attention-section dashboard-reveal" id="needs-attention">
                        <SectionHeading title="Needs your attention" />
                        <div className="attention-inbox">
                            {loading ? <LoadingLine /> : needsAttention.length === 0 ? (
                                <EmptyState title="You’re all caught up" />
                            ) : (
                                <div className="attention-list">
                                    {visibleAttention.map(({ project, format, status, current_step: currentStep }) => {
                                        const description = status === "awaiting_review"
                                            ? "Generated content is ready for review."
                                            : status === "awaiting_publish"
                                                ? "This format is ready to publish."
                                                : `Stopped at ${statusLabel(currentStep || status)}.`
                                        return (
                                            <article className="attention-row dashboard-reveal" key={`${project.project_id}-${format}`}>
                                                <FormatIcon format={format} />
                                                <div className="attention-row__main">
                                                    <div className="attention-row__title-line">
                                                        <h4>{project.topic || "Untitled project"}</h4>
                                                        <StatusPill status={status} />
                                                    </div>
                                                    <p><span className="attention-row__format">{FORMAT_LABELS[format] || format}</span><span className="attention-row__separator" aria-hidden="true">·</span>{description}</p>
                                                </div>
                                                <button type="button" className="attention-view-button" onClick={() => openProject(project.project_id)}>View<span aria-hidden="true">↗</span></button>
                                            </article>
                                        )
                                    })}
                                </div>
                            )}
                            {!loading && needsAttention.length > 5 && (
                                <button type="button" className="attention-expand-button" aria-expanded={attentionExpanded} onClick={() => setAttentionExpanded((expanded) => !expanded)}>
                                    {attentionExpanded ? "View less" : "View more"}
                                    <span aria-hidden="true">{attentionExpanded ? "↑" : "↓"}</span>
                                </button>
                            )}
                        </div>
                    </section>

                    <section className="dashboard-section dashboard-reveal" id="in-progress">
                        <SectionHeading title="In progress" />
                        {loading ? <LoadingLine /> : inProgress.length === 0 ? (
                            <EmptyState title="Nothing generating right now" actionLabel="Create a project" onAction={() => navigate("/generate")} />
                        ) : (
                            <div className="progress-list">
                                {inProgress.slice(0, 4).map(({ project, format, status, current_step: currentStep, progress: trackProgress }) => {
                                    const progress = Math.max(0, Math.min(100, Number(trackProgress) || 0))
                                    return (
                                        <button type="button" className="progress-row dashboard-reveal" key={`${project.project_id}-${format}`} onClick={() => openProject(project.project_id)}>
                                            <span className="progress-row__play" aria-hidden="true">◌</span>
                                            <span className="progress-row__content">
                                                <span className="progress-row__topline"><strong>{project.topic || "Untitled project"}</strong><span>{progress}%</span></span>
                                                <span className="progress-row__meta">{FORMAT_LABELS[format] || format} <i aria-hidden="true">·</i> {statusLabel(currentStep || status)}</span>
                                                <span className="progress-track"><span style={{ width: `${progress}%` }} /></span>
                                            </span>
                                            <span className="progress-row__arrow" aria-hidden="true">↗</span>
                                        </button>
                                    )
                                })}
                                {inProgress.length > 4 && <button className="dashboard-text-link" onClick={() => navigate("/projects")}>View all active projects <span aria-hidden="true">→</span></button>}
                            </div>
                        )}
                    </section>

                    <section className="dashboard-section dashboard-overview dashboard-reveal" id="workspace-overview">
                        <SectionHeading title="Workspace overview" />
                        <div className="overview-grid">
                            <OverviewCard label="In progress" value={loading ? "—" : inProgress.length} tone="blue" onClick={() => scrollTo("in-progress")} />
                            <OverviewCard label="Needs attention" value={loading ? "—" : needsAttention.length} tone="amber" onClick={() => scrollTo("needs-attention")} />
                            <OverviewCard label="Upcoming posts" value={loading ? "—" : upcoming.length} tone="violet" onClick={() => scrollTo("upcoming-schedule")} />
                            <OverviewCard label="Published · 30 days" value={loading ? "—" : recentPublished.length} tone="green" onClick={() => scrollTo("publishing-activity")} />
                        </div>
                    </section>

                    <div className="dashboard-two-column">
                        <section className="dashboard-section dashboard-panel dashboard-reveal" id="upcoming-schedule">
                            <SectionHeading title="Upcoming schedule" actionLabel="View calendar" onAction={() => navigate("/calendar")} />
                            {loading ? <LoadingLine /> : upcoming.length === 0 ? (
                                <EmptyState title="Nothing scheduled yet" actionLabel="Open calendar" onAction={() => navigate("/calendar")} />
                            ) : (
                                <div className="schedule-list">
                                    {upcoming.slice(0, 4).map((event) => (
                                        <button type="button" className="schedule-row dashboard-reveal" key={event.id} onClick={() => openProject(event.project_id)}>
                                            <span className="schedule-row__date"><strong>{new Date(event.scheduled_at).toLocaleDateString(undefined, { day: "numeric" })}</strong><small>{new Date(event.scheduled_at).toLocaleDateString(undefined, { month: "short" })}</small></span>
                                            <span className="schedule-row__content"><strong>{event.title || event.project_topic || "Untitled publication"}</strong><small>{FORMAT_LABELS[event.format] || event.format} <i aria-hidden="true">·</i> {event.platform === "youtube" ? "YouTube" : event.platform === "wordpress" ? "WordPress" : event.platform}</small></span>
                                            <span className="schedule-row__time">{new Date(event.scheduled_at).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}</span>
                                        </button>
                                    ))}
                                </div>
                            )}
                        </section>

                        <section className="dashboard-section dashboard-panel dashboard-reveal" id="publishing-activity">
                            <SectionHeading title="Publishing activity" />
                            {loading ? <LoadingLine /> : recentActivity.length === 0 ? (
                                <EmptyState title="No publishing activity yet" />
                            ) : (
                                <div className="activity-list">
                                    {recentActivity.slice(0, 4).map((event) => (
                                        <article className="activity-row dashboard-reveal" key={event.id}>
                                            <span className={`activity-row__dot activity-row__dot--${event.status}`} aria-hidden="true" />
                                            <div className="activity-row__content">
                                                <strong>{event.title || event.project_topic || "Untitled publication"}</strong>
                                                <span>{event.status === "published" ? "Published" : "Publishing failed"} to {event.platform === "youtube" ? "YouTube" : event.platform === "wordpress" ? "WordPress" : event.platform}</span>
                                                <small>{formatDateTime(publicationDate(event))}</small>
                                            </div>
                                            {event.status === "published" && event.external_url
                                                ? <a className="activity-row__open" href={event.external_url} target="_blank" rel="noreferrer" aria-label="Open published content">↗</a>
                                                : <button className="activity-row__open" type="button" onClick={() => openProject(event.project_id)} aria-label="Open project">↗</button>}
                                        </article>
                                    ))}
                                </div>
                            )}
                        </section>
                    </div>

                    <section className="dashboard-section dashboard-reveal" id="recent-projects">
                        <SectionHeading title="Recent projects" actionLabel="View all projects" onAction={() => navigate("/projects")} />
                        {loading ? <LoadingLine /> : recentProjects.length === 0 ? (
                            <EmptyState title="No projects yet" actionLabel="Create a project" onAction={() => navigate("/generate")} />
                        ) : (
                            <div className="recent-project-grid">
                                {recentProjects.map((project) => {
                                    const formats = projectFormats(project)
                                    return (
                                        <button type="button" className="recent-project-card dashboard-reveal" key={project.project_id} onClick={() => openProject(project.project_id)}>
                                            <span className="recent-project-card__image">
                                                {project.thumbnail_url ? <img src={project.thumbnail_url} alt="" loading="lazy" /> : <span aria-hidden="true">✳</span>}
                                                <span className="recent-project-card__image-shade" />
                                                <span className="recent-project-card__formats">{formats.map((format) => FORMAT_LABELS[format] || format).join(" · ")}</span>
                                            </span>
                                            <span className="recent-project-card__body">
                                                <strong>{project.topic || "Untitled project"}</strong>
                                                <span className="recent-project-card__bottom"><StatusPill status={project.status} /><small>{project.created_at ? new Date(project.created_at).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : ""}</small></span>
                                            </span>
                                        </button>
                                    )
                                })}
                            </div>
                        )}
                    </section>
                </div>
            </div>
        </main>
    )
}

function SectionHeading({ title, actionLabel, onAction }) {
    return (
        <div className="dashboard-section__heading">
            <h2>{title}</h2>
            {actionLabel && <button className="dashboard-text-link" type="button" onClick={onAction}>{actionLabel}<span aria-hidden="true">→</span></button>}
        </div>
    )
}

function OverviewCard({ label, value, tone, onClick }) {
    return (
        <button type="button" className="overview-card dashboard-reveal" onClick={onClick}>
            <span className={`overview-card__mark overview-card__mark--${tone}`} aria-hidden="true" />
            <span className="overview-card__label">{label}</span>
            <strong>{value}</strong>
            <span className="overview-card__arrow" aria-hidden="true">↗</span>
        </button>
    )
}

function EmptyState({ title, actionLabel, onAction }) {
    return (
        <div className="dashboard-empty-state">
            <span className="dashboard-empty-state__check" aria-hidden="true">{title === "You’re all caught up" ? "✓" : "·"}</span>
            <div><strong>{title}</strong></div>
            {actionLabel && <button type="button" className="dashboard-text-link" onClick={onAction}>{actionLabel}<span aria-hidden="true">→</span></button>}
        </div>
    )
}

function LoadingLine() {
    return <div className="dashboard-loading" role="status">Loading your workspace…</div>
}

export default DashboardPage
