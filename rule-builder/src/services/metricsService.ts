/**
 * Metrics Service
 * 
 * Handles fetching, calculating, and transforming evaluation metrics
 * for display in Analytics page. Supports SSE streaming for live progress.
 */

import apiClient from './apiClient'
import { API_BASE_URL } from '../api/apiClient'

export interface CategoryBreakdown {
  category: string
  count: number
  percentage: number
  accuracy?: number
  precision?: number
  recall?: number
}

export interface RuleBreakdown {
  rule_name: string
  fire_count: number
  match_percentage: number
  true_positive?: number
  false_positive?: number
}

export interface RecordResult {
  index: number
  record_id: string
  text: string
  expected_category: string | null
  predicted_category: string | null
  matched: boolean
  rules_fired: string[]
}

export interface MetricsData {
  dataset_id: string
  dataset_name: string
  total_records: number
  matched_count: number
  no_match_count: number
  match_percentage: number
  accuracy?: number
  precision?: number
  recall?: number
  f1_score?: number
  false_positive_rate?: number
  false_negative_rate?: number
  category_breakdown: CategoryBreakdown[]
  rules_used: RuleBreakdown[]
  evaluation_timestamp: string
  evaluation_duration_seconds: number
  record_results?: RecordResult[]
}

export interface EvaluationStartResponse {
  status: 'started' | 'running' | 'cached'
  job_id?: string
  total_records?: number
  class_count?: number
  rule_set_name?: string
  progress_pct?: number
  evaluated?: number
  total?: number
  metrics?: MetricsData
}

export interface ProgressEvent {
  job_id: string
  index: number
  record_id: string
  matched: boolean
  matched_category: string | null
  duration_ms: number
  retries: number
  error: string | null
  evaluated: number
  total: number
  progress_pct: number
  matched_count: number
  elapsed_seconds: number
}

export interface EvaluationCallbacks {
  onProgress?: (event: ProgressEvent) => void
  onCompleted?: (metrics: MetricsData) => void
  onError?: (error: string) => void
  onSnapshot?: (data: { status: string; evaluated: number; total_records: number; progress_pct: number; matched_count?: number; elapsed_seconds?: number }) => void
}

/**
 * Metrics Service
 */
