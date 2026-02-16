/**
 * Dataset Service
 * 
 * Manages all API calls related to datasets including CRUD, CSV import,
 * synthetic generation, and evaluation.
 */

import apiClient from './apiClient'

export interface DatasetRecord {
  id: string
  text: string
  category?: string
  metadata?: Record<string, any>
}

export interface Dataset {
  id: string
  name: string
  description?: string
  source: 'csv' | 'manual' | 'synthetic'
  status: 'active' | 'inactive' | 'archived'
  record_count: number
  has_ground_truth: boolean
  created: string
  updated: string
  records?: DatasetRecord[]
}

export interface DatasetListResponse {
  datasets: Dataset[]
  total_count: number
  active_count: number
  timestamp: string
}

export interface EvaluationMetrics {
  dataset_id: string
  dataset_name: string
  total_records: number
  matched_count: number
  no_match_count: number
  match_percentage: number
  accuracy?: number
  precision?: number
  recall?: number
  false_positive_rate?: number
  false_negative_rate?: number
  category_breakdown: any[]
  rules_used: any[]
  evaluation_timestamp: string
  evaluation_duration_seconds: number
}

export interface SyntheticDatasetResponse {
  dataset_id: string
  example_count: number
  created_records: number
  failed_records: number
  generation_time_seconds: number
  message: string
}

export interface CriteriaClassOption {
  class_name: string
  rule: string
}

// Retry configuration
const RETRY_CONFIG = {
  maxRetries: 3,
  baseDelay: 1000,
  maxDelay: 10000,
}

async function retryWithBackoff<T>(
  fn: () => Promise<T>,
  maxRetries = RETRY_CONFIG.maxRetries
): Promise<T> {
  let lastError: any

  for (let i = 0; i < maxRetries; i++) {
    try {
      return await fn()
    } catch (error: any) {
      lastError = error

      // Don't retry on client errors (4xx) except 429
      if (error.response?.status && error.response.status < 500 && error.response.status !== 429) {
        throw error
      }

      if (i < maxRetries - 1) {
        const delay = Math.min(
          RETRY_CONFIG.baseDelay * Math.pow(2, i),
          RETRY_CONFIG.maxDelay
        )
        await new Promise(resolve => setTimeout(resolve, delay))
      }
    }
  }

  throw lastError
}

/**
 * Dataset Service - API operations
 */
