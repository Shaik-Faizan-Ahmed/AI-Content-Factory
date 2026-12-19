import { useState, useRef, useEffect } from "react"
import { useNavigate } from "react-router-dom"
import { useAuth } from "../context/AuthContext"

function Navbar({ transparent = false, glass = false, hidden = false }) {
    const navigate = useNavigate()
    const { user, logout } = useAuth()
    const [dropdownOpen, setDropdownOpen] = useState(false)
    const dropdownRef = useRef(null)

    // Close dropdown when clicking outside
    useEffect(() => {
        const handler = (e) => {
            if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
                setDropdownOpen(false)
            }
        }
        document.addEventListener("mousedown", handler)
        return () => document.removeEventListener("mousedown", handler)
    }, [])

    const handleLogout = () => {
        logout()
        navigate("/")
    }

    return (
        <nav style={{
            position: "fixed",
            top: 0, left: 0, right: 0,
            zIndex: 1000,
            transform: hidden ? "translateY(-110%)" : "translateY(0)",
            opacity: hidden ? 0 : 1,
            pointerEvents: hidden ? "none" : "auto",
            transition: "transform 420ms cubic-bezier(0.22, 1, 0.36, 1), opacity 260ms ease, background 260ms ease",
            background: transparent ? "transparent" : glass ? "rgba(255,255,255,0.82)" : "#ffffff",
            backdropFilter: glass ? "blur(16px)" : "none",
            WebkitBackdropFilter: glass ? "blur(16px)" : "none",
            borderBottom: glass ? "1px solid rgba(25,30,38,0.08)" : "none",
            boxSizing: "border-box",
            padding: "0 40px",
            display: "flex",
            alignItems: "center",
            height: "56px",
            WebkitFontSmoothing: "antialiased",
        }}>
            <div style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                width: "100%",
                height: "32px",
                boxSizing: "border-box",
                color: transparent ? "#ffffff" : "rgb(12,12,12)",
                position: "relative",
            }}>

                {/* LOGO */}
                <div
                    onClick={() => navigate(user ? "/dashboard" : "/")}
                    style={{ fontWeight: "700", fontSize: "18px", color: transparent ? "#ffffff" : "rgb(12,12,12)", letterSpacing: "-0.5px", cursor: "pointer", lineHeight: "24px", userSelect: "none" }}
                >
                    nova
                </div>

                {/* CENTER NAV — only when logged in */}
                {user && (
                    <div style={{ display: "flex", gap: "32px", alignItems: "center", position: "absolute", left: "50%", transform: "translateX(-50%)" }}>
                        {[
                            { label: "Dashboard", path: "/dashboard" },
                            { label: "Projects",  path: "/projects"  },
                            { label: "Calendar",  path: "/calendar"  },
                            { label: "Generate",  path: "/generate"  },
                            { label: "Brand Profile", path: "/brand-profile" },
                        ].map(({ label, path }) => (
                            <a
                                key={label}
                                onClick={() => navigate(path)}
                                style={{ fontSize: "11px", fontWeight: "600", letterSpacing: "0.09em", color: transparent ? "#ffffff" : "rgb(12,12,12)", textDecoration: "none", lineHeight: "24px", opacity: 0.9, cursor: "pointer" }}
                            >
                                {label.toUpperCase()}
                            </a>
                        ))}
                    </div>
                )}

                {/* RIGHT SIDE */}
                <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>

                    {user ? (
                        /* ── LOGGED IN: account icon + dropdown ── */
                        <div ref={dropdownRef} style={{ position: "relative" }}>
                            <button
                                onClick={() => setDropdownOpen(o => !o)}
                                style={{
                                    width: "34px",
                                    height: "34px",
                                    borderRadius: "50%",
                                    border: transparent ? "1.5px solid rgba(255,255,255,0.75)" : "1.5px solid rgb(200,200,200)",
                                    background: transparent ? "rgba(255,255,255,0.15)" : "rgb(12,12,12)",
                                    color: "#fff",
                                    fontSize: "14px",
                                    fontWeight: "600",
                                    cursor: "pointer",
                                    display: "flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    letterSpacing: "0px",
                                }}
                            >
                                {(user.name || user.email || "U")[0].toUpperCase()}
                            </button>

                            {dropdownOpen && (
                                <div style={{
                                    position: "absolute",
                                    top: "calc(100% + 8px)",
                                    right: 0,
                                    background: "#ffffff",
                                    border: "1px solid rgb(230,230,230)",
                                    borderRadius: "10px",
                                    boxShadow: "0 8px 24px rgba(0,0,0,0.10)",
                                    minWidth: "180px",
                                    overflow: "hidden",
                                    zIndex: 9999,
                                }}>
                                    <div style={{
                                        padding: "12px 16px",
                                        borderBottom: "1px solid rgb(240,240,240)",
                                    }}>
                                        <div style={{ fontSize: "13px", fontWeight: "600", color: "rgb(12,12,12)" }}>
                                            {user.name || "User"}
                                        </div>
                                        <div style={{ fontSize: "11px", color: "rgb(130,130,130)", marginTop: "2px" }}>
                                            {user.email}
                                        </div>
                                    </div>

                                    <DropdownItem label="Settings" onClick={() => { navigate("/settings"); setDropdownOpen(false) }} />
                                    <DropdownItem label="Logout" onClick={handleLogout} danger />
                                </div>
                            )}
                        </div>
                    ) : (
                        /* ── LOGGED OUT: Sign In + Sign Up ── */
                        <>
                            <button
                                onClick={() => navigate("/login")}
                                style={{ padding: "5px 14px", fontSize: "12.5px", fontWeight: "500", color: transparent ? "#ffffff" : "rgb(12,12,12)", background: "transparent", border: transparent ? "1px solid rgba(255,255,255,0.65)" : "1px solid rgb(200,200,200)", borderRadius: "999px", cursor: "pointer", lineHeight: "20px", whiteSpace: "nowrap" }}
                            >
                                Sign In
                            </button>
                            <button
                                onClick={() => navigate("/signup")}
                                style={{ padding: "5px 16px", fontSize: "12.5px", fontWeight: "600", color: "#fff", background: "rgb(12,12,12)", border: "none", borderRadius: "999px", cursor: "pointer", lineHeight: "20px", whiteSpace: "nowrap" }}
                            >
                                Sign Up
                            </button>
                        </>
                    )}
                </div>
            </div>
        </nav>
    )
}

function DropdownItem({ label, onClick, danger }) {
    const [hovered, setHovered] = useState(false)
    return (
        <button
            onClick={onClick}
            onMouseEnter={() => setHovered(true)}
            onMouseLeave={() => setHovered(false)}
            style={{
                display: "block",
                width: "100%",
                textAlign: "left",
                padding: "10px 16px",
                fontSize: "13px",
                fontWeight: "500",
                color: danger ? "#c0392b" : "rgb(12,12,12)",
                background: hovered ? "rgb(248,248,248)" : "transparent",
                border: "none",
                cursor: "pointer",
            }}
        >
            {label}
        </button>
    )
}

export default Navbar
