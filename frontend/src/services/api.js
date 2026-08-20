import axios from 'axios'

export const apiClient = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  }
})

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('intellidq_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('intellidq_token')
      window.location.href = '/login'
    }
    
    const errObj = error.response?.data || { error: 'Unknown Error', message: error.message }
    return Promise.reject(errObj)
  }
)

export const get = (url, config) => apiClient.get(url, config)
export const post = (url, data, config) => apiClient.post(url, data, config)
export const put = (url, data, config) => apiClient.put(url, data, config)
export const patch = (url, data, config) => apiClient.patch(url, data, config)
export const del = (url, config) => apiClient.delete(url, config)
