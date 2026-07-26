import { useEffect, useRef } from "react"
import { Canvas, useThree, useFrame } from "@react-three/fiber"
import gsap from "gsap"
import { ScrollTrigger } from "gsap/ScrollTrigger"
import Lenis from "lenis"

gsap.registerPlugin(ScrollTrigger)

function LaptopBox() {
    return (
        <group position={[0, 0, 0]}>
            <mesh position={[0, -0.05, 0]}>
                <boxGeometry args={[1.4, 0.08, 1]} />
                <meshStandardMaterial color="#2b2b2b" />
            </mesh>
            <mesh position={[0, 0.55, -0.48]} rotation={[-0.15, 0, 0]}>
                <boxGeometry args={[1.4, 0.9, 0.05]} />
                <meshStandardMaterial color="#1a1a1a" />
            </mesh>
            <mesh position={[0, 0.55, -0.45]} rotation={[-0.15, 0, 0]}>
                <planeGeometry args={[1.25, 0.75]} />
                <meshStandardMaterial color="#3fa9f5" emissive="#3fa9f5" emissiveIntensity={0.6} />
            </mesh>
        </group>
    )
}

function CameraRig() {
    const { camera } = useThree()
    const state = useRef({ z: 8, y: 1.5 })

    useEffect(() => {
        const tl = gsap.timeline({
            scrollTrigger: {
                trigger: "#spike-scroll",
                start: "top top",
                end: "bottom bottom",
                scrub: 1,
            },
        })
        tl.to(state.current, { z: 1.2, y: 0.2, ease: "none" })
        return () => tl.kill()
    }, [])

    useFrame(() => {
        camera.position.set(0, state.current.y, state.current.z)
        camera.lookAt(0, 0.3, 0)
    })

    return null
}

export default function SpikePage() {
    useEffect(() => {
        const lenis = new Lenis({ duration: 1.2 })
        const raf = (time) => lenis.raf(time * 1000)

        lenis.on("scroll", ScrollTrigger.update)
        gsap.ticker.add(raf)
        gsap.ticker.lagSmoothing(0)

        return () => {
            lenis.destroy()
            gsap.ticker.remove(raf)
        }
    }, [])

    return (
        <div id="spike-scroll" style={{ height: "300vh", position: "relative", background: "#050505" }}>
            <div style={{ position: "fixed", inset: 0 }}>
                <Canvas camera={{ position: [0, 1.5, 8], fov: 35 }}>
                    <ambientLight intensity={0.4} />
                    <directionalLight position={[3, 5, 2]} intensity={1} />
                    <LaptopBox />
                    <CameraRig />
                </Canvas>
            </div>
            <div style={{ position: "fixed", top: 20, left: 20, color: "#888", fontFamily: "monospace", fontSize: 12 }}>
                Scroll to test camera dolly
            </div>
        </div>
    )
}
