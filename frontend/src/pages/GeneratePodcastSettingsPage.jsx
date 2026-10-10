import { useState, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import Navbar from "../components/Navbar"
import { useProjectConfig } from "../context/ProjectConfigContext"
import { useBrandProfile } from "../context/BrandProfileContext"

const VOICES = [
    { name: "Narrator",   tag: "Standard"  },
    { name: "Male",       tag: "Standard"  },
    { name: "Female",     tag: "Standard"  },
    { name: "Energetic",  tag: "Character" },
    { name: "Corporate",  tag: "Character" },
    { name: "Funny",      tag: "Character" },
]

const CONVERSATION_STYLES = [
    {
        key: "casual",
        label: "Casual Banter",
        desc: "Short punchy exchanges. Hosts react naturally, finish each other's thoughts.",
        icon: "💬",
    },
    {
        key: "interview",
        label: "Structured Interview",
        desc: "Host 1 asks questions, Host 2 gives detailed answers. Deep-dive format.",
        icon: "🎙",
    },
    {
        key: "storytelling",
        label: "Storytelling",
        desc: "Longer turns, vivid language. Hosts build a narrative together. Great for creative topics.",
        icon: "📖",
    },
    {
        key: "debate",
        label: "Debate",
        desc: "Hosts take opposing positions and challenge each other with evidence.",
        icon: "⚖️",
    },
]

const DURATIONS = [
    { label: "2 min",  value: 120  },
    { label: "5 min",  value: 300  },
    { label: "10 min", value: 600  },
    { label: "20 min", value: 1200 },
    { label: "30 min", value: 1800 },
]

function SectionLabel({ children }) {
    return (
        <div style={{
            fontSize: "11px", fontWeight: "800", letterSpacing: "0.08em",
            textTransform: "uppercase", color: "#999", marginBottom: "14px",
        }}>
            {children}
        </div>
    )
}

function GroupCard({ title, children }) {
    return (
        <div style={{
            background: "#fbfbfb", border: "1px solid #ececec",
            borderRadius: "16px", padding: "22px 20px", marginBottom: "20px",
        }}>
            <div style={{
                fontSize: "12px", fontWeight: "800", letterSpacing: "0.06em",
                textTransform: "uppercase", color: "#1a1a1a", marginBottom: "20px",
            }}>
                {title}
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
                {children}
            </div>
        </div>
    )
}

function PillOption({ active, onClick, children }) {
    return (
        <button
            onClick={onClick}
            style={{
                padding: "9px 16px", fontSize: "13px", fontWeight: "600",
                color: active ? "#fff" : "#1a1a1a",
                background: active ? "#1a1a1a" : "#f3f3f3",
                border: active ? "1px solid #1a1a1a" : "1px solid #e5e5e5",
                borderRadius: "999px", cursor: "pointer",
                transition: "all 0.15s ease", whiteSpace: "nowrap",
            }}
        >
            {children}
        </button>
    )
}

function VoicePicker({ label, value, onChange }) {
    const [open, setOpen] = useState(false)
    const [search, setSearch] = useState("")
    const filtered = VOICES.filter(v => v.name.toLowerCase().includes(search.toLowerCase()))

    const playPreview = async (voiceName) => {
        try {
            const token = localStorage.getItem("auth_token")
            const res = await fetch(
                `http://127.0.0.1:8000/voice/preview/${voiceName.toLowerCase()}`,
                { headers: { Authorization: `Bearer ${token}` } }
            )
            const blob = await res.blob()
            const url = URL.createObjectURL(blob)
            const audio = new Audio(url)
            audio.play()
            audio.onended = () => URL.revokeObjectURL(url)
        } catch (e) { console.error(e) }
    }

    return (
        <div>
            <div style={{ fontSize: "11px", fontWeight: "700", color: "#888", marginBottom: "8px" }}>
                {label}
            </div>
            <button
                onClick={() => setOpen(o => !o)}
                style={{
                    display: "flex", alignItems: "center", justifyContent: "space-between",
                    width: "100%", boxSizing: "border-box",
                    padding: "11px 14px", fontSize: "13.5px", fontWeight: "600",
                    color: "#1a1a1a", background: "#fff",
                    border: "1px solid #e5e5e5", borderRadius: "10px", cursor: "pointer",
                }}
            >
                {value.charAt(0).toUpperCase() + value.slice(1)}
                <span style={{ fontSize: "12px", color: "#999", transform: open ? "rotate(180deg)" : "none", transition: "transform 0.2s" }}>⌄</span>
            </button>

            {open && (
                <div style={{ marginTop: "8px", border: "1px solid #e5e5e5", borderRadius: "10px", overflow: "hidden", background: "#fff" }}>
                    <input
                        type="text"
                        value={search}
                        onChange={e => setSearch(e.target.value)}
                        placeholder="Search voices..."
                        autoFocus
                        style={{
                            width: "100%", boxSizing: "border-box",
                            padding: "11px 14px", fontSize: "13px",
                            fontFamily: "inherit", background: "#f7f7f7",
                            border: "none", borderBottom: "1px solid #e5e5e5", outline: "none",
                        }}
                    />
                    {filtered.map(v => {
                        const active = value === v.name.toLowerCase()
                        return (
                            <div
                                key={v.name}
                                onClick={() => { onChange(v.name.toLowerCase()); setOpen(false); setSearch("") }}
                                style={{
                                    display: "flex", alignItems: "center", justifyContent: "space-between",
                                    padding: "10px 14px",
                                    background: active ? "#1a1a1a" : "#fff",
                                    cursor: "pointer",
                                    borderBottom: "1px solid #f0f0f0",
                                }}
                            >
                                <div>
                                    <div style={{ fontSize: "13.5px", fontWeight: "600", color: active ? "#fff" : "#1a1a1a" }}>
                                        {v.name}
                                    </div>
                                    <div style={{ fontSize: "11px", color: active ? "rgba(255,255,255,0.6)" : "#999" }}>
                                        {v.tag}
                                    </div>
                                </div>
                                <button
                                    onClick={e => { e.stopPropagation(); playPreview(v.name) }}
                                    style={{
                                        fontSize: "11px", fontWeight: "600", padding: "5px 10px",
                                        borderRadius: "999px", border: "1px solid",
                                        borderColor: active ? "rgba(255,255,255,0.4)" : "#ccc",
                                        background: "transparent",
                                        color: active ? "#fff" : "#1a1a1a", cursor: "pointer",
                                    }}
                                >
                                    ▶ Preview
                                </button>
                            </div>
                        )
                    })}
                </div>
            )}
        </div>
    )
}

export default function GeneratePodcastSettingsPage() {
    const navigate = useNavigate()
    const { config, updatePodcastSettings } = useProjectConfig()
    const { profile } = useBrandProfile()
    const ps = config.podcastSettings

    const [numHosts,          setNumHosts]          = useState(ps.numHosts)
    const [hostVoices,        setHostVoices]        = useState(
        ps.hostVoices.length >= ps.numHosts
            ? ps.hostVoices
            : [...ps.hostVoices, "energetic", "male"].slice(0, ps.numHosts)
    )
    const [duration,          setDuration]          = useState(ps.duration)
    const [conversationStyle, setConversationStyle] = useState(ps.conversationStyle)
    const [scriptMode,        setScriptMode]        = useState(ps.customScript ? "custom" : "auto")
    const [customScript,      setCustomScript]      = useState(ps.customScript || "")
    const [includeBrandOpening, setIncludeBrandOpening] = useState(ps.includeBrandOpening !== false)
    const [includeBrandClosing, setIncludeBrandClosing] = useState(ps.includeBrandClosing !== false)
    const hasBrandOpening = !!profile.podcast?.opening_instruction?.trim()
    const hasBrandClosing = !!profile.podcast?.closing_instruction?.trim()

    useEffect(() => {
        if (ps.configured) return
        const voices = [profile.podcast?.host_voice_1 || "narrator", profile.podcast?.host_voice_2 || "energetic", "male"]
        setHostVoices(voices.slice(0, numHosts))
    }, [profile, ps.configured, numHosts])

    // When numHosts changes, resize hostVoices array
    const handleNumHostsChange = (n) => {
        setNumHosts(n)
        const defaults = ["narrator", "energetic", "male"]
        setHostVoices(prev => {
            const next = [...prev]
            while (next.length < n) next.push(defaults[next.length % defaults.length])
            return next.slice(0, n)
        })
    }

    const setHostVoice = (idx, voice) => {
        setHostVoices(prev => {
            const next = [...prev]
            next[idx] = voice
            return next
        })
    }

    const handleSave = () => {
        updatePodcastSettings({
            numHosts,
            hostVoices:        hostVoices.slice(0, numHosts),
            duration,
            conversationStyle,
            customScript:      scriptMode === "custom" ? customScript.trim() : "",
            includeBrandOpening,
            includeBrandClosing,
        })
        navigate("/generate")
    }

    const hostLabels = ["Host A", "Host B", "Host C"]

    return (
        <div style={{ fontFamily: "system-ui, -apple-system, sans-serif", background: "#fff", minHeight: "100vh" }}>
            <Navbar />
            <div style={{ height: "56px" }} />

            <div style={{ display: "flex", width: "100%", height: "calc(100vh - 56px)", boxSizing: "border-box" }}>

                {/* LEFT PANEL */}
                <div style={{
                    width: "30%", minWidth: "380px", height: "100%",
                    boxSizing: "border-box", borderRight: "1px solid #ececec",
                    display: "flex", flexDirection: "column",
                }}>
                    <div style={{ flex: 1, overflowY: "auto", padding: "32px 28px 8px 28px" }}>

                        <button
                            onClick={() => navigate("/generate")}
                            style={{
                                display: "flex", alignItems: "center", gap: "6px",
                                fontSize: "12.5px", fontWeight: "600", color: "#888",
                                background: "none", border: "none", cursor: "pointer",
                                padding: 0, marginBottom: "18px",
                            }}
                        >
                            ← Back to generate
                        </button>

                        <div style={{ marginBottom: "28px" }}>
                            <div style={{ fontSize: "11px", fontWeight: "800", letterSpacing: "0.08em", textTransform: "uppercase", color: "#999", marginBottom: "10px" }}>
                                Configuring: Podcast
                            </div>
                            <div style={{
                                fontSize: "14px", fontWeight: "600",
                                color: config.topic.trim() ? "#1a1a1a" : "#bbb",
                                background: "#f7f7f7", border: "1px solid #e5e5e5",
                                borderRadius: "10px", padding: "12px 14px",
                            }}>
                                {config.topic.trim() || "No topic set — go back and enter one"}
                            </div>
                        </div>

                        {(hasBrandOpening || hasBrandClosing) && <GroupCard title="Brand opening and closing">
                            <p style={{ fontSize: 12, color: "#777", margin: 0 }}>These saved directions guide natural spoken lines.</p>
                            {hasBrandOpening && <label style={{ display: "flex", gap: 9, alignItems: "center", fontSize: 12 }}><input type="checkbox" checked={includeBrandOpening} onChange={e => setIncludeBrandOpening(e.target.checked)} /> Include the profile opening</label>}
                            {hasBrandClosing && <label style={{ display: "flex", gap: 9, alignItems: "center", fontSize: 12 }}><input type="checkbox" checked={includeBrandClosing} onChange={e => setIncludeBrandClosing(e.target.checked)} /> Include the profile closing</label>}
                        </GroupCard>}

                        {/* Hosts */}
                        <GroupCard title="Hosts">
                            <div>
                                <SectionLabel>Number of Hosts</SectionLabel>
                                <div style={{ display: "flex", gap: "8px" }}>
                                    {[
                                        { n: 1, label: "1 — Solo"  },
                                        { n: 2, label: "2 — Duo"   },
                                        { n: 3, label: "3 — Panel" },
                                    ].map(({ n, label }) => (
                                        <PillOption key={n} active={numHosts === n} onClick={() => handleNumHostsChange(n)}>
                                            {label}
                                        </PillOption>
                                    ))}
                                </div>
                            </div>

                            {Array.from({ length: numHosts }, (_, i) => (
                                <VoicePicker
                                    key={i}
                                    label={numHosts === 1 ? "Voice" : `${hostLabels[i]} Voice`}
                                    value={hostVoices[i] || "narrator"}
                                    onChange={voice => setHostVoice(i, voice)}
                                />
                            ))}
                        </GroupCard>

                        {/* Duration */}
                        <GroupCard title="Duration">
                            <div>
                                <SectionLabel>Episode Length</SectionLabel>
                                <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                                    {DURATIONS.map(d => (
                                        <PillOption key={d.value} active={duration === d.value} onClick={() => setDuration(d.value)}>
                                            {d.label}
                                        </PillOption>
                                    ))}
                                </div>
                            </div>
                        </GroupCard>

                        {/* Conversation Style */}
                        <GroupCard title="Conversation Style">
                            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                                {CONVERSATION_STYLES.map(s => {
                                    const active = conversationStyle === s.key
                                    // Disable interview/debate for solo
                                    const disabled = numHosts === 1 && (s.key === "interview" || s.key === "debate")
                                    return (
                                        <div
                                            key={s.key}
                                            onClick={() => !disabled && setConversationStyle(s.key)}
                                            style={{
                                                display: "flex", alignItems: "flex-start", gap: "12px",
                                                padding: "14px 16px", borderRadius: "12px",
                                                border: active ? "1.5px solid #1a1a1a" : "1px solid #e5e5e5",
                                                background: active ? "#1a1a1a" : "#fff",
                                                cursor: disabled ? "not-allowed" : "pointer",
                                                opacity: disabled ? 0.4 : 1,
                                                transition: "all 0.15s ease",
                                            }}
                                        >
                                            <span style={{ fontSize: "20px", lineHeight: 1 }}>{s.icon}</span>
                                            <div>
                                                <div style={{ fontSize: "13.5px", fontWeight: "700", color: active ? "#fff" : "#1a1a1a", marginBottom: "3px" }}>
                                                    {s.label}
                                                </div>
                                                <div style={{ fontSize: "11.5px", color: active ? "rgba(255,255,255,0.65)" : "#999", lineHeight: 1.45 }}>
                                                    {s.desc}
                                                </div>
                                            </div>
                                        </div>
                                    )
                                })}
                            </div>
                        </GroupCard>

                        {/* Script */}
                        <GroupCard title="Script">
                            <div>
                                <SectionLabel>Script Source</SectionLabel>
                                <div style={{ display: "flex", gap: "8px" }}>
                                    <PillOption active={scriptMode === "auto"} onClick={() => setScriptMode("auto")}>
                                        Auto Script
                                    </PillOption>
                                    <PillOption active={scriptMode === "custom"} onClick={() => setScriptMode("custom")}>
                                        Custom Script
                                    </PillOption>
                                </div>
                                {scriptMode === "custom" && (
                                    <>
                                        <p style={{ fontSize: "11.5px", color: "#999", margin: "10px 0 8px 0", lineHeight: 1.5 }}>
                                            Format each line as <code style={{ background: "#f3f3f3", padding: "1px 5px", borderRadius: "4px" }}>Host 1: spoken line</code> or <code style={{ background: "#f3f3f3", padding: "1px 5px", borderRadius: "4px" }}>Host 2: spoken line</code>
                                        </p>
                                        <textarea
                                            value={customScript}
                                            onChange={e => setCustomScript(e.target.value)}
                                            placeholder={"Host 1: Welcome to the show. Today we're talking about...\nHost 2: That's right, and what's fascinating is..."}
                                            rows={8}
                                            style={{
                                                width: "100%", boxSizing: "border-box",
                                                padding: "14px 16px", fontSize: "13px",
                                                fontFamily: "monospace", color: "#1a1a1a",
                                                background: "#fff", border: "1px solid #e5e5e5",
                                                borderRadius: "10px", resize: "vertical", outline: "none",
                                            }}
                                        />
                                    </>
                                )}
                            </div>
                        </GroupCard>

                    </div>

                    <div style={{
                        flexShrink: 0, padding: "16px 28px 20px 28px",
                        borderTop: "1px solid #ececec", background: "#fff",
                    }}>
                        <button
                            onClick={handleSave}
                            style={{
                                width: "100%", padding: "16px", fontSize: "15px",
                                fontWeight: "700", color: "#fff", background: "#1a1a1a",
                                border: "none", borderRadius: "12px", cursor: "pointer",
                            }}
                        >
                            Save
                        </button>
                    </div>
                </div>

                {/* RIGHT PANEL — preview */}
                <div style={{
                    flex: 1, display: "flex", alignItems: "center", justifyContent: "center",
                    padding: "40px", background: "#fafafa",
                }}>
                    <div style={{
                        width: "340px", background: "#fff",
                        border: "1px solid #e5e5e5", borderRadius: "16px",
                        overflow: "hidden", boxShadow: "0 8px 24px rgba(0,0,0,0.06)",
                    }}>
                        {/* Podcast cover art mock */}
                        <div style={{
                            height: "200px", background: "linear-gradient(135deg, #1a1a1a 0%, #3b3b3b 100%)",
                            display: "flex", flexDirection: "column",
                            alignItems: "center", justifyContent: "center", gap: "12px",
                        }}>
                            <div style={{ fontSize: "48px" }}>🎙</div>
                            <div style={{
                                fontSize: "14px", fontWeight: "700", color: "#fff",
                                textAlign: "center", maxWidth: "260px", lineHeight: 1.3,
                            }}>
                                {config.topic.trim() || "Your episode topic"}
                            </div>
                        </div>

                        <div style={{ padding: "18px 20px" }}>
                            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "14px", marginBottom: "16px" }}>
                                {[
                                    ["Hosts",    numHosts === 1 ? "Solo" : numHosts === 2 ? "Duo" : "Panel"],
                                    ["Duration", DURATIONS.find(d => d.value === duration)?.label],
                                    ["Style",    CONVERSATION_STYLES.find(s => s.key === conversationStyle)?.label?.split(" ")[0]],
                                    ["Script",   scriptMode === "auto" ? "AI Generated" : "Custom"],
                                ].map(([k, v]) => (
                                    <div key={k}>
                                        <div style={{ fontSize: "10px", fontWeight: "700", color: "#bbb", letterSpacing: "0.08em", marginBottom: "2px" }}>
                                            {k.toUpperCase()}
                                        </div>
                                        <div style={{ fontSize: "13px", fontWeight: "600", color: "#555" }}>{v}</div>
                                    </div>
                                ))}
                            </div>

                            {/* Host voices */}
                            <div style={{ borderTop: "1px solid #f0f0f0", paddingTop: "14px" }}>
                                <div style={{ fontSize: "10px", fontWeight: "700", color: "#bbb", letterSpacing: "0.08em", marginBottom: "10px" }}>
                                    VOICES
                                </div>
                                <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                                    {Array.from({ length: numHosts }, (_, i) => (
                                        <div key={i} style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                                            <div style={{
                                                width: "28px", height: "28px", borderRadius: "50%",
                                                background: "#1a1a1a", display: "flex",
                                                alignItems: "center", justifyContent: "center",
                                                fontSize: "11px", fontWeight: "700", color: "#fff", flexShrink: 0,
                                            }}>
                                                {numHosts === 1 ? "🎙" : (i + 1)}
                                            </div>
                                            <div style={{ fontSize: "13px", fontWeight: "600", color: "#1a1a1a" }}>
                                                {(hostVoices[i] || "narrator").charAt(0).toUpperCase() + (hostVoices[i] || "narrator").slice(1)}
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

            </div>
        </div>
    )
}
