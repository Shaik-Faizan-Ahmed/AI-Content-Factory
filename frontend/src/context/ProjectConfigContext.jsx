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
    // Only used/shown in add-format mode, where "Shared Settings" (which
    // normally carries scriptType) is hidden since it's frozen from the
    // existing project — video still needs a script type, so it moves here.
    videoType:    "educational",
    configured:   false,
}

const DEFAULT_STATE = {
    topic:            "",
    formats:          ["video"],
    mode:             "autopilot",
    scriptType:       "educational",
    aiModel:          "cloud_ai",
    language:         "English",
    videoSettings:    DEFAULT_VIDEO_SETTINGS,
    // Add-format mode: set once by GenerateProjectPage when it detects
    // ?project_id=&mode=add_format in the URL. Kept in context (not just
    // the URL) so GenerateVideoSettingsPage still knows it's in this mode
    // after the /generate -> /generate/video navigation, which has no
    // query string of its own.
    addFormatMode:    false,
    targetProjectId:  null,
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
