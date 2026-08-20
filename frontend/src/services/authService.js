import { apiClient } from './api.js'

export const authService = {
  login: async (email, password) => {
    const response = await apiClient.post('/auth/login', { email, password })
    return response.data
  },
  register: async (email, password, fullName) => {
    const response = await apiClient.post('/auth/register', {
      email, password, full_name: fullName
    })
    return response.data
  },
  getCurrentUser: async () => {
    const response = await apiClient.get('/auth/me')
    return response.data
  }
}
