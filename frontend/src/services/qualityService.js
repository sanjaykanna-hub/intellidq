import { apiClient } from './api.js'

export const qualityService = {
  getQualityResult: async (datasetId, versionId) => {
    const response = await apiClient.get(`/datasets/${datasetId}/quality`, {
      params: versionId ? { version_id: versionId } : {}
    })
    return response.data
  },
  getQualityHistory: async (datasetId) => {
    const response = await apiClient.get(`/datasets/${datasetId}/quality/history`)
    return response.data
  },
  getQualityIssues: async (datasetId, versionId) => {
    const response = await apiClient.get(`/datasets/${datasetId}/quality/issues`, {
      params: versionId ? { version_id: versionId } : {}
    })
    return response.data
  }
}