export const metricsService = {
  /**
   * Start dataset evaluation (returns immediately with job_id)
   */
  async startEvaluation(datasetId: string, reEvaluate: boolean = false): Promise<EvaluationStartResponse> {
    const response = await apiClient.post<EvaluationStartResponse>(
      `/api/v1/datasets/${datasetId}/evaluate?re_evaluate=${reEvaluate}`,
      {}
    )
    return response.data
  },

  /**
   * Connect to SSE stream for live evaluation progress
   */
  streamEvaluation(datasetId: string, callbacks: EvaluationCallbacks): () => void {
    const token = localStorage.getItem('auth_token')
    const url = `${API_BASE_URL}/api/v1/datasets/${datasetId}/evaluate/stream?token=${encodeURIComponent(token || '')}`
    let closed = false
    let eventSource: EventSource | null = null
    let pollTimer: ReturnType<typeof setInterval> | null = null

    const startPolling = () => {
      if (pollTimer || closed) return
      console.log('[SSE] Falling back to polling')
      pollTimer = setInterval(async () => {
        if (closed) { if (pollTimer) clearInterval(pollTimer); return }
        try {
          const status = await metricsService.getEvaluationStatus(datasetId) as any
          if (status.status === 'running' || status.status === 'pending') {
            callbacks.onSnapshot?.({
              status: status.status,
              evaluated: status.evaluated || 0,
              total_records: status.total_records || 0,
              progress_pct: status.progress_pct || 0,
              matched_count: status.matched_count || 0,
              elapsed_seconds: status.elapsed_seconds || 0,
            })
          } else if (status.status === 'completed' && status.metrics) {
            callbacks.onCompleted?.(status.metrics as MetricsData)
            if (pollTimer) clearInterval(pollTimer)
            closed = true
          } else if (status.status === 'failed') {
            callbacks.onError?.(status.error || 'Evaluation failed')
            if (pollTimer) clearInterval(pollTimer)
            closed = true
          }
        } catch { /* ignore poll errors */ }
      }, 2000)
    }

    try {
      eventSource = new EventSource(url)

      eventSource.addEventListener('snapshot', (e: MessageEvent) => {
        try {
          const data = JSON.parse(e.data)
          callbacks.onSnapshot?.(data)
        } catch { /* ignore */ }
      })

      eventSource.addEventListener('progress', (e: MessageEvent) => {
        try {
          const data = JSON.parse(e.data) as ProgressEvent
          callbacks.onProgress?.(data)
        } catch { /* ignore */ }
      })

      eventSource.addEventListener('completed', (e: MessageEvent) => {
        try {
          const data = JSON.parse(e.data)
          callbacks.onCompleted?.(data.metrics as MetricsData)
        } catch { /* ignore */ }
        closed = true
        eventSource?.close()
      })

      eventSource.addEventListener('error', (e: MessageEvent) => {
        if (e.data) {
          try {
            const data = JSON.parse(e.data)
            callbacks.onError?.(data.error || 'Evaluation failed')
          } catch {
            callbacks.onError?.('Evaluation failed')
          }
          closed = true
          eventSource?.close()
        }
      })

      eventSource.onerror = () => {
        console.warn('[SSE] Connection error, switching to polling')
        eventSource?.close()
        eventSource = null
        startPolling()
      }
    } catch {
      // EventSource constructor failed — use polling
      startPolling()
    }

    // Return cleanup function
    return () => {
      closed = true
      eventSource?.close()
      if (pollTimer) clearInterval(pollTimer)
    }
  },

  /**
   * Poll evaluation status (fallback for SSE)
   */
  async getEvaluationStatus(datasetId: string) {
    const response = await apiClient.get(`/api/v1/datasets/${datasetId}/evaluate/status`)
    return response.data
  },

  /**
   * Legacy: Synchronous evaluate (kept for backward compat)
   */
  async evaluateDataset(datasetId: string, reEvaluate: boolean = false): Promise<MetricsData> {
    const response = await apiClient.post<MetricsData>(
      `/api/v1/datasets/${datasetId}/evaluate?re_evaluate=${reEvaluate}`,
      {}
    )
    return response.data
  },

  /**
   * Get cached metrics for dataset
   */
  async getMetrics(datasetId: string): Promise<MetricsData> {
    const response = await apiClient.get<MetricsData>(
      `/api/v1/datasets/${datasetId}/metrics`
    )
    return response.data
  },

  /**
   * Calculate F1 score from precision and recall
   */
  calculateF1Score(precision?: number, recall?: number): number | undefined {
    if (!precision || !recall || precision === 0 || recall === 0) {
      return undefined
    }
    return 2 * (precision * recall) / (precision + recall)
  },

  /**
   * Prepare chart data for rule distribution
   */
  prepareRuleDistributionChart(rules: RuleBreakdown[]) {
    return {
      labels: rules.map((r) => r.rule_name).slice(0, 10),
      datasets: [
        {
          label: 'Rule Matches',
          data: rules.map((r) => r.fire_count).slice(0, 10),
          backgroundColor: [
            '#ef4444', '#f97316', '#eab308', '#22c55e', '#06b6d4',
            '#3b82f6', '#8b5cf6', '#ec4899', '#f43f5e', '#6366f1',
          ],
        },
      ],
    }
  },

  /**
   * Prepare chart data for category breakdown
   */
  prepareCategoryChart(categories: CategoryBreakdown[]) {
    return {
      labels: categories.map((c) => c.category),
      datasets: [
        {
          label: 'Record Count',
          data: categories.map((c) => c.count),
          backgroundColor: '#ef4444',
        },
        {
          label: 'Percentage',
          data: categories.map((c) => c.percentage),
          backgroundColor: '#3b82f6',
        },
      ],
    }
  },

  /**
   * Prepare chart data for accuracy comparison
   */
  prepareAccuracyChart(categories: CategoryBreakdown[]) {
    const categoryAccuracy = categories.filter((c) => c.accuracy !== undefined)
    
    return {
      labels: categoryAccuracy.map((c) => c.category),
      datasets: [
        {
          label: 'Accuracy',
          data: categoryAccuracy.map((c) => ((c.accuracy || 0) * 100).toFixed(2)),
          backgroundColor: '#22c55e',
          borderColor: '#16a34a',
          borderWidth: 1,
        },
      ],
    }
  },

  /**
   * Format metric value for display
   */
  formatMetric(value: number | undefined, decimals: number = 2): string {
    if (value === undefined || value === null) {
      return 'N/A'
    }
    return (value * 100).toFixed(decimals) + '%'
  },

  /**
   * Get metric severity based on value
   */
  getMetricSeverity(
    value: number | undefined,
    thresholds: { high: number; medium: number }
  ): 'high' | 'medium' | 'low' {
    if (value === undefined || value === null) return 'low'
    if (value >= thresholds.high) return 'high'
    if (value >= thresholds.medium) return 'medium'
    return 'low'
  },
}

export default metricsService
