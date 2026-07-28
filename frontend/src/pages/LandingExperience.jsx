import { useEffect, useRef, useState } from "react"
import gsap from "gsap"
import { ScrollTrigger } from "gsap/ScrollTrigger"
import Lenis from "lenis"
import { Keyboard } from "@/components/ui/keyboard"

gsap.registerPlugin(ScrollTrigger)

// ─── Hero frames (part 1 scroll sequence) ────────────────────────────────────
const FRAME_COUNT = 89
const FRAME_PATH  = (n) => `/landing-frames/frame_${String(n).padStart(3, "0")}.webp`

// ─── Scene 4 — Keyboard Prompt ───────────────────────────────────────────────
const PROMPT_SENTENCE = "Create video about AI agents"

function codeForChar(ch) {
    if (ch === " ") return "Space"
    return `Key${ch.toUpperCase()}`
}

function dispatchKeyTap(code) {
    document.dispatchEvent(new KeyboardEvent("keydown", { code, bubbles: true }))
    window.setTimeout(() => {
        document.dispatchEvent(new KeyboardEvent("keyup", { code, bubbles: true }))
    }, 90)
}

function Scene4Keyboard() {
    const sectionRef      = useRef(null)
    const keyboardWrapRef = useRef(null)
    const inputPillRef    = useRef(null)
    const sendBtnRef      = useRef(null)
    const [typedText, setTypedText] = useState("")

    useEffect(() => {
        const section = sectionRef.current
        if (!section) return

        gsap.set(keyboardWrapRef.current, { y: 160, opacity: 0 })
        gsap.set(inputPillRef.current, { y: 40, opacity: 0 })

        // Phase 1 — keyboard + input pill rise in (0% – 15%)
        const riseIn = ScrollTrigger.create({
            trigger: section, start: "top top", end: "15% top", scrub: 0.6,
            onUpdate: (self) => {
                const p = self.progress
                if (keyboardWrapRef.current) {
                    keyboardWrapRef.current.style.opacity   = String(p)
                    keyboardWrapRef.current.style.transform = `translateY(${160 * (1 - p)}px)`
                }
                if (inputPillRef.current) {
                    inputPillRef.current.style.opacity   = String(p)
                    inputPillRef.current.style.transform = `translateY(${40 * (1 - p)}px)`
                }
            },
        })

        // Phase 2 — typing, keys light up as each letter appears (15% – 78%)
        let lastIndex = 0
        const typing = ScrollTrigger.create({
            trigger: section, start: "15% top", end: "78% top", scrub: 0.4,
            onUpdate: (self) => {
                const idx = Math.round(self.progress * PROMPT_SENTENCE.length)
                if (idx > lastIndex) {
                    for (let i = lastIndex; i < idx; i++) {
                        dispatchKeyTap(codeForChar(PROMPT_SENTENCE[i]))
                    }
                    lastIndex = idx
                    setTypedText(PROMPT_SENTENCE.slice(0, idx))
                } else if (idx < lastIndex) {
                    lastIndex = idx
                    setTypedText(PROMPT_SENTENCE.slice(0, idx))
                }
            },
        })

        // Phase 3 — press the center send button (78% – 88%)
        const send = ScrollTrigger.create({
            trigger: section, start: "78% top", end: "88% top", scrub: 0.5,
            onUpdate: (self) => {
                const p = self.progress
                if (sendBtnRef.current) {
                    const scale = 1 - Math.sin(Math.min(p, 1) * Math.PI) * 0.12
                    sendBtnRef.current.style.transform = `scale(${scale})`
                    sendBtnRef.current.style.boxShadow = `0 0 ${20 + p * 40}px rgba(22,163,74,${0.15 + p * 0.35})`
                }
            },
            onLeave: () => dispatchKeyTap("Enter"),
        })

        // Phase 4 — keyboard + input slide away (88% – 100%)
        const slideOut = ScrollTrigger.create({
            trigger: section, start: "88% top", end: "bottom bottom", scrub: 0.6,
            onUpdate: (self) => {
                const p = self.progress
                if (keyboardWrapRef.current) {
                    keyboardWrapRef.current.style.opacity   = String(1 - p)
                    keyboardWrapRef.current.style.transform = `translateY(${180 * p}px)`
                }
                if (inputPillRef.current) {
                    inputPillRef.current.style.opacity   = String(1 - p)
                    inputPillRef.current.style.transform = `translateY(${-30 * p}px)`
                }
            },
        })

        return () => [riseIn, typing, send, slideOut].forEach((t) => t?.kill())
    }, [])

    return (
        <section ref={sectionRef} style={{ height: "290vh", position: "relative" }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", background: "#ffffff", overflow: "hidden", gap: "28px" }}>
                <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.05) 1px, transparent 1px)", backgroundSize: "32px 32px", pointerEvents: "none" }} />

                <div ref={inputPillRef} style={{ position: "relative", zIndex: 2, display: "flex", alignItems: "center", gap: "12px", background: "#f8f8f8", border: "1px solid rgba(0,0,0,0.08)", borderRadius: "999px", padding: "14px 10px 14px 24px", minWidth: "420px", maxWidth: "90vw" }}>
                    <span style={{ flex: 1, color: "#1a1a1a", fontFamily: "monospace", fontSize: "15px", letterSpacing: "0.01em", whiteSpace: "nowrap", overflow: "hidden" }}>
                        {typedText || "\u00A0"}
                        <span style={{ display: "inline-block", width: "2px", height: "16px", background: "#16a34a", marginLeft: "2px", verticalAlign: "middle", animation: "blinkCursor 1s step-end infinite" }} />
                    </span>
                    <button ref={sendBtnRef} type="button" aria-label="Send" style={{ width: "40px", height: "40px", borderRadius: "50%", background: "#16a34a", border: "none", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0, cursor: "pointer" }}>
                        <span style={{ color: "#fff", fontSize: "16px", lineHeight: 1 }}>↑</span>
                    </button>
                </div>

                <div ref={keyboardWrapRef} style={{ position: "relative", zIndex: 1 }}>
                    <Keyboard />
                </div>
            </div>
            <style>{`@keyframes blinkCursor { 0%, 50% { opacity: 1; } 51%, 100% { opacity: 0; } }`}</style>
        </section>
    )
}

