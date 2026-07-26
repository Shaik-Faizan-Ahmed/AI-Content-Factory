import { useEffect, useRef, useState } from "react"
import gsap from "gsap"
import { ScrollTrigger } from "gsap/ScrollTrigger"
import Lenis from "lenis"

gsap.registerPlugin(ScrollTrigger)

const FRAME_COUNT = 89
const FRAME_PATH = (n) => `/landing-frames/frame_${String(n).padStart(3, "0")}.webp`

export default function LandingExperience() {
    const heroRef          = useRef(null)
    const heroVideoRef     = useRef(null)
    const canvasRef        = useRef(null)
    const stageRef         = useRef(null)
    const whiteRef         = useRef(null)
    const bgAudioRef       = useRef(null)
    const imagesRef        = useRef([])
    const currentFrameRef  = useRef(1)
    const lenisRef         = useRef(null)
    const scrollFiredRef   = useRef(false)
    const introDoneRef     = useRef(false)

    const [loadProgress, setLoadProgress] = useState(0)
    const [ready, setReady]               = useState(false)
    const [started, setStarted]           = useState(false)
    const [introDone, setIntroDone]       = useState(false)

    // ── Preload all frames ────────────────────────────────────────────────
    useEffect(() => {
        let cancelled = false
        let loaded = 0
        const images = []

        for (let i = 1; i <= FRAME_COUNT; i++) {
            const img = new Image()
            img.src = FRAME_PATH(i)
            img.onload = () => {
                loaded += 1
                if (!cancelled) setLoadProgress(Math.round((loaded / FRAME_COUNT) * 100))
                if (loaded === FRAME_COUNT && !cancelled) setReady(true)
            }
            img.onerror = () => {
                loaded += 1
                if (!cancelled) setLoadProgress(Math.round((loaded / FRAME_COUNT) * 100))
                if (loaded === FRAME_COUNT && !cancelled) setReady(true)
            }
            images.push(img)
        }

        imagesRef.current = images
        return () => { cancelled = true }
    }, [])

    // ── Lock / unlock scroll ──────────────────────────────────────────────
    useEffect(() => {
        document.body.style.overflow = introDone ? "" : "hidden"
        if (introDone) {
            lenisRef.current?.start()
            bgAudioRef.current?.play().catch(() => {})
        } else {
            lenisRef.current?.stop()
        }
    }, [introDone])

    // ── Canvas + ScrollTrigger setup (runs once frames are ready) ─────────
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

            const vw = window.innerWidth
            const vh = window.innerHeight
            const imgRatio  = img.naturalWidth / img.naturalHeight
            const viewRatio = vw / vh

            let drawW, drawH, offX, offY
            if (viewRatio > imgRatio) {
                drawW = vw
                drawH = vw / imgRatio
                offX  = 0
                offY  = (vh - drawH) / 2
            } else {
                drawH = vh
                drawW = vh * imgRatio
                offX  = (vw - drawW) / 2
                offY  = 0
            }

            ctx.clearRect(0, 0, vw, vh)
            ctx.drawImage(img, offX, offY, drawW, drawH)
        }

        resize()
        drawFrame(1)
        window.addEventListener("resize", resize)

        // Lenis smooth scroll
        const lenis = new Lenis({ duration: 1.2 })
        lenisRef.current = lenis
        lenis.stop() // always stopped until introDone
        const raf = (time) => lenis.raf(time * 1000)
        lenis.on("scroll", ScrollTrigger.update)
        gsap.ticker.add(raf)
        gsap.ticker.lagSmoothing(0)

        // Frame scrub ScrollTrigger
        const sequenceState = { frame: 1 }
        const tl = gsap.timeline({
            scrollTrigger: {
                trigger: stageRef.current,
                start:   "top top",
                end:     "bottom bottom",
                scrub:   0.5,
            },
        })

        tl.to(sequenceState, {
            frame:    FRAME_COUNT,
            ease:     "none",
            duration: 1,
            onUpdate: () => {
                const n = Math.max(1, Math.min(FRAME_COUNT, Math.round(sequenceState.frame)))
                if (n !== currentFrameRef.current) {
                    currentFrameRef.current = n
                    drawFrame(n)
                }
            },
        }, 0)

        // White fade at 82% scroll
        tl.to(whiteRef.current, {
            opacity:  1,
            ease:     "none",
            duration: 0.18,
        }, 0.82)

        // Background audio fade out at 82% scroll
        const audioState = { volume: 1 }
        tl.to(audioState, {
            volume:   0,
            ease:     "none",
            duration: 0.18,
            onUpdate: () => {
                if (bgAudioRef.current) bgAudioRef.current.volume = audioState.volume
            },
            onComplete: () => {
                if (bgAudioRef.current) bgAudioRef.current.pause()
            },
        }, 0.82)

        return () => {
            window.removeEventListener("resize", resize)
            lenis.destroy()
            gsap.ticker.remove(raf)
            ScrollTrigger.getAll().forEach((t) => t.kill())
        }
    }, [ready])

    // ── First scroll: stop loop, let video play to end ────────────────────
    const handleFirstScroll = (e) => {
        if (scrollFiredRef.current) return
        if (!started) return
        scrollFiredRef.current = true

        const video = heroVideoRef.current
        if (!video) return

        video.loop = false
        // If already past 90% of duration, restart so user sees the ending
        if (video.currentTime > video.duration * 0.9) {
            video.currentTime = 0
        }
        video.play()
    }

    // ── Video ended: transition to frame scroll section ───────────────────
    const handleVideoEnded = () => {
        if (introDoneRef.current) return
        introDoneRef.current = true

        gsap.to(heroRef.current, {
            opacity:  0,
            duration: 0.8,
            ease:     "power2.inOut",
            onComplete: () => setIntroDone(true),
        })
    }

    // ── Enter button ──────────────────────────────────────────────────────
    const handleBegin = () => {
        setStarted(true)
        const video = heroVideoRef.current
        video.muted  = false
        video.loop   = true
        video.play()
    }

    return (
        <div
            style={{ background: "#0a0a0a" }}
            onWheel={handleFirstScroll}
        >
            {/* Background audio for scroll phase */}
            <audio
                ref={bgAudioRef}
                src="/landing-video/scroll-audio.mp3"
                loop
                preload="auto"
                style={{ display: "none" }}
            />

            {/* Loading screen */}
            {!ready && (
                <div style={{
                    position: "fixed", inset: 0, background: "#0a0a0a",
                    display: "flex", alignItems: "center", justifyContent: "center",
                    color: "#555", fontFamily: "monospace", fontSize: 13, zIndex: 100,
                }}>
                    loading — {loadProgress}%
                </div>
            )}

            {/* Hero video section */}
            {ready && (
                <div
                    ref={heroRef}
                    style={{
                        position:      "fixed",
                        inset:         0,
                        zIndex:        50,
                        background:    "#0a0a0a",
                        display:       "flex",
                        alignItems:    "center",
                        justifyContent:"center",
                        pointerEvents: introDone ? "none" : "auto",
                    }}
                >
                    <video
                        ref={heroVideoRef}
                        src="/landing-video/part1.mp4"
                        playsInline
                        onEnded={handleVideoEnded}
                        style={{
                            position:   "absolute",
                            inset:      0,
                            width:      "100%",
                            height:     "100%",
                            objectFit:  "cover",
                        }}
                    />

                    {!started && (
                        <button
                            onClick={handleBegin}
                            style={{
                                position:       "relative",
                                zIndex:         2,
                                background:     "rgba(255,255,255,0.08)",
                                border:         "1px solid rgba(255,255,255,0.3)",
                                color:          "#eee",
                                padding:        "14px 32px",
                                fontFamily:     "monospace",
                                fontSize:       13,
                                letterSpacing:  "0.08em",
                                cursor:         "pointer",
                                borderRadius:   "999px",
                                backdropFilter: "blur(4px)",
                            }}
                        >
                            enter
                        </button>
                    )}
                </div>
            )}

            {/* Frame scroll section */}
            <section
                ref={stageRef}
                style={{ height: "400vh", position: "relative" }}
            >
                <div style={{ position: "sticky", top: 0, height: "100vh", overflow: "hidden" }}>
                    <canvas
                        ref={canvasRef}
                        style={{ position: "absolute", inset: 0 }}
                    />
                    <div
                        ref={whiteRef}
                        style={{
                            position:      "absolute",
                            inset:         0,
                            background:    "#f4f6f7",
                            opacity:       0,
                            pointerEvents: "none",
                        }}
                    />
                </div>
            </section>

            <section style={{ height: "100vh", background: "#f4f6f7" }} />
        </div>
    )
}
