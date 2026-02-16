/**
 * API Client with JWT Authentication
 * 
 * This client wraps the apiFetch function to automatically include JWT tokens
 * and handle token refresh for backward compatibility with axios-based code.
 */

import { apiFetch, apiGet, apiPost, apiDelete, apiPut } from '../api/apiClient'

// const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

/**
 * Wrapper object that provides axios-like interface using fetch
 * This maintains backward compatibility while using JWT auth
 */
export const apiClient = {
  get: async <T,>(url: string, config?: any) => {
    try {
      const data = await apiGet<T>(url, config)
      return { data, status: 200, statusText: 'OK' }
    } catch (error) {
      console.error('API Error:', error)
      throw error
    }
  },

  post: async <T,>(url: string, data?: any, config?: any) => {
    try {
      const responseData = await apiPost<T>(url, data, config)
      return { data: responseData, status: 200, statusText: 'OK' }
    } catch (error) {
      console.error('API Error:', error)
      throw error
    }
  },

  put: async <T,>(url: string, data?: any, config?: any) => {
    try {
      const responseData = await apiPut<T>(url, data, config)
      return { data: responseData, status: 200, statusText: 'OK' }
    } catch (error) {
      console.error('API Error:', error)
      throw error
    }
  },

  delete: async <T,>(url: string, config?: any) => {
    try {
      const data = await apiDelete<T>(url, config)
      return { data, status: 200, statusText: 'OK' }
    } catch (error) {
      console.error('API Error:', error)
      throw error
    }
  },

  // Direct fetch method for advanced usage
  fetch: apiFetch,
}

export default apiClient