// ─── Scene 5 — Nova Thinks, Cards Slide In ───────────────────────────────────
function Scene5Cards() {
    const sectionRef = useRef(null)
    const card1Ref   = useRef(null)
    const card2Ref   = useRef(null)
    const card3Ref   = useRef(null)

    useEffect(() => {
        const section = sectionRef.current
        if (!section) return

        const cards = [
            { ref: card1Ref, from: { x: -80 }, start: "10%", end: "35%" },
            { ref: card2Ref, from: { y:  60  }, start: "30%", end: "55%" },
            { ref: card3Ref, from: { x:  80  }, start: "50%", end: "75%" },
        ]

        const triggers = cards.map(({ ref, from, start, end }) => {
            if (!ref.current) return null
            gsap.set(ref.current, { ...from, opacity: 0 })
            return ScrollTrigger.create({
                trigger:  section,
                start:    `${start} top`,
                end:      `${end} top`,
                scrub:    0.8,
                onUpdate: (self) => {
                    const p = self.progress
                    if (ref.current) {
                        ref.current.style.opacity   = String(Math.min(1, p * 2))
                        ref.current.style.transform = `translateX(${(from.x || 0) * (1 - p)}px) translateY(${(from.y || 0) * (1 - p)}px)`
                    }
                },
            })
        })

        return () => triggers.forEach((t) => t?.kill())
    }, [])

    const STEPS     = [{ label: "Research", icon: "🔍" }, { label: "Outline", icon: "📋" }, { label: "Script", icon: "📝" }]
    const cardRefs  = [card1Ref, card2Ref, card3Ref]

    return (
        <section ref={sectionRef} style={{ height: "200vh", position: "relative" }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#ffffff", overflow: "hidden" }}>
                <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.05) 1px, transparent 1px)", backgroundSize: "32px 32px", pointerEvents: "none" }} />
                <div style={{ position: "absolute", top: "50%", left: "50%", transform: "translate(-50%, -50%)", textAlign: "center", zIndex: 1, pointerEvents: "none" }}>
                    <p style={{ color: "rgba(0,0,0,0.2)", fontFamily: "monospace", fontSize: "11px", letterSpacing: "0.2em", textTransform: "uppercase", margin: 0 }}>nova is thinking</p>
                    <div style={{ width: "8px", height: "8px", borderRadius: "50%", background: "rgba(0,0,0,0.2)", margin: "12px auto 0", animation: "pulse 2s ease-in-out infinite" }} />
                </div>
                <div style={{ position: "relative", zIndex: 2, display: "flex", gap: "20px", alignItems: "center" }}>
                    {STEPS.map((step, i) => (
                        <div key={step.label} ref={cardRefs[i]} style={{ background: "#f8f8f8", border: "1px solid rgba(0,0,0,0.08)", borderRadius: "14px", padding: "24px 28px", minWidth: "160px", textAlign: "center", opacity: 0 }}>
                            <div style={{ fontSize: "28px", marginBottom: "10px" }}>{step.icon}</div>
                            <div style={{ color: "#1a1a1a", fontFamily: "monospace", fontSize: "14px", fontWeight: "600", marginBottom: "8px" }}>{step.label}</div>
                            <div style={{ color: "#16a34a", fontFamily: "monospace", fontSize: "13px", fontWeight: "700" }}>✓</div>
                        </div>
                    ))}
                </div>
            </div>
            <style>{`@keyframes pulse { 0%, 100% { transform: scale(1); opacity: 0.2; } 50% { transform: scale(1.8); opacity: 0.6; } }`}</style>
        </section>
    )
}

