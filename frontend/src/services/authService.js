import api from "./api"

export const signup = async ({ name, email, password }) => {
    const response = await api.post("/auth/signup", { name, email, password })
    return response.data  // { token, user_id, email, name }
}

export const login = async ({ email, password }) => {
    const response = await api.post("/auth/login", { email, password })
    return response.data  // { token, user_id, email, name }
}

export const getMe = async () => {
    const response = await api.get("/auth/me")
    return response.data  // { user_id, email, name }
}
