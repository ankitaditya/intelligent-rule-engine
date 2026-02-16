/**
 * Batch Evaluation Service
 * Handles async batch evaluation with polling for task status and results
 */

import { apiClient } from './apiClient'

export interface BatchSubmitRequest {
  texts: string[]
  criteria_id?: string
}

export interface TaskStatus {
  task_id: string
  state: 'PENDING' | 'STARTED' | 'SUCCESS' | 'FAILURE' | 'RETRY' | 'REVOKED'
  progress: number
  result?: any
  error?: string
}

export interface EvaluationResult {
  input_text: string
  matched_category: string | null
  rule_results: Record<string, any>
  final_decision: 'match' | 'no_match'
}

export interface BatchEvaluationResult {
  results: EvaluationResult[]
  all_classes_evaluated: Record<string, 'matched' | 'not_matched'>
}

interface ApiResponse<T = any> {
  data: T
  status: number
  statusText: string
}

class BatchEvaluationService {
  /**
   * Submit a batch evaluation task asynchronously
   */
  async submitBatchEvaluation(
    text: string,
    criteria_id?: string
  ): Promise<{ task_id: string; status_url: string; result_url: string }> {
    try {
      const response = (await apiClient.post('/evaluate/async', {
        text,
        criteria_id: criteria_id || 'fctg-5-issue-type-version1',
      })) as ApiResponse

      const data = response.data as any
      return {
        task_id: data.task_id,
        status_url: data.status_url,
        result_url: data.result_url,
      }
    } catch (error) {
      throw new Error(`Failed to submit batch evaluation: ${error}`)
    }
  }

  /**
   * Check the status of a submitted batch evaluation task
   */
  async getTaskStatus(taskId: string): Promise<TaskStatus> {
    try {
      const response = (await apiClient.get(`/tasks/${taskId}`)) as ApiResponse

      const data = response.data as any
      return {
        task_id: data.task_id,
        state: data.state,
        progress: data.progress || 0,
        result: data.result,
        error: data.error,
      }
    } catch (error) {
      throw new Error(`Failed to get task status: ${error}`)
    }
  }

  /**
   * Get the result of a completed batch evaluation task
   */
  async getTaskResult(taskId: string): Promise<BatchEvaluationResult> {
    try {
      const response = (await apiClient.get(`/tasks/${taskId}/result`)) as ApiResponse

      return response.data as BatchEvaluationResult
    } catch (error) {
      throw new Error(`Failed to get task result: ${error}`)
    }
  }

  /**
   * Cancel a submitted batch evaluation task
   */
  async cancelTask(taskId: string): Promise<{ cancelled: boolean; message: string }> {
    try {
      const response = (await apiClient.delete(`/tasks/${taskId}`)) as ApiResponse

      const data = response.data as any
      return {
        cancelled: data.cancelled,
        message: data.message,
      }
    } catch (error) {
      throw new Error(`Failed to cancel task: ${error}`)
    }
  }

  /**
   * Poll for task status with exponential backoff
   * Returns when task is complete (SUCCESS/FAILURE) or timeout reached
   */
  async pollTaskStatus(
    taskId: string,
    options?: {
      initialDelay?: number // ms, default 500
      maxDelay?: number // ms, default 5000
      maxAttempts?: number // default 60 (5 minutes with backoff)
      onUpdate?: (status: TaskStatus) => void
    }
  ): Promise<TaskStatus> {
    const {
      initialDelay = 500,
      maxDelay = 5000,
      maxAttempts = 60,
      onUpdate = () => {},
    } = options || {}

    let delay = initialDelay
    let attempts = 0

    while (attempts < maxAttempts) {
      try {
        const status = await this.getTaskStatus(taskId)
        onUpdate(status)

        // If task is complete, return
        if (status.state === 'SUCCESS' || status.state === 'FAILURE') {
          return status
        }

        // Exponential backoff
        await new Promise((resolve) => setTimeout(resolve, delay))
        delay = Math.min(delay * 1.5, maxDelay)
        attempts++
      } catch (error) {
        console.error('Error polling task status:', error)
        throw error
      }
    }

    throw new Error(`Task polling timeout after ${maxAttempts} attempts`)
  }
}

export const batchEvaluationService = new BatchEvaluationService()

