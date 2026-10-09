import { useState } from "react"

const STATUS_COLOR = {
    queued:                "#999",
    researching:           "#3b82f6",
    building_content_graph:"#3b82f6",
    writing_script:        "#3b82f6",
    planning_scenes:       "#3b82f6",
    generating_images:     "#8b5cf6",
    generating_voice:      "#8b5cf6",
    synthesising_audio:    "#8b5cf6",
    assembling_video:      "#f59e0b",
    video_ready:           "#f59e0b",
    generating_thumbnail:  "#f59e0b",
    generating_seo:        "#f59e0b",
    awaiting_review:       "#f59e0b",
    awaiting_publish:      "#22c55e",
    completed:             "#22c55e",
    published:             "#22c55e",
    failed:                "#ef4444",
}

const STATUS_LABEL = {
    queued:                "Queued",
    researching:           "Researching",
    building_content_graph:"Building Content Graph",
    writing_script:        "Writing Script",
    planning_scenes:       "Planning Scenes",
    generating_images:     "Generating Images",
    generating_voice:      "Generating Voice",
    synthesising_audio:    "Synthesising Audio",
    assembling_video:      "Assembling Video",
    video_ready:           "Video Ready",
    generating_thumbnail:  "Generating Thumbnails",
    generating_seo:        "Generating SEO",
    awaiting_review:       "Awaiting Review",
    awaiting_publish:      "Ready to Publish",
    completed:             "Completed",
    published:             "Published",
    failed:                "Failed",
}

export function statusColor(s) { return STATUS_COLOR[s] ?? "#3b82f6" }
export function statusLabel(s) { return STATUS_LABEL[s] ?? "Generating" }

export function formatType(type) {
    if (!type) return ""
    return type
        .replace(/_/g, " ")
        .replace(/\b\w/g, c => c.toUpperCase())
}

export function formatDuration(seconds) {
    if (!seconds) return ""
    if (seconds < 60) return `${seconds} sec`
    if (seconds % 60 === 0) return `${seconds / 60} min`
    return `${Math.floor(seconds / 60)}m ${seconds % 60}s`
}

function TrashIcon({ color }) {
    return (
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="3 6 5 6 21 6" />
            <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
            <path d="M10 11v6" />
            <path d="M14 11v6" />
            <path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2" />
        </svg>
    )
}

