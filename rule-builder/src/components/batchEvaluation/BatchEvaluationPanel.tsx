/**
 * BatchEvaluationPanel Component
 * UI for testing batch evaluations with results matrix display
 */

import React, { useState } from 'react'
import {
  PlayCircle,
  X,
  CheckCircle2,
  XCircle,
  Clock,
  AlertCircle,
  Copy,
  Download,
} from 'lucide-react'
import { useBatchEvaluation } from '../../hooks/useBatchEvaluation'
import type { EvaluationResult } from '../../services/batchEvaluationService'
import './batchEvaluationPanel.css'

export const BatchEvaluationPanel: React.FC = () => {
  const [inputText, setInputText] = useState('')
  const [criteriaId, setCriteriaId] = useState('fctg-5-issue-type-version1')
  const [showPanel, setShowPanel] = useState(false)

  const {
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
  } = useBatchEvaluation()

  const handleSubmit = async () => {
    if (!inputText.trim()) {
      alert('Please enter text to evaluate')
      return
    }
    await submitEvaluation(inputText, criteriaId)
  }

  const handleReset = () => {
    reset()
    setInputText('')
  }

  const getStatusIcon = () => {
    if (isFailed) return <XCircle className="status-icon failed" />
    if (isComplete) return <CheckCircle2 className="status-icon success" />
    if (isLoading) return <Clock className="status-icon pending" />
    return null
  }

  const getStatusText = () => {
    if (!status) return 'Ready'
    switch (status.state) {
      case 'PENDING':
        return 'Pending...'
      case 'STARTED':
        return 'Evaluating...'
      case 'SUCCESS':
        return 'Complete'
      case 'FAILURE':
        return 'Failed'
      case 'RETRY':
        return 'Retrying...'
      default:
        return status.state
    }
  }

  const exportResultsCSV = () => {
    if (!result?.results) return

    // Create CSV header
    const allClasses = Object.keys(result.all_classes_evaluated || {})
    const headers = ['Email Text', 'Matched Category', ...allClasses]

    // Create CSV rows
    const rows = result.results.map((r: EvaluationResult) => [
      `"${r.input_text.replace(/"/g, '""').substring(0, 100)}"`,
      r.matched_category || 'None',
      ...allClasses.map((cls) => (result.all_classes_evaluated[cls] === 'matched' ? 'Yes' : 'No')),
    ])

    // Combine and download
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `batch-evaluation-${new Date().toISOString()}.csv`
    link.click()
  }

  const copyResultsJSON = () => {
    if (!result) return
    navigator.clipboard.writeText(JSON.stringify(result, null, 2))
    alert('Results copied to clipboard!')
  }

  return (
    <div className="batch-evaluation-panel">
      {/* Floating Button */}
      {!showPanel && (
        <button
          className="batch-evaluation-floating-btn"
          onClick={() => setShowPanel(true)}
          title="Open Batch Evaluation"
        >
          <PlayCircle size={20} />
        </button>
      )}

      {/* Panel */}
      {showPanel && (
        <div className="batch-evaluation-container">
          {/* Header */}
          <div className="batch-evaluation-header">
            <h2>Batch Evaluation</h2>
            <button
              className="close-btn"
              onClick={() => setShowPanel(false)}
              title="Close panel"
            >
              <X size={20} />
            </button>
          </div>

          {/* Input Section */}
          <div className="batch-evaluation-input-section">
            <div className="form-group">
              <label>Email Text</label>
              <textarea
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                placeholder="Paste email content here..."
                disabled={isLoading}
                rows={6}
              />
            </div>

            <div className="form-group">
              <label>Criteria ID</label>
              <input
                type="text"
                value={criteriaId}
                onChange={(e) => setCriteriaId(e.target.value)}
                disabled={isLoading}
              />
            </div>

            <div className="form-actions">
              <button
                className="btn-primary"
                onClick={handleSubmit}
                disabled={isLoading || !inputText.trim()}
              >
                <PlayCircle size={16} />
                Submit Evaluation
              </button>
              {(isLoading || isComplete || isFailed) && (
                <button className="btn-secondary" onClick={handleReset} disabled={isLoading}>
                  <X size={16} />
                  Reset
                </button>
              )}
            </div>
          </div>

          {/* Status Section */}
          {taskId && (
            <div className="batch-evaluation-status-section">
              <div className="status-header">
                {getStatusIcon()}
                <div className="status-info">
                  <h3>{getStatusText()}</h3>
                  <p>Task ID: {taskId}</p>
                </div>
                {isLoading && (
                  <button className="btn-cancel" onClick={cancelEvaluation}>
                    Cancel
                  </button>
                )}
              </div>

              {error && (
                <div className="status-error">
                  <AlertCircle size={16} />
                  <span>{error}</span>
                </div>
              )}
            </div>
          )}

          {/* Results Section */}
          {result && (
            <div className="batch-evaluation-results-section">
              <div className="results-header">
                <h3>Results</h3>
                <div className="results-actions">
                  <button className="btn-icon" onClick={copyResultsJSON} title="Copy JSON">
                    <Copy size={16} />
                  </button>
                  <button className="btn-icon" onClick={exportResultsCSV} title="Export CSV">
                    <Download size={16} />
                  </button>
                </div>
              </div>

              {/* Results Matrix */}
              <div className="results-matrix-wrapper">
                <table className="results-matrix">
                  <thead>
                    <tr>
                      <th>Email Preview</th>
                      <th>Matched Category</th>
                      {Object.keys(result.all_classes_evaluated || {}).map((cls) => (
                        <th key={cls} className="class-column">
                          {cls}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.results.map((item: EvaluationResult, idx: number) => (
                      <tr key={idx}>
                        <td className="email-preview">
                          {item.input_text.substring(0, 100)}
                          {item.input_text.length > 100 ? '...' : ''}
                        </td>
                        <td className="matched-category">
                          {item.matched_category ? (
                            <span className="badge-match">{item.matched_category}</span>
                          ) : (
                            <span className="badge-no-match">No match</span>
                          )}
                        </td>
                        {Object.keys(result.all_classes_evaluated || {}).map((cls) => (
                          <td key={cls} className="class-cell">
                            {result.all_classes_evaluated[cls] === 'matched' ? (
                              <CheckCircle2
                                size={16}
                                className="icon-match"
                                aria-label="Matched"
                              />
                            ) : (
                              <XCircle
                                size={16}
                                className="icon-no-match"
                                aria-label="Not matched"
                              />
                            )}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Statistics */}
              <div className="results-statistics">
                <div className="stat-card">
                  <span className="stat-label">Total Emails</span>
                  <span className="stat-value">{result.results.length}</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Matched</span>
                  <span className="stat-value">
                    {result.results.filter((r: EvaluationResult) => r.matched_category).length}
                  </span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Total Classes</span>
                  <span className="stat-value">
                    {Object.keys(result.all_classes_evaluated || {}).length}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
