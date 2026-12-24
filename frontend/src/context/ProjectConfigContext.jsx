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
    includeBrandOpening: true,
    includeBrandClosing: true,
    // Only used/shown in add-format mode, where "Shared Settings" (which
    // normally carries scriptType) is hidden since it's frozen from the
    // existing project — video still needs a script type, so it moves here.
    videoType:    "educational",
    configured:   false,
}

const DEFAULT_PODCAST_SETTINGS = {
    numHosts:          2,
    hostVoices:        ["narrator", "energetic"],
    duration:          300,
    conversationStyle: "casual",
    customScript:      "",
    includeBrandOpening: true,
    includeBrandClosing: true,
    configured:        false,
}

const DEFAULT_BLOG_SETTINGS = {
    articleType: "auto",
    suggestedTitle: "",
    audience: "",
    tone: "auto",
    length: 1,
    customInstructions: "",
    tableOfContents: true,
    keyTakeaways: true,
    faqs: false,
    prosCons: false,
    callouts: false,
    imageMode: "generate",
    imageData: "",
    imageQueries: [],
    imageAttribution: null,
    configured: false,
}

const DEFAULT_SOCIAL_POSTS_SETTINGS = {
    platforms: ["linkedin"], postType: "single", postCount: 1, length: "standard",
    approach: "explain", cta: "none", hashtagMode: "suggest", customHashtags: "", visualMode: "generate", visualStyle: "editorial", customInstructions: "", configured: false,
}

const DEFAULT_STATE = {
    topic:            "",
    formats:          ["video"],
    mode:             "autopilot",
    deferPublishing:  false,
    scriptType:       "educational",
    aiModel:          "cloud_ai",
    language:         "English",
    videoSettings:    DEFAULT_VIDEO_SETTINGS,
    podcastSettings:  DEFAULT_PODCAST_SETTINGS,
    blogSettings:     DEFAULT_BLOG_SETTINGS,
    socialPostsSettings: DEFAULT_SOCIAL_POSTS_SETTINGS,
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

    const updatePodcastSettings = (patch) => {
        setConfig((prev) => ({
            ...prev,
            podcastSettings: { ...prev.podcastSettings, ...patch, configured: true },
        }))
    }

    const updateBlogSettings = (patch) => {
        setConfig((prev) => ({
            ...prev,
            blogSettings: { ...prev.blogSettings, ...patch, configured: true },
        }))
    }

    const updateSocialPostsSettings = (patch) => {
        setConfig((prev) => ({
            ...prev,
            socialPostsSettings: { ...prev.socialPostsSettings, ...patch, configured: true },
        }))
    }

    const resetConfig = () => setConfig(DEFAULT_STATE)

    return (
        <ProjectConfigContext.Provider value={{ config, updateConfig, updateVideoSettings, updatePodcastSettings, updateBlogSettings, updateSocialPostsSettings, resetConfig }}>
            {children}
        </ProjectConfigContext.Provider>
    )
}

export function useProjectConfig() {
    const ctx = useContext(ProjectConfigContext)
    if (!ctx) throw new Error("useProjectConfig must be used inside ProjectConfigProvider")
    return ctx
}
