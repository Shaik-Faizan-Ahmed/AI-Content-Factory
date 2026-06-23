import { createContext, useContext, useState, useEffect } from "react"

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
    const [user, setUser] = useState(null)       // { user_id, email, name }
    const [token, setToken] = useState(null)
    const [loading, setLoading] = useState(true)  // true while we check localStorage

    // On mount — restore session from localStorage
    useEffect(() => {
        const savedToken = localStorage.getItem("auth_token")
        const savedUser  = localStorage.getItem("auth_user")
        if (savedToken && savedUser) {
            try {
                setToken(savedToken)
                setUser(JSON.parse(savedUser))
            } catch {
                localStorage.removeItem("auth_token")
                localStorage.removeItem("auth_user")
            }
        }
        setLoading(false)
    }, [])

    const login = (tokenValue, userData) => {
        localStorage.setItem("auth_token", tokenValue)
        localStorage.setItem("auth_user", JSON.stringify(userData))
        setToken(tokenValue)
        setUser(userData)
    }

    const logout = () => {
        localStorage.removeItem("auth_token")
        localStorage.removeItem("auth_user")
        setToken(null)
        setUser(null)
    }

    return (
        <AuthContext.Provider value={{ user, token, loading, login, logout }}>
            {children}
        </AuthContext.Provider>
    )
}

export function useAuth() {
    const ctx = useContext(AuthContext)
    if (!ctx) throw new Error("useAuth must be used inside AuthProvider")
    return ctx
}
