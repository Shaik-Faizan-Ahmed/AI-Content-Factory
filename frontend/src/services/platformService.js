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

export const getWordPressStatus = async () => {
    const response = await api.get("/auth/wordpress/status")
    return response.data
}

export const connectWordPress = async (siteUrl, username, appPassword) => {
    const response = await api.post("/auth/wordpress/connect", {
        site_url: siteUrl,
        username: username,
        app_password: appPassword,
    })
    return response.data
}

export const disconnectWordPress = async () => {
    const response = await api.delete("/auth/wordpress/disconnect")
    return response.data
}
