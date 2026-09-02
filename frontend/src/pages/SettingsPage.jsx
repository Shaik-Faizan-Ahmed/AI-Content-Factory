import { useState, useEffect } from "react"
import { useAuth } from "../context/AuthContext"
import { useSearchParams } from "react-router-dom"
import Navbar from "../components/Navbar"
import { getYouTubeStatus, connectYouTube, disconnectYouTube, getWordPressStatus, connectWordPress, disconnectWordPress } from "../services/platformService"

function SettingsPage() {
    const { user } = useAuth()
    const [searchParams, setSearchParams] = useSearchParams()

    const [ytStatus, setYtStatus] = useState({ connected: false, channel_name: "", channel_id: "" })
    const [ytLoading, setYtLoading] = useState(true)

    const [wpStatus, setWpStatus] = useState({ connected: false, display_name: "", site_url: "" })
    const [wpLoading, setWpLoading] = useState(true)

    useEffect(() => {
        const load = async () => {
            try {
                const data = await getYouTubeStatus()
                setYtStatus(data)
            } catch (e) {
                console.error(e)
            } finally {
                setYtLoading(false)
            }
        }
        load()
        if (searchParams.get("youtube") === "connected") {
            setSearchParams({})
        }
    }, [])

    useEffect(() => {
        const load = async () => {
            try {
                const data = await getWordPressStatus()
                setWpStatus(data)
            } catch (e) {
                console.error(e)
            } finally {
                setWpLoading(false)
            }
        }
        load()
    }, [])

    const handleWordPressDisconnect = async () => {
        try {
            await disconnectWordPress()
            setWpStatus({ connected: false, display_name: "", site_url: "" })
        } catch (e) {
            console.error(e)
        }
    }

    const handleYouTubeConnect = async () => {
        try {
            const url = await connectYouTube()
            window.location.href = url
        } catch (e) {
            console.error(e)
        }
    }

    const handleYouTubeDisconnect = async () => {
        try {
            await disconnectYouTube()
            setYtStatus({ connected: false, channel_name: "", channel_id: "" })
        } catch (e) {
            console.error(e)
        }
    }

    return (
        <div style={{ minHeight: "100vh", background: "#f8f8f8", fontFamily: "system-ui, -apple-system, sans-serif" }}>
            <Navbar />
            <div style={{ height: "56px" }} />

            <div style={{ maxWidth: "760px", margin: "0 auto", padding: "48px 24px" }}>

                <h1 style={{ fontSize: "28px", fontWeight: "700", color: "rgb(12,12,12)", margin: "0 0 4px 0", letterSpacing: "-0.5px" }}>
                    Settings
                </h1>
                <p style={{ fontSize: "14px", color: "rgb(130,130,130)", margin: "0 0 40px 0" }}>
                    Manage your account and connected platforms.
                </p>

                <Section title="Profile">
                    <Row label="Name"  value={user?.name  || "—"} />
                    <Row label="Email" value={user?.email || "—"} />
                </Section>

                <Section title="Connected Platforms">

                    <PlatformRow
                        name="YouTube"
                        description={
                            ytStatus.connected && ytStatus.channel_name
                                ? `Connected to: ${ytStatus.channel_name}`
                                : "Publish videos directly to your YouTube channel."
                        }
                        connected={ytStatus.connected}
                        loading={ytLoading}
                        onConnect={handleYouTubeConnect}
                        onDisconnect={handleYouTubeDisconnect}
                        icon="▶"
                        iconBg="#FF0000"
                    />

                    <WordPressRow
                        status={wpStatus}
                        loading={wpLoading}
                        onConnected={setWpStatus}
                        onDisconnect={handleWordPressDisconnect}
                    />

                    <PlatformRow
                        name="Instagram"
                        description="Publish Reels and videos to your Instagram account."
                        connected={false}
                        comingSoon
                        icon="◉"
                        iconBg="linear-gradient(135deg, #f09433 0%, #e6683c 25%, #dc2743 50%, #cc2366 75%, #bc1888 100%)"
                    />

                    <PlatformRow
                        name="TikTok"
                        description="Publish videos to your TikTok account."
                        connected={false}
                        comingSoon
                        icon="♪"
                        iconBg="#000000"
                    />

                    <PlatformRow
                        name="Facebook"
                        description="Publish videos to your Facebook Page."
                        connected={false}
                        comingSoon
                        icon="f"
                        iconBg="#1877F2"
                    />

                </Section>
            </div>
        </div>
    )
}