export const datasetService = {
  /**
   * Create a new dataset with manual records
   */
  async createDataset(
    name: string,
    records: DatasetRecord[],
    source: 'manual' | 'synthetic' = 'manual',
    description?: string,
    has_ground_truth: boolean = false
  ): Promise<Dataset> {
    return retryWithBackoff(async () => {
      const response = await apiClient.post<Dataset>('/api/v1/datasets', {
        name,
        source,
        records,
        description,
        has_ground_truth,
      })
      return response.data
    })
  },

  /**
   * List all datasets
   */
  async listDatasets(
    status?: string,
    source?: string
  ): Promise<DatasetListResponse> {
    return retryWithBackoff(async () => {
      const params = new URLSearchParams()
      if (status) params.append('status', status)
      if (source) params.append('source', source)

      const queryString = params.toString()
      const url = `/api/v1/datasets${queryString ? `?${queryString}` : ''}`

      const response = await apiClient.get<DatasetListResponse>(url)
      return response.data
    })
  },

  /**
   * Get dataset details by ID
   */
  async getDataset(datasetId: string, includeRecords: boolean = true): Promise<Dataset> {
    return retryWithBackoff(async () => {
      const url = `/api/v1/datasets/${datasetId}?include_records=${includeRecords}`
      const response = await apiClient.get<Dataset>(url)
      return response.data
    })
  },

  /**
   * Update dataset metadata
   */
  async updateDataset(
    datasetId: string,
    updates: Partial<Dataset>
  ): Promise<Dataset> {
    return retryWithBackoff(async () => {
      const response = await apiClient.put<Dataset>(
        `/api/v1/datasets/${datasetId}`,
        updates
      )
      return response.data
    })
  },

  /**
   * Delete dataset
   */
  async deleteDataset(datasetId: string): Promise<{ message: string; success: boolean }> {
    return retryWithBackoff(async (): Promise<{ message: string; success: boolean }> => {
      const response = await apiClient.delete<{ message: string; success: boolean }>(
        `/api/v1/datasets/${datasetId}`
      )
      return response.data as { message: string; success: boolean }
    })
  },

  /**
   * Import dataset from CSV file
   */
  async importCSV(
    file: File,
    name: string,
    description?: string
  ): Promise<any> {
    return retryWithBackoff(async () => {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('name', name)
      if (description) {
        formData.append('description', description)
      }

      const response = await apiClient.post(
        '/api/v1/datasets/import/csv',
        formData,
      )
      return response.data
    })
  },

  /**
   * Generate synthetic dataset examples
   */
  async generateSynthetic(
    datasetId: string,
    exampleCount: number,
    categories?: string[],
    description?: string
  ): Promise<SyntheticDatasetResponse> {
    return retryWithBackoff(async () => {
      const response = await apiClient.post<SyntheticDatasetResponse>(
        `/api/v1/datasets/${datasetId}/generate-synthetic`,
        {
          example_count: exampleCount,
          categories,
          description,
        }
      )
      return response.data
    })
  },

  /**
   * Evaluate dataset and calculate metrics
   */
  async evaluateDataset(
    datasetId: string,
    reEvaluate: boolean = false
  ): Promise<EvaluationMetrics> {
    return retryWithBackoff(async () => {
      const url = `/api/v1/datasets/${datasetId}/evaluate?re_evaluate=${reEvaluate}`
      const response = await apiClient.post<EvaluationMetrics>(url, {})
      return response.data
    })
  },

  /**
   * Get cached metrics for dataset
   */
  async getMetrics(datasetId: string): Promise<EvaluationMetrics> {
    return retryWithBackoff(async () => {
      const response = await apiClient.get<EvaluationMetrics>(
        `/api/v1/datasets/${datasetId}/metrics`
      )
      return response.data
    })
  },

  /**
   * Clear cached metrics for dataset
   */
  async clearMetricsCache(datasetId: string): Promise<{ message: string; success: boolean }> {
    return retryWithBackoff(async (): Promise<{ message: string; success: boolean }> => {
      const response = await apiClient.delete<{ message: string; success: boolean }>(
        `/api/v1/datasets/${datasetId}/metrics`
      )
      return response.data as { message: string; success: boolean }
    })
  },

  /**
   * Add records to existing dataset
   */
  async addRecords(datasetId: string, records: DatasetRecord[]): Promise<Dataset> {
    return retryWithBackoff(async () => {
      // First get the dataset, update it, then PUT
      const dataset = await this.getDataset(datasetId, true)
      const updatedRecords = [...(dataset.records || []), ...records]
      
      return this.createDataset(
        dataset.name,
        updatedRecords,
        dataset.source as 'manual' | 'synthetic',
        dataset.description,
        dataset.has_ground_truth
      )
    })
  },

  /**
   * Get available categories for synthetic data generation
   */
  async getAvailableCategories(): Promise<CriteriaClassOption[]> {
    return retryWithBackoff(async () => {
      const response = await apiClient.get<{ categories: CriteriaClassOption[]; count: number }>(
        '/api/v1/datasets/categories/available'
      )
      return response.data.categories
    })
  },

  /**
   * Download CSV template for dataset import
   */
  async downloadCsvTemplate(): Promise<void> {
    return retryWithBackoff(async () => {
      const response = await apiClient.get(
        '/api/v1/datasets/templates/csv',
        { responseType: 'blob' }
      )
      
      // Create blob and trigger download
      const url = window.URL.createObjectURL(response.data as Blob)
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', 'dataset_template.csv')
      document.body.appendChild(link)
      link.click()
      link.parentNode?.removeChild(link)
    })
  },

  /**
   * Download a dataset's records as CSV
   */
  async downloadDatasetAsCsv(datasetId: string, datasetName: string): Promise<void> {
    const ds = await this.getDataset(datasetId, true)
    const records = ds.records || []
    if (records.length === 0) {
      throw new Error('Dataset has no records to download')
    }

    const header = 'id,text,category'
    const rows = records.map(r => {
      const escapedText = `"${(r.text || '').replace(/"/g, '""')}"`
      const escapedCat = `"${(r.category || '').replace(/"/g, '""')}"`
      return `${r.id},${escapedText},${escapedCat}`
    })
    const csv = [header, ...rows].join('\n')

    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${datasetName || datasetId}.csv`)
    document.body.appendChild(link)
    link.click()
    link.parentNode?.removeChild(link)
    window.URL.revokeObjectURL(url)
  },
}

export default datasetService
