import React, { useState } from 'react'
import { useTheme } from '../hooks/useTheme'
import '../styles/batchResults.css'

interface ClassEval {
  class_name: string
  matched: boolean
  confidence: number
  rule_results: Record<string, any>
}

interface EvaluationSummary {
  total_classes_evaluated: number
  matched_count: number
  not_matched_count: number
  match_rate: number
  top_matches: Array<{
    class_name: string
    confidence: number
    matched: boolean
  }>
}

interface BatchResult {
  item_id: string
  text: string
  matched_category?: string
  final_decision: string
  confidence: number
  classes_evaluated: ClassEval[]
  evaluation_summary: EvaluationSummary
  rule_results: Record<string, any>
  processing_time_ms: number
}

interface BatchEvaluationResultsProps {
  results: BatchResult[]
  isLoading?: boolean
  error?: string
}

export function BatchEvaluationResults({
  results,
  isLoading = false,
  error,
}: BatchEvaluationResultsProps) {
  const { colors } = useTheme()
  const [expandedItems, setExpandedItems] = useState<Set<string>>(new Set())

  const toggleExpanded = (itemId: string) => {
    const newSet = new Set(expandedItems)
    if (newSet.has(itemId)) {
      newSet.delete(itemId)
    } else {
      newSet.add(itemId)
    }
    setExpandedItems(newSet)
  }

  if (isLoading) {
    return (
      <div
        className="batch-results-container"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        <div className="loading-spinner">Evaluating texts...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div
        className="batch-results-container"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        <div className="error-message" style={{ color: colors.errorRed }}>
          Error: {error}
        </div>
      </div>
    )
  }

  if (!results || results.length === 0) {
    return (
      <div
        className="batch-results-container"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        <div
          className="empty-state"
          style={{ color: colors.textSecondary }}
        >
          No results yet. Submit batch evaluation to see results here.
        </div>
      </div>
    )
  }

  // Calculate overall stats
  const totalMatched = results.filter(r => r.matched_category).length
  const overallStats = {
    total: results.length,
    matched: totalMatched,
    notMatched: results.length - totalMatched,
    matchRate: (totalMatched / results.length * 100).toFixed(1),
    avgConfidence: (results.reduce((sum, r) => sum + r.confidence, 0) / results.length).toFixed(3),
    avgProcessingTime: (results.reduce((sum, r) => sum + r.processing_time_ms, 0) / results.length).toFixed(1),
  }

  return (
    <div
      className="batch-results-container"
      style={{ backgroundColor: colors.bgPrimary }}
    >
      {/* Summary Statistics */}
      <div className="batch-summary" style={{ borderColor: colors.border }}>
        <h3 style={{ color: colors.textPrimary }}>Batch Evaluation Summary</h3>
        <div className="summary-grid">
          <div className="summary-card" style={{ backgroundColor: colors.bgSecondary }}>
            <div className="summary-value" style={{ color: colors.successGreen }}>
              {overallStats.matched}
            </div>
            <div className="summary-label" style={{ color: colors.textSecondary }}>
              Matched Classes
            </div>
          </div>
          <div className="summary-card" style={{ backgroundColor: colors.bgSecondary }}>
            <div className="summary-value" style={{ color: colors.warningOrange }}>
              {overallStats.notMatched}
            </div>
            <div className="summary-label" style={{ color: colors.textSecondary }}>
              Not Matched
            </div>
          </div>
          <div className="summary-card" style={{ backgroundColor: colors.bgSecondary }}>
            <div className="summary-value" style={{ color: colors.textPrimary }}>
              {overallStats.matchRate}%
            </div>
            <div className="summary-label" style={{ color: colors.textSecondary }}>
              Match Rate
            </div>
          </div>
          <div className="summary-card" style={{ backgroundColor: colors.bgSecondary }}>
            <div className="summary-value" style={{ color: colors.textPrimary }}>
              {overallStats.avgConfidence}
            </div>
            <div className="summary-label" style={{ color: colors.textSecondary }}>
              Avg Confidence
            </div>
          </div>
        </div>
      </div>

      {/* Results Table */}
      <div className="batch-results-table">
        <table style={{ borderColor: colors.border }}>
          <thead style={{ backgroundColor: colors.bgSecondary }}>
            <tr>
              <th style={{ color: colors.textPrimary }}>Text Preview</th>
              <th style={{ color: colors.textPrimary }}>Category</th>
              <th style={{ color: colors.textPrimary }}>Decision</th>
              <th style={{ color: colors.textPrimary }}>Confidence</th>
              <th style={{ color: colors.textPrimary }}>Classes</th>
              <th style={{ color: colors.textPrimary }}>Time (ms)</th>
              <th style={{ color: colors.textPrimary }}>Action</th>
            </tr>
          </thead>
          <tbody>
            {results.map((result) => {
              const isExpanded = expandedItems.has(result.item_id)
              const matchedCount = result.classes_evaluated.filter(c => c.matched).length
              const textPreview = result.text.substring(0, 50) + (result.text.length > 50 ? '...' : '')

              return (
                <React.Fragment key={result.item_id}>
                  <tr
                    className={`result-row ${result.matched_category ? 'matched' : 'not-matched'}`}
                    style={{
                      backgroundColor: colors.bgPrimary,
                      borderColor: colors.border,
                    }}
                  >
                    <td
                      title={result.text}
                      style={{ color: colors.textSecondary }}
                    >
                      {textPreview}
                    </td>
                    <td style={{ color: colors.textPrimary }}>
                      {result.matched_category || '-'}
                    </td>
                    <td>
                      <span
                        className={`decision-badge ${result.final_decision}`}
                        style={{
                          backgroundColor:
                            result.final_decision === 'match'
                              ? colors.successGreen
                              : colors.errorRed,
                          color: 'white',
                        }}
                      >
                        {result.final_decision.toUpperCase()}
                      </span>
                    </td>
                    <td style={{ color: colors.textPrimary }}>
                      {(result.confidence * 100).toFixed(1)}%
                    </td>
                    <td style={{ color: colors.textPrimary }}>
                      {matchedCount}/{result.classes_evaluated.length}
                    </td>
                    <td style={{ color: colors.textSecondary }}>
                      {result.processing_time_ms.toFixed(2)}
                    </td>
                    <td>
                      <button
                        className="expand-button"
                        onClick={() => toggleExpanded(result.item_id)}
                        title={isExpanded ? 'Collapse details' : 'Expand details'}
                        style={{
                          backgroundColor: colors.bgSecondary,
                          color: colors.textPrimary,
                          border: `1px solid ${colors.border}`,
                        }}
                      >
                        {isExpanded ? '▼' : '▶'}
                      </button>
                    </td>
                  </tr>

                  {/* Expanded Details Row */}
                  {isExpanded && (
                    <tr
                      className="details-row"
                      style={{
                        backgroundColor: colors.bgSecondary,
                        borderColor: colors.border,
                      }}
                    >
                      <td colSpan={7}>
                        <div className="details-content">
                          {/* Summary */}
                          <div className="detail-section">
                            <h4 style={{ color: colors.textPrimary }}>
                              Evaluation Summary
                            </h4>
                            <div
                              className="detail-info"
                              style={{ color: colors.textSecondary }}
                            >
                              <p>
                                Total Classes Evaluated: {result.evaluation_summary.total_classes_evaluated}
                              </p>
                              <p>
                                Matched: {result.evaluation_summary.matched_count}, Not Matched: {result.evaluation_summary.not_matched_count}
                              </p>
                              <p>
                                Match Rate: {(result.evaluation_summary.match_rate * 100).toFixed(1)}%
                              </p>
                            </div>
                          </div>

                          {/* Top Matches */}
                          <div className="detail-section">
                            <h4 style={{ color: colors.textPrimary }}>
                              Top Matches
                            </h4>
                            <div className="top-matches-list">
                              {result.evaluation_summary.top_matches.map((match, idx) => (
                                <div
                                  key={idx}
                                  className="match-item"
                                  style={{
                                    backgroundColor: colors.bgPrimary,
                                    borderColor: colors.border,
                                  }}
                                >
                                  <div
                                    className="match-name"
                                    style={{ color: colors.textPrimary }}
                                  >
                                    {match.class_name}
                                  </div>
                                  <div className="match-meta">
                                    <span
                                      className={`match-status ${match.matched ? 'matched' : 'not-matched'}`}
                                      style={{
                                        color: match.matched
                                          ? colors.successGreen
                                          : colors.textSecondary,
                                      }}
                                    >
                                      {match.matched ? 'Matched' : 'Not Matched'}
                                    </span>
                                    <span style={{ color: colors.textSecondary }}>
                                      Confidence: {(match.confidence * 100).toFixed(1)}%
                                    </span>
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>

                          {/* All Classes */}
                          <div className="detail-section">
                            <h4 style={{ color: colors.textPrimary }}>
                              All Classes Evaluated
                            </h4>
                            <div className="all-classes-list">
                              {result.classes_evaluated.map((classEval, idx) => (
                                <div
                                  key={idx}
                                  className={`class-item ${classEval.matched ? 'matched' : 'not-matched'}`}
                                  style={{
                                    backgroundColor: classEval.matched
                                      ? colors.bgPrimary
                                      : colors.bgSecondary,
                                    borderColor: classEval.matched
                                      ? colors.successGreen
                                      : colors.border,
                                  }}
                                >
                                  <div className="class-header">
                                    <span style={{ color: colors.textPrimary }}>
                                      {classEval.class_name}
                                    </span>
                                    <span
                                      className={`status-badge ${classEval.matched ? 'matched' : 'not-matched'}`}
                                      style={{
                                        backgroundColor: classEval.matched
                                          ? colors.successGreen
                                          : colors.textSecondary,
                                        color: 'white',
                                      }}
                                    >
                                      {classEval.matched ? 'Match' : 'No Match'}
                                    </span>
                                  </div>
                                  <div
                                    className="class-confidence"
                                    style={{ color: colors.textSecondary }}
                                  >
                                    Confidence: {(classEval.confidence * 100).toFixed(1)}%
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        </div>
                      </td>
                    </tr>
                  )}
                </React.Fragment>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default BatchEvaluationResults