function Section({ title, children }) {
    return (
        <div style={{ marginBottom: "40px" }}>
            <h2 style={{ fontSize: "13px", fontWeight: "700", color: "rgb(100,100,100)", letterSpacing: "0.08em", textTransform: "uppercase", margin: "0 0 16px 0" }}>
                {title}
            </h2>
            <div style={{ background: "#ffffff", border: "1px solid rgb(230,230,230)", borderRadius: "12px", overflow: "hidden" }}>
                {children}
            </div>
        </div>
    )
}

function Row({ label, value }) {
    return (
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "16px 20px", borderBottom: "1px solid rgb(240,240,240)" }}>
            <span style={{ fontSize: "14px", color: "rgb(80,80,80)", fontWeight: "500" }}>{label}</span>
            <span style={{ fontSize: "14px", color: "rgb(12,12,12)", fontWeight: "500" }}>{value}</span>
        </div>
    )
}

function PlatformRow({ name, description, connected, loading, onConnect, onDisconnect, icon, iconBg, comingSoon }) {
    return (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "16px 20px", borderBottom: "1px solid rgb(240,240,240)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "14px" }}>
                <div style={{ width: "40px", height: "40px", borderRadius: "10px", background: iconBg, display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: "16px", fontWeight: "700", flexShrink: 0 }}>
                    {icon}
                </div>
                <div>
                    <div style={{ fontSize: "14px", fontWeight: "600", color: "rgb(12,12,12)" }}>
                        {name}
                        {comingSoon && (
                            <span style={{ marginLeft: "8px", fontSize: "10px", fontWeight: "600", color: "rgb(130,130,130)", background: "rgb(240,240,240)", borderRadius: "4px", padding: "2px 6px", letterSpacing: "0.04em" }}>
                                COMING SOON
                            </span>
                        )}
                    </div>
                    <div style={{ fontSize: "12px", color: "rgb(130,130,130)", marginTop: "2px" }}>{description}</div>
                </div>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: "10px", flexShrink: 0 }}>
                {!comingSoon && !loading && (
                    <>
                        {connected && (
                            <span style={{ fontSize: "12px", color: "#2f9e44", fontWeight: "600" }}>✓ Connected</span>
                        )}
                        <button
                            onClick={connected ? onDisconnect : onConnect}
                            style={{
                                padding: "7px 16px",
                                fontSize: "12.5px",
                                fontWeight: "600",
                                color: connected ? "#c0392b" : "rgb(12,12,12)",
                                background: "transparent",
                                border: `1px solid ${connected ? "#f5c6cb" : "rgb(200,200,200)"}`,
                                borderRadius: "999px",
                                cursor: "pointer",
                                whiteSpace: "nowrap",
                            }}
                        >
                            {connected ? "Disconnect" : "Connect"}
                        </button>
                    </>
                )}
                {loading && <span style={{ fontSize: "12px", color: "#aaa" }}>Loading...</span>}
            </div>
        </div>
    )
}