// ─── Scene 6 — Pipeline ──────────────────────────────────────────────────────
function Scene6Pipeline() {
    const sectionRef = useRef(null)
    const lineRef    = useRef(null)
    const assetsRef  = useRef([])

    const PIPELINE = [
        { label: "Prompt", icon: "💡" }, { label: "Script", icon: "📝" },
        { label: "Images", icon: "🖼️"  }, { label: "Voice",  icon: "🎙️"  }, { label: "Video",  icon: "🎬" },
    ]

    useEffect(() => {
        const section = sectionRef.current
        if (!section) return
        if (lineRef.current) {
            const len = lineRef.current.getTotalLength?.() || 400
            gsap.set(lineRef.current, { strokeDasharray: len, strokeDashoffset: len })
            ScrollTrigger.create({ trigger: section, start: "top top", end: "70% top", scrub: 0.8, onUpdate: (self) => { if (lineRef.current) lineRef.current.style.strokeDashoffset = String(len * (1 - self.progress)) } })
        }
        assetsRef.current.forEach((el, i) => {
            if (!el) return
            gsap.set(el, { opacity: 0, x: 60 })
            ScrollTrigger.create({ trigger: section, start: `${10 + i * 15}% top`, end: `${25 + i * 15}% top`, scrub: 0.8, onUpdate: (self) => { if (el) { el.style.opacity = String(Math.min(1, self.progress * 2)); el.style.transform = `translateX(${60 * (1 - self.progress)}px)` } } })
        })
        return () => ScrollTrigger.getAll().forEach((t) => t.kill())
    }, [])

    return (
        <section ref={sectionRef} style={{ height: "250vh", position: "relative" }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#ffffff", overflow: "hidden", gap: "80px" }}>
                <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.05) 1px, transparent 1px)", backgroundSize: "32px 32px", pointerEvents: "none" }} />
                <div style={{ position: "relative", display: "flex", flexDirection: "column", gap: 0, zIndex: 1 }}>
                    <svg style={{ position: "absolute", left: "23px", top: "28px", width: "2px", height: "calc(100% - 56px)", overflow: "visible" }} viewBox="0 0 2 400" preserveAspectRatio="none">
                        <line ref={lineRef} x1="1" y1="0" x2="1" y2="400" stroke="rgba(22,163,74,0.5)" strokeWidth="2" strokeLinecap="round" />
                    </svg>
                    {PIPELINE.map((step) => (
                        <div key={step.label} style={{ display: "flex", alignItems: "center", gap: "16px", padding: "16px 0", position: "relative" }}>
                            <div style={{ width: "48px", height: "48px", borderRadius: "50%", background: "#f3f4f6", border: "1px solid rgba(0,0,0,0.1)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "20px", flexShrink: 0, position: "relative", zIndex: 1 }}>{step.icon}</div>
                            <span style={{ color: "rgba(0,0,0,0.6)", fontFamily: "monospace", fontSize: "14px", fontWeight: "600", letterSpacing: "0.04em" }}>{step.label}</span>
                        </div>
                    ))}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: "14px", zIndex: 1 }}>
                    {PIPELINE.map((step, i) => (
                        <div key={step.label} ref={(el) => (assetsRef.current[i] = el)} style={{ background: "#f8f8f8", border: "1px solid rgba(0,0,0,0.08)", borderRadius: "12px", padding: "14px 20px", display: "flex", alignItems: "center", gap: "12px", minWidth: "240px", opacity: 0 }}>
                            <span style={{ fontSize: "18px" }}>{step.icon}</span>
                            <div>
                                <div style={{ color: "#1a1a1a", fontFamily: "monospace", fontSize: "12px", fontWeight: "700", letterSpacing: "0.06em", textTransform: "uppercase" }}>{step.label}</div>
                                <div style={{ color: "rgba(0,0,0,0.35)", fontFamily: "monospace", fontSize: "11px", marginTop: "2px" }}>generated ✓</div>
                            </div>
                            <div style={{ marginLeft: "auto", width: "8px", height: "8px", borderRadius: "50%", background: "#16a34a" }} />
                        </div>
                    ))}
                </div>
            </div>
        </section>
    )
}

