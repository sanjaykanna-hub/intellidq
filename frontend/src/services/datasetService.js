import { apiClient } from './api.js'

export const datasetService = {
  getDatasets: async (params = {}) => {
    const response = await apiClient.get('/datasets', { params })
    return response.data
  },
  getDataset: async (id) => {
    const response = await apiClient.get(`/datasets/${id}`)
    return response.data
  },
  uploadDataset: async (file, name, description) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('name', name)
    if (description) formData.append('description', description)
    const response = await apiClient.post('/datasets/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    return response.data
  },
  analyzeDataset: async (id, options = {}) => {
    const response = await apiClient.post(`/datasets/${id}/analyze`, options)
    return response.data
  },
  getVersions: async (id) => {
    const response = await apiClient.get(`/datasets/${id}/versions`)
    return response.data
  },
  getVersionDetail: async (datasetId, versionId) => {
    const response = await apiClient.get(`/datasets/${datasetId}/versions/${versionId}`)
    return response.data
  },
  uploadVersion: async (datasetId, file) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await apiClient.post(`/datasets/${datasetId}/versions`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    return response.data
  },
  renameDataset: async (id, name) => {
    const response = await apiClient.patch(`/datasets/${id}`, { name })
    return response.data
  },
  deleteDataset: async (id) => {
    const response = await apiClient.delete(`/datasets/${id}`)
    return response.data
  }
}


