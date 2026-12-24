import api from "./api"

export const getProject = async (projectId) => {
    const response = await api.get(`/projects/${projectId}`)
    return response.data
}

export const getProjectState = async (projectId) => {
    const response = await api.get(`/projects/${projectId}/state`)
    return response.data
}

export const getProjects = async () => {
    const response = await api.get("/projects")
    return response.data
}

export const getCalendarPublications = async (params) => {
    const response = await api.get("/calendar/publications", { params })
    return response.data.publications || []
}

export const schedulePublication = async (payload) => {
    const response = await api.post("/calendar/publications", payload)
    return response.data
}

export const reschedulePublication = async (id, payload) => {
    const response = await api.put(`/calendar/publications/${id}`, payload)
    return response.data
}

export const cancelPublication = async (id) => {
    const response = await api.delete(`/calendar/publications/${id}`)
    return response.data
}

export const createProject = async (payload) => {
    const response = await api.post("/projects", payload)
    return response.data
}

export const getBrandProfile = async () => {
    const response = await api.get("/brand-profile")
    return response.data.profile || {}
}

export const saveBrandProfile = async (profile) => {
    const response = await api.put("/brand-profile", { profile })
    return response.data.profile || profile
}

export const searchBlogCoverImages = async (query) => {
    const response = await api.get("/blog/images/search", { params: { query } })
    return response.data.results || []
}

export const getProjectTracks = async (projectId) => {
    const response = await api.get(`/projects/${projectId}/tracks`)
    return response.data
}

export const getTrackState = async (projectId, format) => {
    const response = await api.get(`/projects/${projectId}/tracks/${format}/state`)
    return response.data
}

export const saveSocialPosts = async (projectId, posts) => {
    const response = await api.put(`/projects/${projectId}/tracks/social_posts/state`, { posts })
    return response.data
}

export const downloadSocialPostsAssets = async (projectId) => {
    const response = await api.get(`/projects/${projectId}/tracks/social_posts/download`, { responseType: "blob" })
    const url = URL.createObjectURL(response.data)
    const link = document.createElement("a")
    link.href = url
    link.download = "social-post-assets.zip"
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export const downloadPodcast = async (projectId) => {
    const response = await api.get(`/projects/${projectId}/tracks/podcast/download`, {
        responseType: "blob",
    })
    const url = URL.createObjectURL(response.data)
    const link = document.createElement("a")
    link.href = url
    link.download = "podcast.mp3"
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export const continueTrack = async (projectId, format, stage, platforms = []) => {
    const response = await api.post(`/projects/${projectId}/tracks/${format}/continue`, { stage, platforms })
    return response.data
}

export const regenerateTrackStage = async (projectId, format, stage) => {
    const response = await api.post(`/projects/${projectId}/tracks/${format}/regenerate`, { stage })
    return response.data
}

export const continueProject = async (projectId, stage, platforms = ["youtube"]) => {
    const response = await api.post(`/projects/${projectId}/continue`, { stage, platforms })
    return response.data
}

export const regenerateStage = async (projectId, stage) => {
    const response = await api.post(`/projects/${projectId}/regenerate`, { stage })
    return response.data
}

export const republishProject = async (projectId, platforms = ["youtube"]) => {
    const response = await api.post(`/projects/${projectId}/republish`, { platforms })
    return response.data
}

export const republishTrack = async (projectId, format) => {
    const response = await api.post(`/projects/${projectId}/tracks/${format}/republish`)
    return response.data
}

export const skipPublish = async (projectId) => {
    const response = await api.post(`/projects/${projectId}/skip-publish`)
    return response.data
}

export const addFormatToProject = async (projectId, format, settings = {}) => {
    const response = await api.post(`/projects/${projectId}/tracks`, { format, ...settings })
    return response.data
}

export const deleteProject = async (projectId) => {
    const response = await api.delete(`/projects/${projectId}`)
    return response.data
}

export const subscribeToProjectEvents = (projectId, onMessage, onError) => {
    const token = localStorage.getItem("auth_token")
    const url = `${api.defaults.baseURL}/projects/${projectId}/events?token=${encodeURIComponent(token || "")}`
    const source = new EventSource(url)
    source.onmessage = (event) => {
        try { onMessage(JSON.parse(event.data)) }
        catch (e) { console.error("Failed to parse SSE payload", e) }
    }
    source.onerror = (event) => { if (onError) onError(event) }
    return source
}

export const subscribeToTrackEvents = (projectId, format, onMessage, onError) => {
    const token = localStorage.getItem("auth_token")
    const url = `${api.defaults.baseURL}/projects/${projectId}/tracks/${format}/events?token=${encodeURIComponent(token || "")}`
    const source = new EventSource(url)
    source.onmessage = (event) => {
        try { onMessage(JSON.parse(event.data)) }
        catch (e) { console.error("Failed to parse track SSE payload", e) }
    }
    source.onerror = (event) => { if (onError) onError(event) }
    return source
}