// ─── Scene 7 — Neural Network ────────────────────────────────────────────────
function Scene7Network() {
    const sectionRef   = useRef(null)
    const containerRef = useRef(null)
    const lineRefs     = useRef([])

    const NODES = [
        { id: "script", label: "Script",    icon: "📝", x: "50%", y: "50%", cx: 50, cy: 50 },
        { id: "images", label: "Images",    icon: "🖼️",  x: "20%", y: "20%", cx: 20, cy: 20 },
        { id: "voice",  label: "Voice",     icon: "🎙️",  x: "80%", y: "20%", cx: 80, cy: 20 },
        { id: "video",  label: "Video",     icon: "🎬", x: "50%", y: "82%", cx: 50, cy: 82 },
        { id: "seo",    label: "SEO",       icon: "📊", x: "15%", y: "65%", cx: 15, cy: 65 },
        { id: "thumb",  label: "Thumbnail", icon: "🖼️", x: "85%", y: "65%", cx: 85, cy: 65 },
    ]
    const CONNECTIONS = [["script","images"],["script","voice"],["script","seo"],["script","thumb"],["images","video"],["voice","video"]]

    useEffect(() => {
        const section = sectionRef.current, container = containerRef.current
        if (!section || !container) return
        gsap.set(container, { scale: 1.4, opacity: 0 })
        ScrollTrigger.create({ trigger: section, start: "top top", end: "60% top", scrub: 0.8, onUpdate: (self) => { if (container) { container.style.transform = `scale(${1.4 - self.progress * 0.4})`; container.style.opacity = String(Math.min(1, self.progress * 2)) } } })
        lineRefs.current.forEach((line, i) => {
            if (!line) return
            const len = line.getTotalLength?.() || 200
            gsap.set(line, { strokeDasharray: len, strokeDashoffset: len })
            ScrollTrigger.create({ trigger: section, start: `${20 + i * 8}% top`, end: `${40 + i * 8}% top`, scrub: 0.6, onUpdate: (self) => { if (line) line.style.strokeDashoffset = String(len * (1 - self.progress)) } })
        })
        return () => ScrollTrigger.getAll().forEach((t) => t.kill())
    }, [])

    return (
        <section ref={sectionRef} style={{ height: "200vh", position: "relative" }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#ffffff", overflow: "hidden" }}>
                <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.05) 1px, transparent 1px)", backgroundSize: "32px 32px", pointerEvents: "none" }} />
                <div ref={containerRef} style={{ position: "relative", width: "min(600px, 90vw)", height: "min(600px, 90vw)", zIndex: 1 }}>
                    <svg viewBox="0 0 100 100" preserveAspectRatio="none" style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}>
                        {CONNECTIONS.map(([fromId, toId], i) => {
                            const from = NODES.find((n) => n.id === fromId), to = NODES.find((n) => n.id === toId)
                            return <line key={`${fromId}-${toId}`} ref={(el) => (lineRefs.current[i] = el)} x1={from.cx} y1={from.cy} x2={to.cx} y2={to.cy} stroke="rgba(22,163,74,0.3)" strokeWidth="0.4" strokeLinecap="round" />
                        })}
                    </svg>
                    {NODES.map((node) => (
                        <div key={node.id} style={{ position: "absolute", left: node.x, top: node.y, transform: "translate(-50%, -50%)", display: "flex", flexDirection: "column", alignItems: "center", gap: "6px" }}>
                            <div style={{ width: node.id === "script" ? "64px" : "48px", height: node.id === "script" ? "64px" : "48px", borderRadius: "50%", background: node.id === "script" ? "rgba(22,163,74,0.1)" : "#f3f4f6", border: node.id === "script" ? "1px solid rgba(22,163,74,0.3)" : "1px solid rgba(0,0,0,0.1)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: node.id === "script" ? "24px" : "18px", animation: node.id === "script" ? "nodePulse 3s ease-in-out infinite" : "none" }}>{node.icon}</div>
                            <span style={{ color: "rgba(0,0,0,0.4)", fontFamily: "monospace", fontSize: "10px", letterSpacing: "0.06em", whiteSpace: "nowrap" }}>{node.label}</span>
                        </div>
                    ))}
                </div>
            </div>
            <style>{`@keyframes nodePulse { 0%, 100% { box-shadow: 0 0 24px rgba(22,163,74,0.15); } 50% { box-shadow: 0 0 48px rgba(22,163,74,0.3); } }`}</style>
        </section>
    )
}

