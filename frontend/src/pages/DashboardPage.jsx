import { useEffect, useState, useRef } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import ProjectCard from "../components/ProjectCard"
import { getProjects, deleteProject } from "../services/projectService"

const QUICK_START = [
    { key: "education",   label: "Education",            videoType: "educational",    style: "realistic",          img: "https://images.unsplash.com/photo-1503676260728-1c00da094a0b?w=700&q=80&auto=format&fit=crop" },
    { key: "news",        label: "News",                  videoType: "news",           style: "realistic",          img: "https://images.unsplash.com/photo-1504711434969-e33886168f5c?w=700&q=80&auto=format&fit=crop" },
    { key: "product_ad",  label: "Product Advertisement", videoType: "product_ad",     style: "product_commercial", img: "https://images.unsplash.com/photo-1556742049-0cfed4f6a45d?w=700&q=80&auto=format&fit=crop" },
    { key: "shorts_reels", label: "Brainrot Shorts",        videoType: "brainrot", style: "cinematic",          img: "https://images.unsplash.com/photo-1598550476439-6847785fcea6?w=700&q=80&auto=format&fit=crop" },
]

function DashboardPage() {
    const navigate = useNavigate()
    const [videos, setVideos] = useState([])
    const [currentIndex, setCurrentIndex] = useState(0)
    const videoRef = useRef(null)
    const [projects, setProjects] = useState([])

    useEffect(() => {
        fetch("/videos/hero/manifest.json")
            .then(r => r.json())
            .then(files => setVideos(files))
            .catch(() => {})
    }, [])

    useEffect(() => {
        const vid = videoRef.current
        if (!vid || videos.length === 0) return
        vid.load()
        vid.play().catch(() => {})
    }, [currentIndex, videos])

    const handleVideoEnded = () => setCurrentIndex(prev => (prev + 1) % videos.length)
    const currentSrc = videos.length > 0 ? `/videos/hero/${videos[currentIndex]}` : null

    useEffect(() => {
        const load = async () => {
            try { const data = await getProjects(); setProjects([...data].reverse()) }
            catch (e) { console.error(e) }
        }
        load()
        const iv = setInterval(load, 10000)
        return () => clearInterval(iv)
    }, [])

    const handleDelete = async (projectId) => {
        await deleteProject(projectId)
        setProjects(prev => prev.filter(p => p.project_id !== projectId))
    }

    const recentProjects = projects.slice(0, 6)

    return (
        <div style={{ fontFamily: "system-ui, -apple-system, sans-serif", margin: 0, padding: 0, background: "#fff" }}>

            <Navbar />
            <div style={{ height: "56px", flexShrink: 0 }} />

            {/* ━━ SECTION 1 — HERO + QUICK START (first viewport) ━━━━━━━━━━━━ */}
            <div style={{ height: "calc(100vh - 56px)", display: "flex", flexDirection: "column", overflow: "hidden", padding: "16px", gap: "16px", boxSizing: "border-box" }}>

                <div style={{ position: "relative", width: "100%", flex: "0 0 42%", overflow: "hidden", background: "#071e30", borderRadius: "14px", display: "flex", alignItems: "center", justifyContent: "center", boxSizing: "border-box" }}>

                    {currentSrc && (
                        <video ref={videoRef} key={currentIndex} autoPlay muted playsInline onEnded={handleVideoEnded}
                            style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", zIndex: 0 }}>
                            <source src={currentSrc} type="video/mp4" />
                        </video>
                    )}
                    <div style={{ position: "absolute", inset: 0, background: "rgba(5,15,28,0.55)", zIndex: 1, pointerEvents: "none" }} />

                    <div style={{ position: "relative", zIndex: 2, display: "flex", flexDirection: "column", alignItems: "center", gap: "24px" }}>
                        <h1 style={{ fontSize: "clamp(22px, 2.8vw, 38px)", fontWeight: "700", color: "#fff", margin: 0, letterSpacing: "-1px", textAlign: "center" }}>
                            What are we creating today?
                        </h1>
                        <button onClick={() => navigate("/generate")}
                            style={{ display: "flex", alignItems: "center", gap: "10px", padding: "13px 30px", fontSize: "15px", fontWeight: "600", color: "#fff", background: "rgba(255,255,255,0.12)", border: "1px solid rgba(255,255,255,0.35)", borderRadius: "999px", cursor: "pointer", backdropFilter: "blur(14px)", WebkitBackdropFilter: "blur(14px)" }}
                            onMouseEnter={e => e.currentTarget.style.background = "rgba(255,255,255,0.2)"}
                            onMouseLeave={e => e.currentTarget.style.background = "rgba(255,255,255,0.12)"}
                        >
                            <span style={{ width: "24px", height: "24px", borderRadius: "50%", background: "rgba(255,255,255,0.18)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "16px" }}>+</span>
                            Generate New Video
                        </button>
                    </div>
                </div>

                <div style={{ flex: 1, display: "flex", flexDirection: "column", minHeight: 0 }}>
                    <div style={{ fontSize: "11px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase", color: "#999", marginBottom: "10px" }}>Quick Start</div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "12px", flex: 1 }}>
                        {QUICK_START.map(qs => (
                            <button key={qs.key} onClick={() => navigate(`/generate?type=${qs.videoType}&style=${qs.style}`)}
                                style={{ position: "relative", padding: 0, border: "none", borderRadius: "10px", cursor: "pointer", overflow: "hidden", textAlign: "left" }}>
                                <div style={{ position: "absolute", inset: 0, backgroundImage: `url(${qs.img})`, backgroundSize: "cover", backgroundPosition: "center", transition: "transform 0.3s ease" }}
                                    onMouseEnter={e => e.currentTarget.style.transform = "scale(1.05)"}
                                    onMouseLeave={e => e.currentTarget.style.transform = "scale(1)"} />
                                <div style={{ position: "absolute", inset: 0, background: "linear-gradient(to top, rgba(0,0,0,0.65) 0%, rgba(0,0,0,0.05) 100%)" }} />
                                <div style={{ position: "absolute", bottom: "12px", left: "14px", fontSize: "14px", fontWeight: "700", color: "#fff" }}>{qs.label}</div>
                            </button>
                        ))}
                    </div>
                </div>

                <div style={{ display: "flex", justifyContent: "center", paddingTop: "4px" }}>
                    <div style={{ fontSize: "11px", fontWeight: "600", color: "#bbb", display: "flex", alignItems: "center", gap: "6px" }}>
                        Scroll for recent projects <span style={{ fontSize: "13px" }}>↓</span>
                    </div>
                </div>
            </div>

            {/* ━━ SECTION 2 — RECENT PROJECTS (its own page on scroll) ━━━━━━━━ */}
            <div style={{ minHeight: "100vh", background: "#fafafa", boxSizing: "border-box", padding: "64px 40px", borderTop: "1px solid #ececec" }}>
                <div style={{ maxWidth: "1320px", margin: "0 auto" }}>

                    <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: "32px" }}>
                        <h2 style={{ fontSize: "22px", fontWeight: "700", color: "#1a1a1a", margin: 0 }}>Recent Projects</h2>
                        <button onClick={() => navigate("/projects")} style={{ fontSize: "12.5px", fontWeight: "700", color: "#1a1a1a", background: "none", border: "none", cursor: "pointer", letterSpacing: "0.03em" }}>View All →</button>
                    </div>

                    {recentProjects.length === 0 ? (
                        <div style={{ color: "#aaa", fontSize: "14px", padding: "40px 0" }}>No projects yet. Generate one!</div>
                    ) : (
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "24px" }}>
                            {recentProjects.map(p => (
                                <ProjectCard
                                    key={p.project_id}
                                    project={p}
                                    onClick={() => navigate(`/projects/${p.project_id}`)}
                                    onDelete={handleDelete}
                                />
                            ))}
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}

export default DashboardPage
