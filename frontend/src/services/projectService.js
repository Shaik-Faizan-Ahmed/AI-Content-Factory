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

export const createProject = async (payload) => {
    const response = await api.post("/projects", payload)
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

export const skipPublish = async (projectId) => {
    const response = await api.post(`/projects/${projectId}/skip-publish`)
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
        try {
            onMessage(JSON.parse(event.data))
        } catch (e) {
            console.error("Failed to parse SSE payload", e)
        }
    }

    source.onerror = (event) => {
        if (onError) onError(event)
    }

    return source
}