// ─── Scene 8 — Platforms ─────────────────────────────────────────────────────
function Scene8Platforms() {
    const sectionRef = useRef(null)
    const itemRefs   = useRef([])
    const PLATFORMS  = [
        { label: "YouTube", icon: "▶", color: "#ff0000", angle: -90 }, { label: "Instagram", icon: "◈", color: "#e1306c", angle: -30 },
        { label: "LinkedIn", icon: "in", color: "#0077b5", angle: 30 }, { label: "TikTok", icon: "♪", color: "#000000", angle: 90 },
        { label: "Twitter", icon: "𝕏", color: "#1da1f2", angle: 150 }, { label: "Facebook", icon: "f", color: "#1877f2", angle: 210 },
    ]
    const RADIUS = 180
    useEffect(() => {
        const section = sectionRef.current
        if (!section) return
        itemRefs.current.forEach((el, i) => {
            if (!el) return
            const angle = (PLATFORMS[i].angle * Math.PI) / 180
            const tx = Math.cos(angle) * RADIUS, ty = Math.sin(angle) * RADIUS
            gsap.set(el, { x: 0, y: 0, opacity: 0, scale: 0.3 })
            ScrollTrigger.create({ trigger: section, start: `${5 + i * 10}% top`, end: `${25 + i * 10}% top`, scrub: 0.6, onUpdate: (self) => { if (el) { const p = self.progress; el.style.opacity = String(Math.min(1, p * 2)); el.style.transform = `translate(${tx * p}px, ${ty * p}px) scale(${0.3 + p * 0.7})` } } })
        })
        return () => ScrollTrigger.getAll().forEach((t) => t.kill())
    }, [])
    return (
        <section ref={sectionRef} style={{ height: "150vh", position: "relative" }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#ffffff", overflow: "hidden" }}>
                <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.05) 1px, transparent 1px)", backgroundSize: "32px 32px", pointerEvents: "none" }} />
                <div style={{ position: "relative", width: "420px", height: "420px", zIndex: 1 }}>
                    <div style={{ position: "absolute", top: "50%", left: "50%", transform: "translate(-50%, -50%)", width: "72px", height: "72px", borderRadius: "50%", background: "#f3f4f6", border: "1px solid rgba(0,0,0,0.12)", display: "flex", alignItems: "center", justifyContent: "center", color: "#1a1a1a", fontFamily: "monospace", fontSize: "11px", fontWeight: "700", letterSpacing: "0.1em", zIndex: 2, boxShadow: "0 4px 24px rgba(0,0,0,0.08)" }}>NOVA</div>
                    {PLATFORMS.map((p, i) => (
                        <div key={p.label} ref={(el) => (itemRefs.current[i] = el)} style={{ position: "absolute", top: "50%", left: "50%", transform: "translate(-50%, -50%)", display: "flex", flexDirection: "column", alignItems: "center", gap: "8px", opacity: 0 }}>
                            <div style={{ width: "52px", height: "52px", borderRadius: "14px", background: `${p.color}12`, border: `1px solid ${p.color}30`, display: "flex", alignItems: "center", justifyContent: "center", fontSize: "18px", color: p.color, fontWeight: "700", fontFamily: "monospace", boxShadow: `0 4px 16px ${p.color}15` }}>{p.icon}</div>
                            <span style={{ color: "rgba(0,0,0,0.4)", fontFamily: "monospace", fontSize: "10px", letterSpacing: "0.06em", whiteSpace: "nowrap" }}>{p.label}</span>
                        </div>
                    ))}
                </div>
            </div>
        </section>
    )
}

