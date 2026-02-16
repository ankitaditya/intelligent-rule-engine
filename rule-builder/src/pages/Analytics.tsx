import { useState, useEffect, useRef, useCallback, useMemo } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { ArrowLeft, RefreshCw, Loader, BarChart3, PieChart, AlertCircle, CheckCircle, XCircle, Search } from 'lucide-react'
import { GrAnalytics } from "react-icons/gr"
import { useTheme } from '../hooks/useTheme'
import metricsService, { type MetricsData, type ProgressEvent } from '../services/metricsService'
import datasetService, { type Dataset } from '../services/datasetService'
import { InvestigationAssistantModal } from '../components/assistant-ui/investigation-assistant-modal'

interface RowResultDisplay {
  index: number
  record_id: string
  matched: boolean
  matched_category: string | null
  duration_ms: number
  error: string | null
  retries: number
}

export function Analytics() {
  const navigate = useNavigate()
  const { colors } = useTheme()
  const [searchParams] = useSearchParams()
  
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [selectedDatasetId, setSelectedDatasetId] = useState<string | null>(
    searchParams.get('dataset') || null
  )
  const [metrics, setMetrics] = useState<MetricsData | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [hoveredMetricIndex, setHoveredMetricIndex] = useState<number | null>(null)
  const [activeTab, setActiveTab] = useState<'overview' | 'investigation'>('overview')

  // Streaming state
  const [evaluating, setEvaluating] = useState(false)
  const [progress, setProgress] = useState({ evaluated: 0, total: 0, pct: 0, matchedCount: 0, elapsed: 0 })
  const [rowResults, setRowResults] = useState<RowResultDisplay[]>([])
  const cleanupRef = useRef<(() => void) | null>(null)
  const [investigationFilter, setInvestigationFilter] = useState<'all' | 'mismatched' | 'matched'>('mismatched')

  // Computed: mismatched records for investigation
  const mismatchedRecords = useMemo(() => {
    if (!metrics?.record_results) return []
    return metrics.record_results.filter(r => {
      if (!r.expected_category) return false
      if (!r.predicted_category) return r.expected_category !== null
      // Root-level matching
      const expected = r.expected_category.split('.')[0]
      const predicted = r.predicted_category.split('.')[0]
      return expected !== predicted
    })
  }, [metrics])

  const filteredRecordResults = useMemo(() => {
    if (!metrics?.record_results) return []
    if (investigationFilter === 'all') return metrics.record_results
    if (investigationFilter === 'matched') {
      return metrics.record_results.filter(r => {
        if (!r.expected_category) return r.matched
        const expected = r.expected_category.split('.')[0]
        const predicted = (r.predicted_category || '').split('.')[0]
        return expected === predicted
      })
    }
    return mismatchedRecords
  }, [metrics, investigationFilter, mismatchedRecords])

  // Load datasets
  useEffect(() => {
    loadDatasets()
    return () => { cleanupRef.current?.() }
  }, [])

  // Load metrics when dataset changes
  useEffect(() => {
    if (selectedDatasetId) {
      loadMetrics(selectedDatasetId)
    }
  }, [selectedDatasetId])

  const loadDatasets = async () => {
    try {
      const response = await datasetService.listDatasets('active')
      setDatasets(response.datasets)
      if (!selectedDatasetId && response.datasets.length > 0) {
        setSelectedDatasetId(response.datasets[0].id)
      }
    } catch (err) {
      console.error('Failed to load datasets:', err)
    }
  }

  const loadMetrics = async (datasetId: string) => {
    try {
      setLoading(true)
      setError(null)
      // Try cached metrics first
      const data = await metricsService.startEvaluation(datasetId, false)
      if (data.status === 'cached' && data.metrics) {
        setMetrics(data.metrics as MetricsData)
        setLoading(false)
      } else if (data.status === 'started' || data.status === 'running') {
        // Evaluation running — connect SSE
        startStreaming(datasetId)
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load metrics'
      setError(message)
      setLoading(false)
      console.error('Error loading metrics:', err)
    }
  }

  const startStreaming = useCallback((datasetId: string) => {
    cleanupRef.current?.()
    setEvaluating(true)
    setLoading(false)
    setRowResults([])
    setProgress({ evaluated: 0, total: 0, pct: 0, matchedCount: 0, elapsed: 0 })
    setMetrics(null)

    const cleanup = metricsService.streamEvaluation(datasetId, {
      onSnapshot: (data) => {
        setProgress(prev => ({
          ...prev,
          total: data.total_records,
          evaluated: data.evaluated,
          pct: data.progress_pct,
          matchedCount: data.matched_count ?? prev.matchedCount,
          elapsed: data.elapsed_seconds ?? prev.elapsed,
        }))
      },
      onProgress: (event: ProgressEvent) => {
        setProgress({
          evaluated: event.evaluated,
          total: event.total,
          pct: event.progress_pct,
          matchedCount: event.matched_count,
          elapsed: event.elapsed_seconds,
        })
        setRowResults(prev => {
          const next = [...prev, {
            index: event.index,
            record_id: event.record_id,
            matched: event.matched,
            matched_category: event.matched_category,
            duration_ms: event.duration_ms,
            error: event.error,
            retries: event.retries,
          }]
          // Keep last 100 visible
          return next.length > 200 ? next.slice(-200) : next
        })
      },
      onCompleted: (data: MetricsData) => {
        setMetrics(data)
        setEvaluating(false)
      },
      onError: (err: string) => {
        setError(err)
        setEvaluating(false)
      },
    })
    cleanupRef.current = cleanup
  }, [])

  const handleEvaluate = () => {
    if (!selectedDatasetId) return
    setError(null)
    metricsService.startEvaluation(selectedDatasetId, true).then((data) => {
      if (data.status === 'cached' && data.metrics) {
        setMetrics(data.metrics as MetricsData)
      } else {
        startStreaming(selectedDatasetId!)
      }
    }).catch((err) => {
      setError(err instanceof Error ? err.message : 'Failed to start evaluation')
    })
  }

  if (!selectedDatasetId) {
    return (
      <div
        style={{ backgroundColor: colors.bgPrimary, color: colors.textPrimary }}
        className="h-full w-full flex flex-col items-center justify-center"
      >
        <AlertCircle size={48} style={{ color: colors.textSecondary }} className="mb-4" />
        <p className="text-lg mb-2">No dataset selected</p>
        <button
          onClick={() => navigate('/datasets')}
          className="px-4 py-2 rounded text-sm font-medium"
          style={{ backgroundColor: colors.brandRed, color: '#fff' }}
        >
          Go to Datasets
        </button>
      </div>
    )
  }

  const currentDataset = datasets.find((d) => d.id === selectedDatasetId)
  const f1Score =
    metrics && metrics.precision && metrics.recall
      ? metricsService.calculateF1Score(metrics.precision, metrics.recall)
      : undefined

  return (
    <div
      style={{
        backgroundColor: colors.bgPrimary,
        color: colors.textPrimary,
      }}
      className="h-full w-full flex flex-col"
    >
      {/* Tab Bar */}
      <div
        style={{
          borderBottomColor: colors.border,
          backgroundColor: colors.bgSecondary,
        }}
        className="h-10 border-b flex items-center px-4 text-xs"
      >
        <button
          onClick={() => setActiveTab('overview')}
          style={{
            backgroundColor: activeTab === 'overview' ? colors.bgPrimary : 'transparent',
            borderBottomColor: activeTab === 'overview' ? '#4fc3f7' : 'transparent',
            color: activeTab === 'overview' ? colors.textPrimary : colors.textSecondary,
          }}
          className="flex items-center gap-2 px-3 py-2 border-b-2 transition-colors"
        >
          <GrAnalytics /> Overview
        </button>
        <button
          onClick={() => setActiveTab('investigation')}
          style={{
            backgroundColor: activeTab === 'investigation' ? colors.bgPrimary : 'transparent',
            borderBottomColor: activeTab === 'investigation' ? '#4fc3f7' : 'transparent',
            color: activeTab === 'investigation' ? colors.textPrimary : colors.textSecondary,
          }}
          className="flex items-center gap-2 px-3 py-2 border-b-2 transition-colors"
        >
          <Search size={12} /> Investigation
          {mismatchedRecords.length > 0 && (
            <span className="ml-1 px-1.5 py-0.5 rounded-full text-xs" style={{ backgroundColor: colors.errorRed, color: '#fff' }}>
              {mismatchedRecords.length}
            </span>
          )}
        </button>
        <div className="flex-1" />
        <button
          onClick={() => navigate('/datasets')}
          className="p-1 rounded"
          style={{ backgroundColor: 'transparent', transition: 'background-color 0.2s' }}
          onMouseOver={(e) => (e.currentTarget.style.backgroundColor = colors.bgTertiary)}
          onMouseOut={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
        >
          ✕
        </button>
      </div>

      {/* Header */}
      <div
        style={{
          borderBottomColor: colors.border,
          backgroundColor: colors.bgSecondary,
        }}
        className="px-6 py-4 border-b flex items-center justify-between"
      >
        <div>
          <h2 style={{ color: colors.textPrimary }} className="text-xl font-semibold">
            Dataset Analytics
          </h2>
          <p style={{ color: colors.textSecondary }} className="text-xs mt-1">
            {currentDataset?.name} - {currentDataset?.record_count} records
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleEvaluate}
            disabled={loading || evaluating}
            className="px-3 py-2 rounded text-xs transition-colors disabled:opacity-50 flex items-center gap-1"
            style={{
              backgroundColor: evaluating ? colors.bgTertiary : colors.brandRed,
              color: evaluating ? colors.textSecondary : '#fff',
            }}
          >
            {evaluating ? <Loader size={14} className="animate-spin" /> : <RefreshCw size={14} />}
            {evaluating ? 'Evaluating...' : 'Re-evaluate'}
          </button>
          <button
            onClick={() => navigate('/datasets')}
            style={{
              backgroundColor: colors.bgTertiary,
              color: colors.textSecondary,
              transition: 'all 0.2s',
            }}
            onMouseOver={(e) => {
              const btn = e.currentTarget as HTMLButtonElement
              btn.style.backgroundColor = colors.border || colors.bgTertiary
              btn.style.color = colors.textPrimary
            }}
            onMouseOut={(e) => {
              const btn = e.currentTarget as HTMLButtonElement
              btn.style.backgroundColor = colors.bgTertiary
              btn.style.color = colors.textSecondary
            }}
            className="px-4 py-2 rounded text-xs flex items-center gap-2"
          >
            <ArrowLeft size={16} /> Back to Datasets
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto p-6">
        {/* Evaluation Progress Bar */}
        {evaluating && (
          <div className="mb-6 p-4 rounded-lg border" style={{ backgroundColor: colors.bgSecondary, borderColor: colors.border }}>
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium flex items-center gap-2" style={{ color: colors.textPrimary }}>
                <Loader size={14} className="animate-spin" /> Evaluating...
              </span>
              <span className="text-xs" style={{ color: colors.textSecondary }}>
                {progress.evaluated} / {progress.total} records • {progress.pct.toFixed(1)}% • {progress.elapsed.toFixed(1)}s elapsed
              </span>
            </div>
            <div className="w-full h-2 rounded-full overflow-hidden" style={{ backgroundColor: colors.bgTertiary }}>
              <div
                className="h-full rounded-full transition-all duration-300"
                style={{ width: `${Math.min(progress.pct, 100)}%`, backgroundColor: colors.brandRed }}
              />
            </div>
            <div className="flex justify-between mt-2 text-xs" style={{ color: colors.textSecondary }}>
              <span>{progress.matchedCount} matched</span>
              <span>{progress.evaluated - progress.matchedCount} no match</span>
            </div>

            {/* Live row results table */}
            {rowResults.length > 0 && (
              <div className="mt-4 max-h-48 overflow-auto rounded" style={{ border: `1px solid ${colors.border}` }}>
                <table className="w-full text-xs">
                  <thead>
                    <tr style={{ backgroundColor: colors.bgTertiary, color: colors.textSecondary }}>
                      <th className="px-2 py-1 text-left">#</th>
                      <th className="px-2 py-1 text-left">Status</th>
                      <th className="px-2 py-1 text-left">Category</th>
                      <th className="px-2 py-1 text-right">Time</th>
                      <th className="px-2 py-1 text-right">Retries</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rowResults.slice(-20).map((row) => (
                      <tr key={row.index} style={{ borderTop: `1px solid ${colors.border}` }}>
                        <td className="px-2 py-1" style={{ color: colors.textSecondary }}>{row.index + 1}</td>
                        <td className="px-2 py-1">
                          {row.error ? (
                            <span className="flex items-center gap-1" style={{ color: colors.errorRed }}><XCircle size={12} /> Error</span>
                          ) : row.matched ? (
                            <span className="flex items-center gap-1" style={{ color: colors.successGreen }}><CheckCircle size={12} /> Match</span>
                          ) : (
                            <span className="flex items-center gap-1" style={{ color: colors.textSecondary }}><XCircle size={12} /> No match</span>
                          )}
                        </td>
                        <td className="px-2 py-1" style={{ color: colors.textPrimary }}>{row.matched_category || '—'}</td>
                        <td className="px-2 py-1 text-right" style={{ color: colors.textSecondary }}>{row.duration_ms.toFixed(0)}ms</td>
                        <td className="px-2 py-1 text-right" style={{ color: row.retries > 0 ? colors.brandRed : colors.textSecondary }}>{row.retries}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center h-full" style={{ color: colors.textSecondary }}>
            <Loader size={24} className="animate-spin mr-2" /> Loading metrics...
          </div>
        ) : error ? (
          <div
            className="p-6 rounded-lg border"
            style={{
              backgroundColor: colors.bgSecondary,
              borderColor: colors.errorRed,
            }}
          >
            <p style={{ color: colors.errorRed }}>Error: {error}</p>
            <button
              onClick={handleEvaluate}
              className="mt-4 px-4 py-2 rounded text-sm"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.textSecondary,
              }}
            >
              Retry
            </button>
          </div>
        ) : metrics ? (
          <>
          {activeTab === 'overview' && (
          <div className="space-y-6 max-w-6xl">
            {/* Dataset Selector */}
            <div>
              <label className="block text-xs font-medium mb-2" style={{ color: colors.textPrimary }}>
                Select Dataset
              </label>
              <select
                value={selectedDatasetId || ''}
                onChange={(e) => setSelectedDatasetId(e.target.value)}
                className="px-3 py-2 rounded text-sm"
                style={{
                  backgroundColor: colors.bgSecondary,
                  borderColor: colors.border,
                  color: colors.textPrimary,
                  border: `1px solid ${colors.border}`,
                }}
              >
                {datasets.map((ds) => (
                  <option key={ds.id} value={ds.id}>
                    {ds.name} ({ds.record_count} records)
                  </option>
                ))}
              </select>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-5 gap-4">
              {[
                {
                  label: 'Total Records',
                  value: metrics.total_records,
                  icon: '📋',
                  color: colors.brandRed,
                },
                {
                  label: 'Matched',
                  value: `${metrics.matched_count} (${metrics.match_percentage.toFixed(1)}%)`,
                  icon: '✓',
                  color: colors.successGreen,
                },
                {
                  label: 'No Match',
                  value: `${metrics.no_match_count} (${(100 - metrics.match_percentage).toFixed(1)}%)`,
                  icon: '✗',
                  color: colors.errorRed,
                },
                {
                  label: 'Accuracy',
                  value: metrics.accuracy !== undefined ? `${(metrics.accuracy * 100).toFixed(1)}%` : 'N/A',
                  icon: '📊',
                  color: metrics.accuracy ? (metrics.accuracy > 0.8 ? colors.successGreen : colors.brandRed) : colors.textSecondary,
                },
                {
                  label: 'Eval Time',
                  value: metrics.evaluation_duration_seconds ? `${metrics.evaluation_duration_seconds.toFixed(1)}s` : 'N/A',
                  icon: '⏱',
                  color: colors.textPrimary,
                },
              ].map((metric, i) => (
                <div
                  key={i}
                  style={{
                    backgroundColor: colors.bgSecondary,
                    borderColor: hoveredMetricIndex === i ? colors.brandRed : colors.border,
                    transition: 'border-color 0.2s',
                  }}
                  className="border rounded p-4"
                  onMouseOver={() => setHoveredMetricIndex(i)}
                  onMouseOut={() => setHoveredMetricIndex(null)}
                >
                  <div style={{ color: colors.textSecondary }} className="text-xs uppercase tracking-wider font-medium">
                    {metric.label}
                  </div>
                  <div className="text-3xl font-bold mt-2" style={{ color: metric.color }}>
                    {metric.value}
                  </div>
                </div>
              ))}
            </div>

            {/* Detailed Metrics Grid */}
            {(metrics.precision !== undefined || metrics.recall !== undefined) && (
              <div className="grid grid-cols-4 gap-4">
                {[
                  {
                    label: 'Precision',
                    value: metrics.precision !== undefined ? `${(metrics.precision * 100).toFixed(1)}%` : 'N/A',
                    description: 'True positives / All positives',
                  },
                  {
                    label: 'Recall',
                    value: metrics.recall !== undefined ? `${(metrics.recall * 100).toFixed(1)}%` : 'N/A',
                    description: 'True positives / All actual',
                  },
                  {
                    label: 'F1 Score',
                    value: f1Score !== undefined ? `${(f1Score * 100).toFixed(1)}%` : 'N/A',
                    description: 'Harmonic mean of precision & recall',
                  },
                  {
                    label: 'False Positive Rate',
                    value: metrics.false_positive_rate !== undefined ? `${(metrics.false_positive_rate * 100).toFixed(1)}%` : 'N/A',
                    description: 'False positives / All negatives',
                  },
                ].map((metric, i) => (
                  <div
                    key={i}
                    style={{
                      backgroundColor: colors.bgSecondary,
                      borderColor: colors.border,
                    }}
                    className="border rounded p-3"
                  >
                    <div style={{ color: colors.textSecondary }} className="text-xs font-medium mb-1">
                      {metric.label}
                    </div>
                    <div className="text-2xl font-bold" style={{ color: colors.textPrimary }}>
                      {metric.value}
                    </div>
                    <div style={{ color: colors.textSecondary }} className="text-xs mt-2">
                      {metric.description}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Charts */}
            <div className="grid grid-cols-2 gap-4">
              {/* Bar Chart: Samples per Category */}
              <div
                style={{ backgroundColor: colors.bgSecondary, borderColor: colors.border }}
                className="border rounded p-4"
              >
                <h3 className="text-sm font-semibold mb-3 flex items-center gap-2" style={{ color: colors.textPrimary }}>
                  <BarChart3 size={16} /> Samples per Category
                </h3>
                {metrics.category_breakdown.length > 0 ? (
                  <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                    {metrics.category_breakdown
                      .sort((a, b) => b.count - a.count)
                      .map((cat, i) => {
                        const maxCount = Math.max(...metrics.category_breakdown.map(c => c.count))
                        const pct = maxCount > 0 ? (cat.count / maxCount) * 100 : 0
                        return (
                          <div key={i}>
                            <div className="flex justify-between text-xs mb-0.5">
                              <span style={{ color: colors.textPrimary }} className="truncate mr-2" title={cat.category}>
                                {cat.category}
                              </span>
                              <span style={{ color: colors.textSecondary }} className="shrink-0">{cat.count}</span>
                            </div>
                            <div className="w-full h-3 rounded-sm overflow-hidden" style={{ backgroundColor: colors.bgTertiary }}>
                              <div
                                className="h-full rounded-sm transition-all duration-500"
                                style={{
                                  width: `${pct}%`,
                                  backgroundColor: [
                                    '#ef4444', '#f97316', '#eab308', '#22c55e', '#06b6d4',
                                    '#3b82f6', '#8b5cf6', '#ec4899', '#14b8a6', '#6366f1',
                                  ][i % 10],
                                }}
                              />
                            </div>
                          </div>
                        )
                      })}
                  </div>
                ) : (
                  <div className="h-48 flex items-center justify-center text-xs" style={{ color: colors.textSecondary }}>
                    No category data
                  </div>
                )}
              </div>

              {/* Donut-style chart: Match vs No Match + Accuracy per Category */}
              <div
                style={{ backgroundColor: colors.bgSecondary, borderColor: colors.border }}
                className="border rounded p-4"
              >
                <h3 className="text-sm font-semibold mb-3 flex items-center gap-2" style={{ color: colors.textPrimary }}>
                  <PieChart size={16} /> Match Distribution & Accuracy
                </h3>
                <div className="flex gap-4 h-56">
                  {/* Donut */}
                  <div className="flex flex-col items-center justify-center w-1/3">
                    <div className="relative" style={{ width: 100, height: 100 }}>
                      <svg viewBox="0 0 36 36" className="w-full h-full" style={{ transform: 'rotate(-90deg)' }}>
                        <circle cx="18" cy="18" r="14" fill="none" stroke={colors.bgTertiary} strokeWidth="4" />
                        <circle
                          cx="18" cy="18" r="14" fill="none"
                          stroke="#22c55e"
                          strokeWidth="4"
                          strokeDasharray={`${(metrics.match_percentage / 100) * 87.96} 87.96`}
                          strokeLinecap="round"
                        />
                      </svg>
                      <div className="absolute inset-0 flex items-center justify-center">
                        <span className="text-sm font-bold" style={{ color: colors.textPrimary }}>
                          {metrics.match_percentage.toFixed(0)}%
                        </span>
                      </div>
                    </div>
                    <div className="mt-2 text-xs space-y-1">
                      <div className="flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full inline-block" style={{ backgroundColor: '#22c55e' }} />
                        <span style={{ color: colors.textSecondary }}>Match ({metrics.matched_count})</span>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full inline-block" style={{ backgroundColor: colors.bgTertiary }} />
                        <span style={{ color: colors.textSecondary }}>No match ({metrics.no_match_count})</span>
                      </div>
                    </div>
                  </div>

                  {/* Accuracy bars per category */}
                  <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
                    <div className="text-xs font-medium mb-1" style={{ color: colors.textSecondary }}>Accuracy by Category</div>
                    {metrics.category_breakdown
                      .filter(c => c.accuracy !== undefined)
                      .sort((a, b) => (b.accuracy || 0) - (a.accuracy || 0))
                      .map((cat, i) => {
                        const acc = (cat.accuracy || 0) * 100
                        const barColor = acc >= 80 ? '#22c55e' : acc >= 50 ? '#eab308' : '#ef4444'
                        return (
                          <div key={i}>
                            <div className="flex justify-between text-xs mb-0.5">
                              <span style={{ color: colors.textPrimary }} className="truncate mr-2" title={cat.category}>
                                {cat.category}
                              </span>
                              <span style={{ color: colors.textSecondary }} className="shrink-0">{acc.toFixed(0)}%</span>
                            </div>
                            <div className="w-full h-2 rounded-sm overflow-hidden" style={{ backgroundColor: colors.bgTertiary }}>
                              <div
                                className="h-full rounded-sm transition-all duration-500"
                                style={{ width: `${acc}%`, backgroundColor: barColor }}
                              />
                            </div>
                          </div>
                        )
                      })}
                    {metrics.category_breakdown.filter(c => c.accuracy !== undefined).length === 0 && (
                      <div className="text-xs pt-4 text-center" style={{ color: colors.textSecondary }}>
                        No accuracy data — ensure dataset has labeled categories
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Category Breakdown Table */}
            {metrics.category_breakdown.length > 0 && (
              <div
                style={{
                  backgroundColor: colors.bgSecondary,
                  borderColor: colors.border,
                }}
                className="border rounded"
              >
                <div
                  style={{
                    borderBottomColor: colors.border,
                  }}
                  className="px-6 py-4 border-b"
                >
                  <h3 style={{ color: colors.textPrimary }} className="font-semibold">
                    Category Breakdown
                  </h3>
                </div>

                <table className="w-full text-xs">
                  <thead>
                    <tr
                      style={{
                        borderBottomColor: colors.border,
                      }}
                      className="border-b"
                    >
                      <th
                        style={{
                          color: colors.textSecondary,
                        }}
                        className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                      >
                        Category
                      </th>
                      <th
                        style={{
                          color: colors.textSecondary,
                        }}
                        className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                      >
                        Count
                      </th>
                      <th
                        style={{
                          color: colors.textSecondary,
                        }}
                        className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                      >
                        Percentage
                      </th>
                      {metrics.category_breakdown.some((c) => c.accuracy !== undefined) && (
                        <th
                          style={{
                            color: colors.textSecondary,
                          }}
                          className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                        >
                          Accuracy
                        </th>
                      )}
                    </tr>
                  </thead>

                  <tbody>
                    {metrics.category_breakdown.map((row, i) => {
                      return (
                        <tr
                          key={i}
                          style={{
                            borderBottomColor: colors.border,
                            backgroundColor: 'transparent',
                            transition: 'background-color 0.2s',
                          }}
                          className="border-b"
                          onMouseOver={(e) => (e.currentTarget.style.backgroundColor = colors.bgTertiary)}
                          onMouseOut={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                        >
                          <td style={{ color: colors.textPrimary }} className="px-6 py-3">
                            {row.category}
                          </td>
                          <td style={{ color: colors.successGreen }} className="px-6 py-3">
                            {row.count}
                          </td>
                          <td style={{ color: colors.textSecondary }} className="px-6 py-3">
                            {row.percentage.toFixed(1)}%
                          </td>
                          {metrics.category_breakdown.some((c) => c.accuracy !== undefined) && (
                            <td style={{ color: colors.textSecondary }} className="px-6 py-3">
                              {row.accuracy !== undefined ? `${(row.accuracy * 100).toFixed(1)}%` : 'N/A'}
                            </td>
                          )}
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}

            {/* Rules Used Table */}
            {metrics.rules_used.length > 0 && (
              <div
                style={{
                  backgroundColor: colors.bgSecondary,
                  borderColor: colors.border,
                }}
                className="border rounded"
              >
                <div
                  style={{
                    borderBottomColor: colors.border,
                  }}
                  className="px-6 py-4 border-b"
                >
                  <h3 style={{ color: colors.textPrimary }} className="font-semibold">
                    Top Rules Used ({metrics.rules_used.length} total)
                  </h3>
                </div>

                <table className="w-full text-xs">
                  <thead>
                    <tr
                      style={{
                        borderBottomColor: colors.border,
                      }}
                      className="border-b"
                    >
                      <th
                        style={{
                          color: colors.textSecondary,
                        }}
                        className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                      >
                        Rule Name
                      </th>
                      <th
                        style={{
                          color: colors.textSecondary,
                        }}
                        className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                      >
                        Fire Count
                      </th>
                      <th
                        style={{
                          color: colors.textSecondary,
                        }}
                        className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                      >
                        Match %
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {metrics.rules_used.slice(0, 10).map((row, i) => (
                      <tr
                        key={i}
                        style={{
                          borderBottomColor: colors.border,
                          backgroundColor: 'transparent',
                          transition: 'background-color 0.2s',
                        }}
                        className="border-b"
                        onMouseOver={(e) => (e.currentTarget.style.backgroundColor = colors.bgTertiary)}
                        onMouseOut={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
                      >
                        <td style={{ color: colors.textPrimary }} className="px-6 py-3 font-medium">
                          {row.rule_name}
                        </td>
                        <td style={{ color: colors.successGreen }} className="px-6 py-3">
                          {row.fire_count}
                        </td>
                        <td style={{ color: colors.textSecondary }} className="px-6 py-3">
                          {row.match_percentage.toFixed(1)}%
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
          )}

          {/* Investigation Tab */}
          {activeTab === 'investigation' && (
          <div className="space-y-4 max-w-6xl">
            {/* Filter bar */}
            <div className="flex items-center gap-3">
              <span className="text-xs font-medium" style={{ color: colors.textSecondary }}>Show:</span>
              {(['mismatched', 'matched', 'all'] as const).map(f => (
                <button
                  key={f}
                  onClick={() => setInvestigationFilter(f)}
                  className="px-3 py-1 rounded text-xs transition-colors"
                  style={{
                    backgroundColor: investigationFilter === f ? colors.brandRed : colors.bgTertiary,
                    color: investigationFilter === f ? '#fff' : colors.textSecondary,
                  }}
                >
                  {f === 'mismatched' ? `Mismatched (${mismatchedRecords.length})` : f === 'matched' ? 'Correct' : 'All'}
                </button>
              ))}
            </div>

            {/* Investigation summary */}
            {mismatchedRecords.length > 0 && investigationFilter === 'mismatched' && (
              <div className="p-3 rounded border text-xs" style={{ backgroundColor: colors.bgSecondary, borderColor: colors.errorRed + '40' }}>
                <span style={{ color: colors.errorRed }}>⚠ {mismatchedRecords.length}</span>
                <span style={{ color: colors.textSecondary }}> records have mismatched predictions. Use the </span>
                <span style={{ color: colors.brandRed }}>Investigation Assistant</span>
                <span style={{ color: colors.textSecondary }}> (bottom-right) to analyze and get rule improvement suggestions.</span>
              </div>
            )}

            {/* Expected vs Predicted table */}
            {filteredRecordResults.length > 0 ? (
              <div className="border rounded overflow-hidden" style={{ borderColor: colors.border }}>
                <div className="max-h-[60vh] overflow-auto">
                  <table className="w-full text-xs">
                    <thead>
                      <tr style={{ backgroundColor: colors.bgTertiary, position: 'sticky', top: 0, zIndex: 1 }}>
                        <th className="px-3 py-2 text-left font-medium" style={{ color: colors.textSecondary }}>#</th>
                        <th className="px-3 py-2 text-left font-medium" style={{ color: colors.textSecondary }}>Text</th>
                        <th className="px-3 py-2 text-left font-medium" style={{ color: colors.textSecondary }}>Expected</th>
                        <th className="px-3 py-2 text-left font-medium" style={{ color: colors.textSecondary }}>Predicted</th>
                        <th className="px-3 py-2 text-center font-medium" style={{ color: colors.textSecondary }}>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredRecordResults.map((rec) => {
                        const expectedRoot = (rec.expected_category || '').split('.')[0]
                        const predictedRoot = (rec.predicted_category || '').split('.')[0]
                        const isMatch = rec.expected_category
                          ? expectedRoot === predictedRoot
                          : rec.matched
                        return (
                          <tr
                            key={rec.index}
                            style={{ borderTop: `1px solid ${colors.border}` }}
                            className="hover:opacity-80 transition-opacity"
                          >
                            <td className="px-3 py-2 font-mono" style={{ color: colors.textSecondary }}>{rec.index + 1}</td>
                            <td className="px-3 py-2 max-w-md" style={{ color: colors.textPrimary }}>
                              <div className="truncate" title={rec.text}>{rec.text}</div>
                            </td>
                            <td className="px-3 py-2">
                              <span className="px-1.5 py-0.5 rounded" style={{
                                backgroundColor: colors.bgTertiary,
                                color: colors.textPrimary,
                              }}>
                                {rec.expected_category || '—'}
                              </span>
                            </td>
                            <td className="px-3 py-2">
                              <span className="px-1.5 py-0.5 rounded" style={{
                                backgroundColor: isMatch ? colors.successGreen + '20' : colors.errorRed + '20',
                                color: isMatch ? colors.successGreen : colors.errorRed,
                              }}>
                                {rec.predicted_category || 'no_match'}
                              </span>
                            </td>
                            <td className="px-3 py-2 text-center">
                              {isMatch ? (
                                <CheckCircle size={14} style={{ color: colors.successGreen }} className="inline" />
                              ) : (
                                <XCircle size={14} style={{ color: colors.errorRed }} className="inline" />
                              )}
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center text-xs" style={{ color: colors.textSecondary }}>
                {metrics.record_results
                  ? 'No records match the current filter.'
                  : 'Run evaluation to see per-record results.'}
              </div>
            )}
          </div>
          )}

          {/* Investigation Assistant Modal */}
          {metrics.record_results && mismatchedRecords.length > 0 && (
            <InvestigationAssistantModal
              mismatchedRecords={mismatchedRecords}
              allRecordResults={metrics.record_results}
              categoryMetrics={metrics.category_breakdown}
            />
          )}
          </>
        ) : null}
      </div>

      {/* Status Bar */}
      <div
        style={{
          backgroundColor: colors.bgSecondary,
          borderTopColor: colors.border,
          color: colors.textSecondary,
        }}
        className="h-6 px-4 flex items-center border-t text-xs justify-between"
      >
        <span>
          {metrics && `Last evaluated: ${new Date(metrics.evaluation_timestamp).toLocaleString()}`}
        </span>
        <span>
          {metrics && `Evaluation time: ${metrics.evaluation_duration_seconds.toFixed(2)}s`}
        </span>
      </div>
    </div>
  )
}

export default Analytics
