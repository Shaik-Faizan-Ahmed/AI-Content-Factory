import api from "./api"

export const getYouTubeStatus = async () => {
    const response = await api.get("/auth/youtube/status")
    return response.data
}

export const connectYouTube = async () => {
    const response = await api.get("/auth/youtube/connect")
    return response.data.url
}

export const disconnectYouTube = async () => {
    const response = await api.delete("/auth/youtube/disconnect")
    return response.data
}