// ─── Scene 9 — Dashboard ─────────────────────────────────────────────────────
function Scene9Dashboard() {
    const sectionRef = useRef(null)
    const refs       = useRef({})
    const METRICS    = [
        { key: "views", label: "Total Views", target: 284_000, suffix: "", color: "#16a34a" },
        { key: "followers", label: "New Followers", target: 12_400, suffix: "", color: "#2563eb" },
        { key: "reach", label: "Reach", target: 1_200_000, suffix: "", color: "#db2777" },
        { key: "revenue", label: "Est. Revenue", target: 3_840, suffix: "$", color: "#d97706" },
    ]
    const fmt = (n) => n >= 1_000_000 ? `${(n / 1_000_000).toFixed(1)}M` : n >= 1_000 ? `${(n / 1_000).toFixed(1)}K` : String(n)
    useEffect(() => {
        const section = sectionRef.current
        if (!section) return
        METRICS.forEach(({ key, target, suffix }) => {
            const el = refs.current[key]
            if (!el) return
            ScrollTrigger.create({ trigger: section, start: "10% top", end: "70% top", scrub: 0.8, onUpdate: (self) => { if (el) el.textContent = `${suffix}${fmt(Math.round(self.progress * target))}` } })
        })
        return () => ScrollTrigger.getAll().forEach((t) => t.kill())
    }, [])
    return (
        <section ref={sectionRef} style={{ height: "200vh", position: "relative" }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "#ffffff", overflow: "hidden" }}>
                <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.05) 1px, transparent 1px)", backgroundSize: "32px 32px", pointerEvents: "none" }} />
                <div style={{ width: "min(760px, 92vw)", background: "#f8f8f8", border: "1px solid rgba(0,0,0,0.08)", borderRadius: "20px", padding: "36px", zIndex: 1, position: "relative" }}>
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "32px" }}>
                        <div>
                            <p style={{ margin: "0 0 4px 0", color: "rgba(0,0,0,0.3)", fontFamily: "monospace", fontSize: "11px", letterSpacing: "0.12em", textTransform: "uppercase" }}>Nova Studio</p>
                            <h3 style={{ margin: 0, color: "#1a1a1a", fontFamily: "monospace", fontSize: "18px", fontWeight: "600" }}>Analytics Dashboard</h3>
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: "6px", background: "rgba(22,163,74,0.08)", border: "1px solid rgba(22,163,74,0.2)", borderRadius: "999px", padding: "6px 14px" }}>
                            <div style={{ width: "6px", height: "6px", borderRadius: "50%", background: "#16a34a", animation: "livePulse 1.5s ease-in-out infinite" }} />
                            <span style={{ color: "#16a34a", fontFamily: "monospace", fontSize: "11px", fontWeight: "600" }}>LIVE</span>
                        </div>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: "16px", marginBottom: "28px" }}>
                        {METRICS.map(({ key, label, color }) => (
                            <div key={key} style={{ background: "#ffffff", border: "1px solid rgba(0,0,0,0.07)", borderRadius: "12px", padding: "20px 22px" }}>
                                <p style={{ margin: "0 0 8px 0", color: "rgba(0,0,0,0.35)", fontFamily: "monospace", fontSize: "11px", letterSpacing: "0.08em", textTransform: "uppercase" }}>{label}</p>
                                <p ref={(el) => (refs.current[key] = el)} style={{ margin: 0, color, fontFamily: "monospace", fontSize: "32px", fontWeight: "700", letterSpacing: "-0.02em" }}>0</p>
                            </div>
                        ))}
                    </div>
                    <div style={{ display: "flex", alignItems: "flex-end", gap: "4px", height: "48px" }}>
                        {Array.from({ length: 28 }, (_, i) => { const h = 20 + Math.sin(i * 0.8) * 12 + Math.random() * 16; return <div key={i} style={{ flex: 1, height: `${h}px`, background: i > 21 ? "rgba(22,163,74,0.5)" : "rgba(0,0,0,0.07)", borderRadius: "2px 2px 0 0" }} /> })}
                    </div>
                </div>
            </div>
            <style>{`@keyframes livePulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }`}</style>
        </section>
    )
}

// ─── Scene 10 — Logo ─────────────────────────────────────────────────────────
function Scene10Logo() {
    const sectionRef = useRef(null)
    const orbRef     = useRef(null)
    const logoRef    = useRef(null)
    const tagRef     = useRef(null)
    const ctaRef     = useRef(null)
    useEffect(() => {
        const section = sectionRef.current
        if (!section) return
        gsap.set(orbRef.current, { scale: 2, opacity: 1 })
        gsap.set(logoRef.current, { opacity: 0, scale: 0.8 })
        gsap.set(tagRef.current, { opacity: 0, y: 20 })
        gsap.set(ctaRef.current, { opacity: 0, y: 20 })
        ScrollTrigger.create({ trigger: section, start: "top top", end: "40% top", scrub: 0.8, onUpdate: (self) => { const p = self.progress; if (orbRef.current) { orbRef.current.style.transform = `scale(${2 - p * 1.6})`; orbRef.current.style.opacity = String(1 - p) } if (logoRef.current) { logoRef.current.style.opacity = String(p); logoRef.current.style.transform = `scale(${0.8 + p * 0.2})` } } })
        ScrollTrigger.create({ trigger: section, start: "35% top", end: "65% top", scrub: 0.8, onUpdate: (self) => { const p = self.progress; if (tagRef.current) { tagRef.current.style.opacity = String(p); tagRef.current.style.transform = `translateY(${20 * (1 - p)}px)` } if (ctaRef.current) { ctaRef.current.style.opacity = String(Math.max(0, p - 0.3) / 0.7); ctaRef.current.style.transform = `translateY(${20 * (1 - p)}px)` } } })
        return () => ScrollTrigger.getAll().forEach((t) => t.kill())
    }, [])
    return (
        <section ref={sectionRef} style={{ height: "200vh", position: "relative" }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", background: "#ffffff", overflow: "hidden", gap: "32px" }}>
                <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.05) 1px, transparent 1px)", backgroundSize: "32px 32px", pointerEvents: "none" }} />
                <div ref={orbRef} style={{ position: "absolute", width: "120px", height: "120px", borderRadius: "50%", background: "radial-gradient(circle at 35% 35%, rgba(0,0,0,0.08), rgba(0,0,0,0.02))", border: "1px solid rgba(0,0,0,0.1)", animation: "orbPulse 3s ease-in-out infinite" }} />
                <div ref={logoRef} style={{ textAlign: "center", opacity: 0, zIndex: 1 }}>
                    <h1 style={{ margin: 0, color: "#1a1a1a", fontFamily: "monospace", fontSize: "clamp(48px, 8vw, 96px)", fontWeight: "700", letterSpacing: "0.2em", textTransform: "uppercase" }}>NOVA</h1>
                </div>
                <div ref={tagRef} style={{ textAlign: "center", opacity: 0, zIndex: 1 }}>
                    <p style={{ margin: 0, color: "rgba(0,0,0,0.4)", fontFamily: "monospace", fontSize: "clamp(13px, 1.5vw, 17px)", letterSpacing: "0.15em", textTransform: "uppercase" }}>Create Once. Publish Everywhere.</p>
                </div>
                <div ref={ctaRef} style={{ opacity: 0, zIndex: 1 }}>
                    <button onClick={() => window.location.href = "/signup"} style={{ background: "#1a1a1a", border: "none", color: "#ffffff", padding: "14px 36px", fontFamily: "monospace", fontSize: "13px", letterSpacing: "0.1em", cursor: "pointer", borderRadius: "999px" }} onMouseEnter={(e) => { e.currentTarget.style.background = "#333" }} onMouseLeave={(e) => { e.currentTarget.style.background = "#1a1a1a" }}>Get Started →</button>
                </div>
            </div>
            <style>{`@keyframes orbPulse { 0%, 100% { box-shadow: 0 0 80px rgba(0,0,0,0.06); } 50% { box-shadow: 0 0 120px rgba(0,0,0,0.1); } }`}</style>
        </section>
    )
}

