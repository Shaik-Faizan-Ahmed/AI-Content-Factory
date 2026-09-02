import { createContext, useContext, useState } from "react"

const ProjectConfigContext = createContext(null)

const DEFAULT_VIDEO_SETTINGS = {
    duration:     60,
    voice:        "narrator",
    style:        "anime",
    subtitles:    true,
    aspectRatio:  "16:9",
    imageSource:  "ai",
    customScript: "",
    configured:   false,
}

const DEFAULT_STATE = {
    topic:           "",
    formats:         ["video"],
    mode:            "autopilot",
    scriptType:      "educational",
    aiModel:         "cloud_ai",
    language:        "English",
    videoSettings:   DEFAULT_VIDEO_SETTINGS,
}

export function ProjectConfigProvider({ children }) {
    const [config, setConfig] = useState(DEFAULT_STATE)

    const updateConfig = (patch) => {
        setConfig((prev) => ({ ...prev, ...patch }))
    }

    const updateVideoSettings = (patch) => {
        setConfig((prev) => ({
            ...prev,
            videoSettings: { ...prev.videoSettings, ...patch, configured: true },
        }))
    }

    const resetConfig = () => setConfig(DEFAULT_STATE)

    return (
        <ProjectConfigContext.Provider value={{ config, updateConfig, updateVideoSettings, resetConfig }}>
            {children}
        </ProjectConfigContext.Provider>
    )
}

export function useProjectConfig() {
    const ctx = useContext(ProjectConfigContext)
    if (!ctx) throw new Error("useProjectConfig must be used inside ProjectConfigProvider")
    return ctx
}
