/**
 * useBatchEvaluation Hook
 * Custom hook for managing batch evaluation state and polling
 */

import { useState, useCallback } from 'react'
import type { TaskStatus, BatchEvaluationResult } from '../services/batchEvaluationService'
import { batchEvaluationService } from '../services/batchEvaluationService'

export interface UseBatchEvaluationState {
  taskId: string | null
  status: TaskStatus | null
  result: BatchEvaluationResult | null
  error: string | null
  isLoading: boolean
  isComplete: boolean
  isFailed: boolean
}

export interface UseBatchEvaluationActions {
  submitEvaluation: (text: string, criteria_id?: string) => Promise<void>
  cancelEvaluation: () => Promise<void>
  reset: () => void
}

/**
 * Hook for managing batch evaluation lifecycle
 * Handles submission, polling, and result retrieval
 */
export function useBatchEvaluation(): UseBatchEvaluationState & UseBatchEvaluationActions {
  const [taskId, setTaskId] = useState<string | null>(null)
  const [status, setStatus] = useState<TaskStatus | null>(null)
  const [result, setResult] = useState<BatchEvaluationResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [isComplete, setIsComplete] = useState(false)
  const [isFailed, setIsFailed] = useState(false)

  // Submit evaluation
  const submitEvaluation = useCallback(async (text: string, criteria_id?: string) => {
    try {
      setIsLoading(true)
      setError(null)
      setIsComplete(false)
      setIsFailed(false)
      setResult(null)

      const response = await batchEvaluationService.submitBatchEvaluation(text, criteria_id)
      setTaskId(response.task_id)

      // Start polling
      const finalStatus = await batchEvaluationService.pollTaskStatus(response.task_id, {
        initialDelay: 500,
        maxDelay: 5000,
        maxAttempts: 60,
        onUpdate: (status) => {
          setStatus(status)
        },
      })

      setStatus(finalStatus)

      if (finalStatus.state === 'SUCCESS') {
        // Fetch full result
        const evaluationResult = await batchEvaluationService.getTaskResult(response.task_id)
        setResult(evaluationResult)
        setIsComplete(true)
      } else if (finalStatus.state === 'FAILURE') {
        setError(finalStatus.error || 'Batch evaluation failed')
        setIsFailed(true)
      }
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : String(err)
      setError(errorMessage)
      setIsFailed(true)
    } finally {
      setIsLoading(false)
    }
  }, [])

  // Cancel evaluation
  const cancelEvaluation = useCallback(async () => {
    if (!taskId) return

    try {
      await batchEvaluationService.cancelTask(taskId)
      setTaskId(null)
      setStatus(null)
      setIsComplete(false)
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : String(err)
      setError(errorMessage)
    }
  }, [taskId])

  // Reset state
  const reset = useCallback(() => {
    setTaskId(null)
    setStatus(null)
    setResult(null)
    setError(null)
    setIsLoading(false)
    setIsComplete(false)
    setIsFailed(false)
  }, [])

  return {
    taskId,
    status,
    result,
    error,
    isLoading,
    isComplete,
    isFailed,
    submitEvaluation,
    cancelEvaluation,
    reset,
  }
}
