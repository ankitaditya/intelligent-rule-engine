import apiClient from './apiClient'

// Retry configuration
const RETRY_CONFIG = {
  maxRetries: 3,
  baseDelay: 1000, // 1 second
  maxDelay: 10000, // 10 seconds
}

// Helper function for exponential backoff retry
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
      
      // Don't retry on client errors (4xx) except 429 (too many requests)
      if (error.response?.status && error.response.status < 500 && error.response.status !== 429) {
        throw error
      }
      
      // Calculate exponential backoff delay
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

export interface CriteriaClass {
  class_name: string
  versions: CriteriaVersion[]
}

export interface CriteriaVersion {
  version_id: string
  status: 'Active' | 'Inactive' | 'Draft'
  active: boolean
  created_at: string
  created_by: string
  description?: string
  rule?: RuleNode
  unsaved?: boolean
}

export interface CriteriaTree {
  classes: CriteriaClass[]
  total_classes: number
  timestamp: string
}

export interface RuleNode {
  [key: string]: any
}

export interface RuleData {
  class_name: string
  version_id: string
  rule: RuleNode
}

export interface RulePreviewRequest {
  rule: RuleNode
  text?: string
}

export interface RulePreviewResponse {
  class_name: string
  valid: boolean
  errors: string[]
  preview: any | null
}

export interface CreateCriteriaRequest {
  rule: RuleNode
  description?: string
  created_by?: string
  tags?: string[]
}

export interface CreateCriteriaResponse {
  class_name: string
  version_id: string
  created_at: string
  message: string
  active: boolean
}

class CriteriaService {
  /**
   * Fetch hierarchical tree of all criteria classes with versions
   */
  async fetchCriteriaTree(): Promise<CriteriaTree> {
    try {
      return await retryWithBackoff(():any =>
        apiClient.get('/api/v1/criteria/all/tree').then(r => r.data)
      )
    } catch (error) {
      console.error('Failed to fetch criteria tree:', error)
      throw error
    }
  }

  /**
   * Fetch rule JSON for a specific version
   */
  async fetchRuleForVersion(
    className: string,
    versionId: string
  ): Promise<RuleData> {
    try {
      return await retryWithBackoff(():any =>
        apiClient.get(
          `/api/v1/criteria/${className}/versions/${versionId}/rule`
        ).then(r => r.data)
      )
    } catch (error) {
      console.error(`Failed to fetch rule for ${className}/${versionId}:`, error)
      throw error
    }
  }

  /**
   * Validate rule structure and optionally run trial evaluation
   */
  async previewRule(
    className: string,
    request: RulePreviewRequest
  ): Promise<RulePreviewResponse> {
    try {
      return await retryWithBackoff(():any =>
        apiClient.post(
          `/api/v1/criteria/${className}/rule-preview`,
          request
        ).then(r => r.data)
      )
    } catch (error) {
      console.error(`Failed to preview rule for ${className}:`, error)
      throw error
    }
  }

  /**
   * Create or update criteria for a class
   */
  async createCriteria(
    className: string,
    request: CreateCriteriaRequest
  ): Promise<CreateCriteriaResponse> {
    try {
      return await retryWithBackoff(():any =>
        apiClient.post(
          `/api/v1/criteria/${className}`,
          request
        ).then(r => r.data)
      )
    } catch (error) {
      console.error(`Failed to create criteria for ${className}:`, error)
      throw error
    }
  }

  /**
   * Delete all versions of criteria for a class
   */
  async deleteCriteria(className: string): Promise<any> {
    try {
      return await retryWithBackoff(() =>
        apiClient.delete(`/api/v1/criteria/${className}`).then(r => r.data)
      )
    } catch (error) {
      console.error(`Failed to delete criteria for ${className}:`, error)
      throw error
    }
  }

  /**
   * Delete a specific version of criteria
   */
  async deleteVersion(className: string, versionId: string): Promise<any> {
    try {
      return await retryWithBackoff(() =>
        apiClient.delete(
          `/api/v1/criteria/${className}/versions/${versionId}`
        ).then(r => r.data)
      )
    } catch (error) {
      console.error(`Failed to delete version ${versionId} for ${className}:`, error)
      throw error
    }
  }

  /**
   * Activate a specific criteria version
   */
  async activateVersion(
    className: string,
    versionId: string
  ): Promise<any> {
    try {
      return await retryWithBackoff(() =>
        apiClient.post(
          `/api/v1/criteria/${className}/versions/${versionId}/activate`
        ).then(r => r.data)
      )
    } catch (error) {
      console.error(
        `Failed to activate version ${versionId} for ${className}:`,
        error
      )
      throw error
    }
  }

  /**
   * Get all active criteria
   */
  async fetchAllCriteria(): Promise<any> {
    try {
      return await retryWithBackoff(() =>
        apiClient.get('/api/v1/criteria').then(r => r.data)
      )
    } catch (error) {
      console.error('Failed to fetch all criteria:', error)
      throw error
    }
  }

  /**
   * Get criteria for specific class
   */
  async fetchCriteriaByClass(className: string): Promise<any> {
    try {
      return await retryWithBackoff(() =>
        apiClient.get(`/api/v1/criteria/${className}`).then(r => r.data)
      )
    } catch (error) {
      console.error(`Failed to fetch criteria for ${className}:`, error)
      throw error
    }
  }

  /**
   * List all versions of a criteria class
   */
  async fetchVersions(className: string): Promise<any> {
    try {
      return await retryWithBackoff(() =>
        apiClient.get(
          `/api/v1/criteria/${className}/versions`
        ).then(r => r.data)
      )
    } catch (error) {
      console.error(`Failed to fetch versions for ${className}:`, error)
      throw error
    }
  }

  /**
   * Rename a criteria class
   */
  async renameCriteria(
    oldClassName: string,
    newClassName: string
  ): Promise<any> {
    try {
      return await retryWithBackoff(() =>
        apiClient.post(
          `/api/v1/criteria/${oldClassName}/rename`,
          { new_class_name: newClassName }
        ).then(r => r.data)
      )
    } catch (error) {
      console.error(
        `Failed to rename criteria from ${oldClassName} to ${newClassName}:`,
        error
      )
      throw error
    }
  }
}

export default new CriteriaService()
