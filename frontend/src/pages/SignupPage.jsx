import { useState, useRef, useEffect } from "react"
import { useNavigate, Link } from "react-router-dom"
import { useAuth } from "../context/AuthContext"
import { signup as signupAPI } from "../services/authService"

function SignupPage() {
    const navigate = useNavigate()
    const { login } = useAuth()

    const [name, setName] = useState("")
    const [email, setEmail] = useState("")
    const [password, setPassword] = useState("")
    const [error, setError] = useState("")
    const [loading, setLoading] = useState(false)

    // hero video logic
    const [videos, setVideos] = useState([])
    const [currentIndex, setCurrentIndex] = useState(0)
    const videoRef = useRef(null)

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

    const handleVideoEnded = () => {
        setCurrentIndex(prev => (prev + 1) % videos.length)
    }

    const currentSrc = videos.length > 0 ? `/videos/hero/${videos[currentIndex]}` : null

    const handleSubmit = async (e) => {
        e.preventDefault()
        setError("")
        if (password.length < 6) {
            setError("Password must be at least 6 characters.")
            return
        }
        setLoading(true)
        try {
            const data = await signupAPI({ name, email, password })
            login(data.token, { user_id: data.user_id, email: data.email, name: data.name })
            navigate("/dashboard")
        } catch (err) {
            setError(err?.response?.data?.detail || "Could not create account. Try again.")
        } finally {
            setLoading(false)
        }
    }

    return (
        <div style={{ display: "flex", height: "100vh", fontFamily: "system-ui, -apple-system, sans-serif" }}>

            {/* ── LEFT: FORM ── */}
            <div style={{
                width: "50%",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                background: "#ffffff",
                padding: "60px 48px",
                boxSizing: "border-box",
            }}>
                <div style={{ width: "100%", maxWidth: "360px" }}>

                    {/* Logo */}
                    <div
                        onClick={() => navigate("/")}
                        style={{ fontWeight: "700", fontSize: "22px", color: "rgb(12,12,12)", letterSpacing: "-0.5px", cursor: "pointer", marginBottom: "48px", userSelect: "none" }}
                    >
                        nova
                    </div>

                    <h1 style={{ fontSize: "28px", fontWeight: "700", color: "rgb(12,12,12)", margin: "0 0 6px 0", letterSpacing: "-0.5px" }}>
                        Create your account
                    </h1>
                    <p style={{ fontSize: "14px", color: "rgb(120,120,120)", margin: "0 0 36px 0" }}>
                        Start building your AI content studio today.
                    </p>

                    <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "16px" }}>

                        <div>
                            <label style={labelStyle}>NAME</label>
                            <input
                                type="text"
                                value={name}
                                onChange={e => setName(e.target.value)}
                                placeholder="Your name"
                                style={inputStyle}
                            />
                        </div>

                        <div>
                            <label style={labelStyle}>EMAIL</label>
                            <input
                                type="email"
                                value={email}
                                onChange={e => setEmail(e.target.value)}
                                required
                                placeholder="you@example.com"
                                style={inputStyle}
                            />
                        </div>

                        <div>
                            <label style={labelStyle}>PASSWORD</label>
                            <input
                                type="password"
                                value={password}
                                onChange={e => setPassword(e.target.value)}
                                required
                                placeholder="••••••••"
                                style={inputStyle}
                            />
                        </div>

                        {error && (
                            <div style={{ fontSize: "13px", color: "#c0392b", background: "#fdf0f0", border: "1px solid #f5c6cb", borderRadius: "8px", padding: "10px 14px" }}>
                                {error}
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading}
                            style={{
                                width: "100%",
                                padding: "12px",
                                fontSize: "14px",
                                fontWeight: "600",
                                color: "#fff",
                                background: loading ? "rgb(100,100,100)" : "rgb(12,12,12)",
                                border: "none",
                                borderRadius: "8px",
                                cursor: loading ? "not-allowed" : "pointer",
                                marginTop: "4px",
                                transition: "background 0.2s",
                            }}
                        >
                            {loading ? "Creating account..." : "Create Account"}
                        </button>

                    </form>

                    <p style={{ fontSize: "13px", color: "rgb(120,120,120)", marginTop: "28px", textAlign: "center" }}>
                        Already have an account?{" "}
                        <Link to="/login" style={{ color: "rgb(12,12,12)", fontWeight: "600", textDecoration: "none" }}>
                            Sign In
                        </Link>
                    </p>

                </div>
            </div>

            {/* ── RIGHT: HERO VIDEOS ── */}
            <div style={{
                width: "50%",
                position: "relative",
                overflow: "hidden",
                background: "#071e30",
            }}>
                {currentSrc && (
                    <video
                        ref={videoRef}
                        key={currentIndex}
                        autoPlay
                        muted
                        playsInline
                        onEnded={handleVideoEnded}
                        style={{
                            position: "absolute",
                            inset: 0,
                            width: "100%",
                            height: "100%",
                            objectFit: "cover",
                        }}
                    >
                        <source src={currentSrc} type="video/mp4" />
                    </video>
                )}
                <div style={{ position: "absolute", inset: 0, background: "rgba(5,15,28,0.30)" }} />
                <div style={{
                    position: "absolute",
                    bottom: "48px",
                    left: "48px",
                    right: "48px",
                    zIndex: 2,
                }}>
                    <h2 style={{
                        fontSize: "clamp(28px, 3vw, 42px)",
                        fontWeight: "700",
                        color: "#ffffff",
                        lineHeight: 1.1,
                        letterSpacing: "-1px",
                        margin: "0 0 12px 0",
                    }}>
                        Your AI Content<br />Studio Awaits
                    </h2>
                    <p style={{ fontSize: "15px", color: "rgba(255,255,255,0.75)", margin: 0, lineHeight: 1.5 }}>
                        Research. Write. Generate. Publish.<br />All from a single idea.
                    </p>
                </div>
            </div>

        </div>
    )
}

const labelStyle = {
    fontSize: "12px",
    fontWeight: "600",
    color: "rgb(60,60,60)",
    letterSpacing: "0.04em",
    display: "block",
    marginBottom: "6px",
}

const inputStyle = {
    width: "100%",
    padding: "11px 14px",
    fontSize: "14px",
    color: "rgb(12,12,12)",
    background: "#fafafa",
    border: "1px solid rgb(220,220,220)",
    borderRadius: "8px",
    outline: "none",
    boxSizing: "border-box",
    fontFamily: "inherit",
}

export default SignupPage