function WordPressRow({ status, loading, onConnected, onDisconnect }) {
    const [expanded, setExpanded] = useState(false)
    const [siteUrl, setSiteUrl] = useState("")
    const [username, setUsername] = useState("")
    const [appPassword, setAppPassword] = useState("")
    const [connecting, setConnecting] = useState(false)
    const [error, setError] = useState("")

    const inputStyle = {
        width: "100%",
        boxSizing: "border-box",
        padding: "9px 12px",
        fontSize: "13px",
        fontFamily: "inherit",
        color: "rgb(12,12,12)",
        background: "#fff",
        border: "1px solid rgb(220,220,220)",
        borderRadius: "8px",
        outline: "none",
    }

    const canSubmit = siteUrl.trim() && username.trim() && appPassword.trim() && !connecting

    const handleConnect = async () => {
        if (!canSubmit) return
        setConnecting(true)
        setError("")
        try {
            const result = await connectWordPress(siteUrl.trim(), username.trim(), appPassword.trim())
            onConnected({ connected: true, display_name: result.display_name, site_url: result.site_url })
            setExpanded(false)
            setSiteUrl(""); setUsername(""); setAppPassword("")
        } catch (e) {
            setError(e?.response?.data?.detail ?? "Couldn't connect. Check your credentials and try again.")
        } finally {
            setConnecting(false)
        }
    }

    return (
        <div style={{ borderBottom: "1px solid rgb(240,240,240)" }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "16px 20px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "14px" }}>
                    <div style={{ width: "40px", height: "40px", borderRadius: "10px", background: "#21759b", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontSize: "16px", fontWeight: "700", flexShrink: 0 }}>
                        W
                    </div>
                    <div>
                        <div style={{ fontSize: "14px", fontWeight: "600", color: "rgb(12,12,12)" }}>WordPress</div>
                        <div style={{ fontSize: "12px", color: "rgb(130,130,130)", marginTop: "2px" }}>
                            {status.connected
                                ? `Connected as ${status.display_name} on ${status.site_url}`
                                : "Publish blog posts directly to your WordPress site."}
                        </div>
                    </div>
                </div>

                <div style={{ display: "flex", alignItems: "center", gap: "10px", flexShrink: 0 }}>
                    {!loading && (
                        <>
                            {status.connected && (
                                <span style={{ fontSize: "12px", color: "#2f9e44", fontWeight: "600" }}>✓ Connected</span>
                            )}
                            <button
                                onClick={() => status.connected ? onDisconnect() : setExpanded(prev => !prev)}
                                style={{
                                    padding: "7px 16px",
                                    fontSize: "12.5px",
                                    fontWeight: "600",
                                    color: status.connected ? "#c0392b" : "rgb(12,12,12)",
                                    background: "transparent",
                                    border: `1px solid ${status.connected ? "#f5c6cb" : "rgb(200,200,200)"}`,
                                    borderRadius: "999px",
                                    cursor: "pointer",
                                    whiteSpace: "nowrap",
                                }}
                            >
                                {status.connected ? "Disconnect" : (expanded ? "Cancel" : "Configure")}
                            </button>
                        </>
                    )}
                    {loading && <span style={{ fontSize: "12px", color: "#aaa" }}>Loading...</span>}
                </div>
            </div>

            {expanded && !status.connected && (
                <div style={{ padding: "0 20px 20px 20px" }}>
                    <div style={{ background: "rgb(250,250,250)", border: "1px solid rgb(235,235,235)", borderRadius: "10px", padding: "16px", display: "flex", flexDirection: "column", gap: "10px" }}>
                        <div>
                            <label style={{ fontSize: "11.5px", fontWeight: "600", color: "rgb(100,100,100)", display: "block", marginBottom: "5px" }}>Site URL</label>
                            <input value={siteUrl} onChange={e => setSiteUrl(e.target.value)} placeholder="https://yourblog.com" style={inputStyle} />
                        </div>
                        <div>
                            <label style={{ fontSize: "11.5px", fontWeight: "600", color: "rgb(100,100,100)", display: "block", marginBottom: "5px" }}>Username</label>
                            <input value={username} onChange={e => setUsername(e.target.value)} placeholder="your WordPress username" style={inputStyle} />
                        </div>
                        <div>
                            <label style={{ fontSize: "11.5px", fontWeight: "600", color: "rgb(100,100,100)", display: "block", marginBottom: "5px" }}>Application Password</label>
                            <input type="password" value={appPassword} onChange={e => setAppPassword(e.target.value)} placeholder="xxxx xxxx xxxx xxxx xxxx xxxx" style={inputStyle} />
                            <div style={{ fontSize: "11px", color: "rgb(150,150,150)", marginTop: "5px" }}>
                                Generate one in WP Admin → Users → Profile → Application Passwords.
                            </div>
                        </div>

                        {error && (
                            <div style={{ fontSize: "12px", color: "#c0392b", background: "rgba(192,57,43,0.08)", border: "1px solid rgba(192,57,43,0.2)", borderRadius: "8px", padding: "8px 10px" }}>
                                {error}
                            </div>
                        )}

                        <button
                            onClick={handleConnect}
                            disabled={!canSubmit}
                            style={{
                                marginTop: "4px",
                                padding: "10px",
                                fontSize: "13px",
                                fontWeight: "700",
                                color: "#fff",
                                background: canSubmit ? "rgb(12,12,12)" : "#ccc",
                                border: "none",
                                borderRadius: "8px",
                                cursor: canSubmit ? "pointer" : "not-allowed",
                            }}
                        >
                            {connecting ? "Connecting..." : "Connect"}
                        </button>
                    </div>
                </div>
            )}
        </div>
    )
}

export default SettingsPage
