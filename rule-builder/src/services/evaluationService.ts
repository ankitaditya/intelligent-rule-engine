import apiClient from './apiClient'

// Retry configuration
const RETRY_CONFIG = {
  maxRetries: 3,
  baseDelay: 1000,
  maxDelay: 10000,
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

export interface EvaluateRequest {
  text: string
  class_name?: string
  version_id?: string
  evaluate_all?: boolean
}

export interface EvaluationResult {
  class_name?: string
  matched?: boolean
  confidence?: number
  rule_results: any
}

export interface EvaluateResponse {
  text_preview: string
  evaluate_all?: boolean
  class_name?: string
  version_id?: string
  matched?: boolean
  final_decision?: string
  rule_results: any
  results?: EvaluationResult[]
  timestamp: string
}

class EvaluationService {
  /**
   * Evaluate text against specific or all criteria
   */
  async evaluateWithCriteria(request: EvaluateRequest): Promise<EvaluateResponse> {
    try {
      return await retryWithBackoff(():any =>
        apiClient.post(
          '/api/v1/evaluate/with-criteria',
          request
        ).then(r => r.data)
      )
    } catch (error) {
      console.error('Failed to evaluate:', error)
      throw error
    }
  }

  /**
   * Handle file upload and return text content
   */
  async readFileAsText(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = (event) => {
        const text = event.target?.result
        if (typeof text === 'string') {
          resolve(text)
        } else {
          reject(new Error('Failed to read file'))
        }
      }
      reader.onerror = () => reject(new Error('File read error'))
      reader.readAsText(file)
    })
  }

  /**
   * Evaluate file content
   */
  async evaluateFile(
    file: File,
    className?: string,
    versionId?: string
  ): Promise<EvaluateResponse> {
    try {
      const text = await this.readFileAsText(file)
      return this.evaluateWithCriteria({
        text,
        class_name: className,
        version_id: versionId,
        evaluate_all: !className,
      })
    } catch (error) {
      console.error('Failed to evaluate file:', error)
      throw error
    }
  }
}

export default new EvaluationService()