// ─── Root Component ───────────────────────────────────────────────────────────
export default function LandingExperience() {
    const heroRef         = useRef(null)
    const heroVideoRef    = useRef(null)
    const canvasRef       = useRef(null)
    const stageRef        = useRef(null)
    const whiteRef        = useRef(null)
    const bgAudioRef      = useRef(null)
    const imagesRef       = useRef([])
    const currentFrameRef = useRef(1)
    const lenisRef        = useRef(null)
    const scrollFiredRef  = useRef(false)
    const introDoneRef    = useRef(false)

    const [loadProgress, setLoadProgress] = useState(0)
    const [ready, setReady]               = useState(false)
    const [started, setStarted]           = useState(false)
    const [introDone, setIntroDone]       = useState(false)

    // Preload hero frames
    useEffect(() => {
        let cancelled = false
        const total   = FRAME_COUNT
        let loaded    = 0

        const onLoad = () => {
            loaded += 1
            if (!cancelled) setLoadProgress(Math.round((loaded / total) * 100))
            if (loaded === total && !cancelled) setReady(true)
        }

        // Hero frames
        const heroImages = []
        for (let i = 1; i <= FRAME_COUNT; i++) {
            const img = new Image()
            img.src = FRAME_PATH(i)
            img.onload = img.onerror = onLoad
            heroImages.push(img)
        }
        imagesRef.current = heroImages

        return () => { cancelled = true }
    }, [])

    useEffect(() => {
        document.body.style.overflow = introDone ? "" : "hidden"
        if (introDone) {
            lenisRef.current?.start()
            bgAudioRef.current?.play().catch(() => {})
        } else {
            lenisRef.current?.stop()
        }
    }, [introDone])

    useEffect(() => {
        if (!ready) return
        const canvas = canvasRef.current
        const ctx    = canvas.getContext("2d")

        const resize = () => {
            const dpr = Math.min(window.devicePixelRatio || 1, 2)
            canvas.width  = window.innerWidth  * dpr
            canvas.height = window.innerHeight * dpr
            canvas.style.width  = `${window.innerWidth}px`
            canvas.style.height = `${window.innerHeight}px`
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
            drawFrame(currentFrameRef.current)
        }

        function drawFrame(n) {
            const img = imagesRef.current[n - 1]
            if (!img || !img.complete) return
            const vw = window.innerWidth, vh = window.innerHeight
            const ir = img.naturalWidth / img.naturalHeight
            const vr = vw / vh
            let dw, dh, ox, oy
            if (vr > ir) { dw = vw; dh = vw / ir; ox = 0; oy = (vh - dh) / 2 }
            else         { dh = vh; dw = vh * ir;  oy = 0; ox = (vw - dw) / 2 }
            ctx.clearRect(0, 0, vw, vh)
            ctx.drawImage(img, ox, oy, dw, dh)
        }

        resize()
        drawFrame(1)
        window.addEventListener("resize", resize)

        const lenis = new Lenis({ duration: 1.2 })
        lenisRef.current = lenis
        lenis.stop()
        const raf = (t) => lenis.raf(t * 1000)
        lenis.on("scroll", ScrollTrigger.update)
        gsap.ticker.add(raf)
        gsap.ticker.lagSmoothing(0)

        const seqState = { frame: 1 }
        const tl = gsap.timeline({
            scrollTrigger: { trigger: stageRef.current, start: "top top", end: "bottom bottom", scrub: 0.5 },
        })
        tl.to(seqState, {
            frame: FRAME_COUNT, ease: "none", duration: 1,
            onUpdate: () => {
                const n = Math.max(1, Math.min(FRAME_COUNT, Math.round(seqState.frame)))
                if (n !== currentFrameRef.current) { currentFrameRef.current = n; drawFrame(n) }
            },
        }, 0)
        tl.to(whiteRef.current, { opacity: 1, ease: "none", duration: 0.18 }, 0.82)
        const audioState = { volume: 1 }
        tl.to(audioState, {
            volume: 0, ease: "none", duration: 0.18,
            onUpdate:   () => { if (bgAudioRef.current) bgAudioRef.current.volume = audioState.volume },
            onComplete: () => { bgAudioRef.current?.pause() },
        }, 0.82)

        return () => {
            window.removeEventListener("resize", resize)
            lenis.destroy()
            gsap.ticker.remove(raf)
            ScrollTrigger.getAll().forEach((t) => t.kill())
        }
    }, [ready])

    const handleFirstScroll = () => {
        if (scrollFiredRef.current || !started) return
        scrollFiredRef.current = true
        const video = heroVideoRef.current
        if (!video) return
        video.loop = false
        if (video.currentTime > video.duration * 0.9) video.currentTime = 0
        video.play()
    }

    const handleVideoEnded = () => {
        if (introDoneRef.current) return
        introDoneRef.current = true
        gsap.to(heroRef.current, {
            opacity: 0, duration: 0.8, ease: "power2.inOut",
            onComplete: () => setIntroDone(true),
        })
    }

    const handleBegin = () => {
        setStarted(true)
        const video = heroVideoRef.current
        video.muted = false
        video.loop  = true
        video.play()
    }

    return (
        <div style={{ background: "#ffffff" }} onWheel={handleFirstScroll}>
            <audio ref={bgAudioRef} src="/landing-video/scroll-audio.mp3" loop preload="auto" style={{ display: "none" }} />

            {!ready && (
                <div style={{ position: "fixed", inset: 0, background: "#0a0a0a", display: "flex", alignItems: "center", justifyContent: "center", color: "#555", fontFamily: "monospace", fontSize: 13, zIndex: 100 }}>
                    loading — {loadProgress}%
                </div>
            )}

            {ready && (
                <div ref={heroRef} style={{ position: "fixed", inset: 0, zIndex: 50, background: "#0a0a0a", display: "flex", alignItems: "center", justifyContent: "center", pointerEvents: introDone ? "none" : "auto" }}>
                    <video ref={heroVideoRef} src="/landing-video/part1.mp4" playsInline onEnded={handleVideoEnded}
                        style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover" }} />
                    {!started && (
                        <button onClick={handleBegin} style={{ position: "relative", zIndex: 2, background: "rgba(255,255,255,0.08)", border: "1px solid rgba(255,255,255,0.3)", color: "#eee", padding: "14px 32px", fontFamily: "monospace", fontSize: 13, letterSpacing: "0.08em", cursor: "pointer", borderRadius: "999px", backdropFilter: "blur(4px)" }}>
                            enter
                        </button>
                    )}
                </div>
            )}

            {/* Hero frame scroll */}
            <section ref={stageRef} style={{ height: "400vh", position: "relative" }}>
                <div style={{ position: "sticky", top: 0, height: "100vh", overflow: "hidden" }}>
                    <canvas ref={canvasRef} style={{ position: "absolute", inset: 0 }} />
                    <div ref={whiteRef} style={{ position: "absolute", inset: 0, background: "#f4f6f7", opacity: 0, pointerEvents: "none" }} />
                </div>
            </section>

            {/* Scenes 4–10 */}
            <div style={{ background: "#ffffff" }}>
                <Scene4Keyboard />
                <Scene5Cards />
                <Scene6Pipeline />
                <Scene7Network />
                <Scene8Platforms />
                <Scene9Dashboard />
                <Scene10Logo />
            </div>

            <section style={{ height: "100vh", background: "#ffffff" }} />
        </div>
    )
}
