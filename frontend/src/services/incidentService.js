import { apiClient } from './api.js'

export const incidentService = {
  getIncidents: async (params = {}) => {
    const response = await apiClient.get('/incidents', { params })
    return response.data
  },
  getIncident: async (id) => {
    const response = await apiClient.get(`/incidents/${id}`)
    return response.data
  },
  updateIncident: async (id, data) => {
    const response = await apiClient.patch(`/incidents/${id}`, data)
    return response.data
  }
}
