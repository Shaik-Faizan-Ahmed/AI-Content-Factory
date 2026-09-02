import { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import ProjectCard from "../components/ProjectCard"
import { getProjects, deleteProject } from "../services/projectService"

const FILTERS = ["All", "Queued", "Generating", "Completed", "Failed"]

export default function ProjectsPage() {
    const navigate = useNavigate()
    const [projects, setProjects] = useState([])
    const [loading, setLoading] = useState(true)
    const [filter, setFilter] = useState("All")
    const [search, setSearch] = useState("")

    useEffect(() => {
        const load = async () => {
            try {
                const data = await getProjects()
                setProjects(data.reverse())
            } catch (e) {
                console.error(e)
            } finally {
                setLoading(false)
            }
        }
        load()
        const interval = setInterval(load, 10000)
        return () => clearInterval(interval)
    }, [])

    const handleDelete = async (projectId) => {
        await deleteProject(projectId)
        setProjects(prev => prev.filter(p => p.project_id !== projectId))
    }

    const filtered = projects.filter(p => {
        const matchSearch = p.topic.toLowerCase().includes(search.toLowerCase())
        if (!matchSearch) return false
        if (filter === "All") return true
        if (filter === "Queued") return p.status === "queued"
        if (filter === "Completed") return p.status === "completed" || p.status === "published"
        if (filter === "Failed") return p.status === "failed"
        if (filter === "Generating") return !["queued", "completed", "published", "failed"].includes(p.status)
        return true
    })

    return (
        <div style={{ fontFamily: "system-ui, -apple-system, sans-serif", margin: 0, padding: 0, background: "#fff", minHeight: "100vh" }}>
            <Navbar />
            <div style={{ height: "56px" }} />

            <div style={{ maxWidth: "1400px", margin: "0 auto", padding: "40px 40px" }}>

                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "32px" }}>
                    <h1 style={{ fontSize: "26px", fontWeight: "700", color: "#1a1a1a", margin: 0 }}>Projects</h1>
                    <button
                        onClick={() => navigate("/generate")}
                        style={{ padding: "10px 20px", fontSize: "13.5px", fontWeight: "700", color: "#fff", background: "#1a1a1a", border: "none", borderRadius: "10px", cursor: "pointer" }}
                    >
                        + New Project
                    </button>
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "28px" }}>
                    <input
                        value={search}
                        onChange={e => setSearch(e.target.value)}
                        placeholder="Search projects..."
                        style={{ flex: 1, maxWidth: "340px", padding: "10px 14px", fontSize: "14px", fontFamily: "inherit", background: "#f7f7f7", border: "1px solid #e5e5e5", borderRadius: "10px", outline: "none" }}
                    />
                    <div style={{ display: "flex", gap: "8px" }}>
                        {FILTERS.map(f => (
                            <button
                                key={f}
                                onClick={() => setFilter(f)}
                                style={{ padding: "8px 16px", fontSize: "13px", fontWeight: "600", color: filter === f ? "#fff" : "#1a1a1a", background: filter === f ? "#1a1a1a" : "#f3f3f3", border: "none", borderRadius: "999px", cursor: "pointer" }}
                            >
                                {f}
                            </button>
                        ))}
                    </div>
                </div>

                {loading ? (
                    <div style={{ color: "#aaa", fontSize: "15px" }}>Loading...</div>
                ) : filtered.length === 0 ? (
                    <div style={{ color: "#aaa", fontSize: "15px" }}>No projects found.</div>
                ) : (
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))", gap: "24px" }}>
                        {filtered.map(p => (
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
    )
}
