import { createContext, useContext, useEffect, useState } from "react"
import { useAuth } from "./AuthContext"
import { getBrandProfile, saveBrandProfile as persistBrandProfile } from "../services/projectService"

export const EMPTY_BRAND_PROFILE = {
    common: {
        brand_name: "", description: "", positioning: "", audience: "", voice: "", personality: "",
        preferred_terms: "", avoided_terms: "", guardrails: "", storytelling: "", default_cta: "",
        default_cta_url: "", keywords: "", hashtags: "", brand_colors: "", visual_style: "",
        logo_data_url: "", watermark_brand_name: false,
    },
    video: {
        script_type: "", visual_style: "", voice: "", opening_instruction: "", closing_instruction: "",
        pacing: "", visual_motifs: "", youtube_category_id: "", youtube_playlist_id: "",
    },
    blog: {
        article_type: "", editorial_rules: "", opening_instruction: "", closing_instruction: "",
        focus_keywords: "", internal_links: "", author_name: "", wordpress_category: "", wordpress_tags: "",
    },
    podcast: {
        show_name: "", host_roles: "", host_voice_1: "", host_voice_2: "", opening_instruction: "",
        closing_instruction: "", show_notes_style: "", keywords: "",
    },
    social: {
        script_type: "", hook_instruction: "", ending_instruction: "", signature_phrases: "",
        emoji_policy: "", visual_style: "", hashtags: "",
    },
}

const BrandProfileContext = createContext(null)

function mergeProfile(value) {
    const source = value && typeof value === "object" ? value : {}
    return Object.fromEntries(Object.entries(EMPTY_BRAND_PROFILE).map(([section, defaults]) => [
        section, { ...defaults, ...(source[section] && typeof source[section] === "object" ? source[section] : {}) },
    ]))
}

export function BrandProfileProvider({ children }) {
    const { user, loading: authLoading } = useAuth()
    const [profile, setProfile] = useState(EMPTY_BRAND_PROFILE)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState("")

    useEffect(() => {
        let active = true
        if (authLoading) return () => { active = false }
        if (!user) {
            setProfile(EMPTY_BRAND_PROFILE)
            setLoading(false)
            return () => { active = false }
        }
        setLoading(true)
        getBrandProfile()
            .then(value => { if (active) setProfile(mergeProfile(value)) })
            .catch(err => { if (active) setError(err?.response?.data?.detail || "Could not load the brand profile.") })
            .finally(() => { if (active) setLoading(false) })
        return () => { active = false }
    }, [user, authLoading])

    const saveProfile = async (nextProfile) => {
        setError("")
        const saved = await persistBrandProfile(mergeProfile(nextProfile))
        const normalized = mergeProfile(saved)
        setProfile(normalized)
        return normalized
    }

    return <BrandProfileContext.Provider value={{ profile, loading, error, setError, saveProfile }}>
        {children}
    </BrandProfileContext.Provider>
}

export function useBrandProfile() {
    const value = useContext(BrandProfileContext)
    if (!value) throw new Error("useBrandProfile must be used inside BrandProfileProvider")
    return value
}