function ProjectCard({ project, onClick, onDelete }) {
    const [confirmOpen, setConfirmOpen] = useState(false)

    const meta = [formatType(project.video_type), formatDuration(project.duration)]
        .filter(Boolean)
        .join(" • ")

    const inProgress = typeof project.progress === "number"
        && project.progress > 0
        && project.progress < 100
        && project.status !== "completed"
        && project.status !== "published"
        && project.status !== "failed"

    const openConfirm = (e) => {
        e.stopPropagation()
        setConfirmOpen(true)
    }

    return (
        <>
            <div
                onClick={onClick}
                style={{
                    background: "#141416",
                    borderRadius: "18px",
                    overflow: "hidden",
                    cursor: "pointer",
                    display: "flex",
                    flexDirection: "column",
                    boxShadow: "0 8px 24px rgba(0,0,0,0.10)",
                    transition: "transform 0.2s ease, box-shadow 0.2s ease",
                }}
                onMouseEnter={e => { e.currentTarget.style.transform = "translateY(-4px)"; e.currentTarget.style.boxShadow = "0 16px 32px rgba(0,0,0,0.16)" }}
                onMouseLeave={e => { e.currentTarget.style.transform = "translateY(0)"; e.currentTarget.style.boxShadow = "0 8px 24px rgba(0,0,0,0.10)" }}
            >
                <div style={{ position: "relative", width: "100%", aspectRatio: "4 / 3", flexShrink: 0 }}>
                    {project.thumbnail_url ? (
                        <img src={project.thumbnail_url} alt="" style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
                    ) : (
                        <div style={{ width: "100%", height: "100%", background: "linear-gradient(135deg, #2a2a2e, #1a1a1c)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "34px" }}>
                            🎬
                        </div>
                    )}
                    <div style={{
                        position: "absolute",
                        inset: 0,
                        background: "linear-gradient(to top, rgba(0,0,0,0.85) 0%, rgba(0,0,0,0.15) 55%, transparent 100%)",
                    }} />
                    <div style={{
                        position: "absolute",
                        bottom: "14px",
                        left: "16px",
                        right: "16px",
                        fontSize: "16px",
                        fontWeight: "700",
                        color: "#ffffff",
                        lineHeight: 1.3,
                        display: "-webkit-box",
                        WebkitLineClamp: 2,
                        WebkitBoxOrient: "vertical",
                        overflow: "hidden",
                    }}>
                        {project.topic}
                    </div>
                </div>

                <div style={{ padding: "14px 16px 16px 16px", display: "flex", flexDirection: "column", gap: "12px" }}>

                    {/* meta + badges on the left, delete icon fills the gap on the right */}
                    <div style={{ position: "relative" }}>
                        <div style={{ display: "flex", flexDirection: "column", gap: "10px", paddingRight: "40px" }}>
                            {meta && (
                                <div style={{ fontSize: "12.5px", color: "rgba(255,255,255,0.55)", fontWeight: "500" }}>
                                    {meta}
                                </div>
                            )}

                            <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                                <span style={{
                                    display: "inline-flex",
                                    alignItems: "center",
                                    gap: "6px",
                                    fontSize: "11.5px",
                                    fontWeight: "700",
                                    color: "#ffffff",
                                    background: "rgba(255,255,255,0.10)",
                                    padding: "6px 12px",
                                    borderRadius: "999px",
                                }}>
                                    <span style={{ width: "6px", height: "6px", borderRadius: "50%", background: statusColor(project.status), flexShrink: 0 }} />
                                    {statusLabel(project.status)}
                                </span>

                                {project.created_at && (
                                    <span style={{
                                        fontSize: "11.5px",
                                        fontWeight: "600",
                                        color: "rgba(255,255,255,0.55)",
                                        background: "rgba(255,255,255,0.07)",
                                        padding: "6px 12px",
                                        borderRadius: "999px",
                                    }}>
                                        {new Date(project.created_at).toLocaleDateString(undefined, { month: "short", day: "numeric" })}
                                    </span>
                                )}
                            </div>
                        </div>

                        {onDelete && (
                            <button
                                onClick={openConfirm}
                                title="Delete project"
                                style={{
                                    position: "absolute",
                                    top: "50%",
                                    right: 0,
                                    transform: "translateY(-50%)",
                                    width: "32px",
                                    height: "32px",
                                    borderRadius: "50%",
                                    background: "rgba(255,255,255,0.08)",
                                    border: "none",
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    cursor: "pointer",
                                    flexShrink: 0,
                                    transition: "background 0.15s ease",
                                }}
                                onMouseEnter={e => { e.currentTarget.style.background = "rgba(239,68,68,0.18)" }}
                                onMouseLeave={e => { e.currentTarget.style.background = "rgba(255,255,255,0.08)" }}
                            >
                                <TrashIcon color="rgba(255,255,255,0.6)" />
                            </button>
                        )}
                    </div>

                    {inProgress && (
                        <div style={{ background: "rgba(255,255,255,0.10)", borderRadius: "999px", height: "4px", overflow: "hidden" }}>
                            <div style={{ height: "100%", width: `${project.progress}%`, background: statusColor(project.status), borderRadius: "999px" }} />
                        </div>
                    )}

                    <button
                        onClick={onClick}
                        style={{
                            width: "100%",
                            padding: "11px",
                            fontSize: "13.5px",
                            fontWeight: "700",
                            color: "#0a0a0a",
                            background: "#ffffff",
                            border: "none",
                            borderRadius: "10px",
                            cursor: "pointer",
                            marginTop: "2px",
                        }}
                    >
                        Open Project
                    </button>
                </div>
            </div>

            {confirmOpen && (
                <DeleteConfirmModal
                    project={project}
                    onClose={() => setConfirmOpen(false)}
                    onDelete={onDelete}
                />
            )}
        </>
    )
}

function DeleteConfirmModal({ project, onClose, onDelete }) {
    const [input, setInput] = useState("")
    const [deleting, setDeleting] = useState(false)
    const [error, setError] = useState("")

    const requiredPhrase = `I want to delete ${project.topic}`
    const matches = input === requiredPhrase

    const handleOverlayClick = (e) => {
        if (e.target === e.currentTarget && !deleting) onClose()
    }

    const handleDelete = async () => {
        if (!matches || deleting) return
        setDeleting(true)
        setError("")
        try {
            await onDelete(project.project_id)
            onClose()
        } catch (e) {
            setError("Failed to delete project. Please try again.")
            setDeleting(false)
        }
    }

    return (
        <div
            onClick={handleOverlayClick}
            style={{
                position: "fixed",
                inset: 0,
                background: "rgba(0,0,0,0.6)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                zIndex: 1000,
                padding: "20px",
            }}
        >
            <div
                onClick={e => e.stopPropagation()}
                style={{
                    width: "100%",
                    maxWidth: "440px",
                    background: "#ffffff",
                    borderRadius: "16px",
                    padding: "26px",
                    boxShadow: "0 24px 60px rgba(0,0,0,0.35)",
                }}
            >
                <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "16px" }}>
                    <div style={{
                        width: "38px", height: "38px", borderRadius: "50%",
                        background: "rgba(239,68,68,0.12)",
                        display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
                    }}>
                        <TrashIcon color="#ef4444" />
                    </div>
                    <div style={{ fontSize: "17px", fontWeight: "700", color: "#1a1a1a" }}>Delete Project</div>
                </div>

                <p style={{ fontSize: "13.5px", color: "#555", lineHeight: 1.6, margin: "0 0 16px 0" }}>
                    This action <strong>cannot be undone</strong>. This will permanently delete the project and all of its
                    generated files — script, scenes, images, voice, video, thumbnails, and SEO data.
                </p>

                <p style={{ fontSize: "13px", color: "#555", margin: "0 0 8px 0" }}>
                    Please type <strong style={{ color: "#1a1a1a" }}>{requiredPhrase}</strong> to confirm.
                </p>

                <div style={{
                    fontSize: "12.5px",
                    fontFamily: "monospace",
                    color: "#888",
                    background: "#f5f5f5",
                    border: "1px solid #eaeaea",
                    borderRadius: "8px",
                    padding: "9px 12px",
                    marginBottom: "12px",
                    userSelect: "all",
                    wordBreak: "break-word",
                }}>
                    {requiredPhrase}
                </div>

                <input
                    autoFocus
                    value={input}
                    onChange={e => setInput(e.target.value)}
                    placeholder={requiredPhrase}
                    disabled={deleting}
                    style={{
                        width: "100%",
                        padding: "11px 14px",
                        fontSize: "13.5px",
                        border: matches ? "1.5px solid #ef4444" : "1.5px solid #ddd",
                        borderRadius: "10px",
                        outline: "none",
                        boxSizing: "border-box",
                        marginBottom: "8px",
                        fontFamily: "inherit",
                    }}
                />

                {error && (
                    <div style={{ fontSize: "12.5px", color: "#ef4444", marginBottom: "8px" }}>{error}</div>
                )}

                <div style={{ display: "flex", gap: "10px", marginTop: "10px" }}>
                    <button
                        onClick={onClose}
                        disabled={deleting}
                        style={{
                            flex: 1, padding: "11px", fontSize: "13.5px", fontWeight: "700",
                            color: "#1a1a1a", background: "#f3f3f3", border: "none",
                            borderRadius: "10px", cursor: deleting ? "not-allowed" : "pointer",
                        }}
                    >
                        Cancel
                    </button>
                    <button
                        onClick={handleDelete}
                        disabled={!matches || deleting}
                        style={{
                            flex: 1, padding: "11px", fontSize: "13.5px", fontWeight: "700",
                            color: "#fff",
                            background: matches ? "#ef4444" : "#f0a8a8",
                            border: "none", borderRadius: "10px",
                            cursor: (!matches || deleting) ? "not-allowed" : "pointer",
                            opacity: deleting ? 0.7 : 1,
                        }}
                    >
                        {deleting ? "Deleting..." : "Delete Forever"}
                    </button>
                </div>
            </div>
        </div>
    )
}

export default ProjectCard
