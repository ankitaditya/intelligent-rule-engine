import { Copy, Trash2, Eye, EyeOff } from 'lucide-react'
import { useState } from 'react'
import { useThemeContext } from '../../context/ThemeContext'
import { useNotification } from '../../hooks/useNotification'

interface EvaluationResultsPanelProps {
  result?: any
  onClear?: () => void
}

export function EvaluationResultsPanel({ result, onClear }: EvaluationResultsPanelProps) {
  const { colors } = useThemeContext()
  const { success } = useNotification()
  const [expandedResult, setExpandedResult] = useState<string | null>(null)
  const [expandedInvestigation, setExpandedInvestigation] = useState<string | null>(null)
  const [showMatched, setShowMatched] = useState(true)
  const [showNonMatched, setShowNonMatched] = useState(true)

  const handleCopy = () => {
    if (result) {
      navigator.clipboard.writeText(JSON.stringify(result, null, 2))
      success('Results copied to clipboard')
    }
  }

  const renderResults = (data: any, depth: number = 0): React.ReactNode => {
    if (!data) return null

    if (Array.isArray(data)) {
      return (
        <div className="space-y-2">
          {data.map((item, index) => (
            <div key={index} style={{ color: colors.textPrimary }}>
              <div className="text-xs font-mono">
                <span style={{ color: colors.successGreen }}>[{index}]</span>
              </div>
              <div className="ml-4">{renderResults(item, depth + 1)}</div>
            </div>
          ))}
        </div>
      )
    }

    if (typeof data === 'object' && data !== null) {
      return (
        <div className="space-y-1 text-xs">
          {Object.entries(data).map(([key, value]) => (
            <div key={key}>
              <span style={{ color: '#9cdcfe' }}>{key}:</span>
              {typeof value === 'object' && value !== null ? (
                <div className="ml-4 mt-1">{renderResults(value, depth + 1)}</div>
              ) : typeof value === 'string' ? (
                <span style={{ color: '#ce9178' }}> "{value}"</span>
              ) : typeof value === 'boolean' ? (
                <span style={{ color: colors.successGreen }}> {String(value)}</span>
              ) : typeof value === 'number' ? (
                <span style={{ color: '#b5cea8' }}> {value}</span>
              ) : (
                <span style={{ color: colors.textSecondary }}> {String(value)}</span>
              )}
            </div>
          ))}
        </div>
      )
    }

    return <span>{String(data)}</span>
  }

  const getStatusColor = (result: any) => {
    if (result.evaluate_all) {
      return colors.textSecondary
    }
    return result.matched ? colors.successGreen : colors.errorRed
  }

  // Check if this is a rule set evaluation result
  const isRuleSetResult = result?.rule_set_id && Array.isArray(result?.results)

  const renderRuleSetResults = () => {
    if (!isRuleSetResult) return null

    const matchedResults = result.results?.filter((r: any) => r.matched) || []
    const nonMatchedResults = result.results?.filter((r: any) => !r.matched) || []

    return (
      <div className="space-y-3">
        {/* Header info */}
        <div
          className="p-3 rounded text-xs"
          style={{
            backgroundColor: colors.bgPrimary,
            borderLeft: `2px solid ${colors.brandRed}`,
          }}
        >
          <div style={{ color: colors.brandRed }} className="font-medium">
            {matchedResults.length} of {result.results?.length || 0} classes matched
          </div>
          <div style={{ color: colors.textSecondary }} className="text-xs mt-1">
            Rule Set: {result.rule_set_id}
          </div>
          {result.text_converted && (
            <div style={{ color: colors.successGreen }} className="text-xs mt-1">
              JSON converted to text format
            </div>
          )}
        </div>

        {/* Matched Results */}
        {showMatched && matchedResults.length > 0 && (
          <div>
            <div
              className="text-xs font-medium mb-2 p-2 rounded"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.successGreen,
              }}
            >
              ✓ Matched ({matchedResults.length})
            </div>
            <div className="space-y-2">
              {matchedResults.map((res: any, idx: number) => (
                <div
                  key={`matched-${idx}`}
                  className="p-2 rounded text-xs border-l-2"
                  style={{
                    backgroundColor: colors.bgTertiary,
                    borderColor: colors.successGreen,
                  }}
                >
                  <div
                    className="font-mono cursor-pointer"
                    onClick={() =>
                      setExpandedResult(
                        expandedResult === `matched-${idx}` ? null : `matched-${idx}`
                      )
                    }
                    style={{ color: colors.textPrimary }}
                  >
                    {res.class_name}
                  </div>
                  {expandedResult === `matched-${idx}` && (
                    <div className="mt-2 ml-2 text-xs" style={{ color: colors.textSecondary }}>
                      <div
                        className="p-2 rounded mb-2 cursor-pointer"
                        onClick={() =>
                          setExpandedInvestigation(
                            expandedInvestigation === `matched-${idx}`
                              ? null
                              : `matched-${idx}`
                          )
                        }
                        style={{
                          backgroundColor: colors.bgPrimary,
                          color: colors.textPrimary,
                        }}
                      >
                        {expandedInvestigation === `matched-${idx}` ? '▼' : '▶'} Investigation
                      </div>
                      {expandedInvestigation === `matched-${idx}` && res.investigation && (
                        <div
                          className="p-2 rounded font-mono text-xs overflow-auto max-h-32"
                          style={{
                            backgroundColor: colors.bgPrimary,
                            color: colors.textSecondary,
                          }}
                        >
                          {JSON.stringify(res.investigation, null, 2)}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Non-Matched Results */}
        {showNonMatched && nonMatchedResults.length > 0 && (
          <div>
            <div
              className="text-xs font-medium mb-2 p-2 rounded"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.errorRed,
              }}
            >
              ✗ Non-Matched ({nonMatchedResults.length})
            </div>
            <div className="space-y-2">
              {nonMatchedResults.map((res: any, idx: number) => (
                <div
                  key={`non-matched-${idx}`}
                  className="p-2 rounded text-xs border-l-2"
                  style={{
                    backgroundColor: colors.bgTertiary,
                    borderColor: colors.errorRed,
                  }}
                >
                  <div
                    className="font-mono cursor-pointer"
                    onClick={() =>
                      setExpandedResult(
                        expandedResult === `non-matched-${idx}` ? null : `non-matched-${idx}`
                      )
                    }
                    style={{ color: colors.textPrimary }}
                  >
                    {res.class_name}
                  </div>
                  {expandedResult === `non-matched-${idx}` && (
                    <div className="mt-2 ml-2 text-xs" style={{ color: colors.textSecondary }}>
                      <div
                        className="p-2 rounded cursor-pointer"
                        onClick={() =>
                          setExpandedInvestigation(
                            expandedInvestigation === `non-matched-${idx}`
                              ? null
                              : `non-matched-${idx}`
                          )
                        }
                        style={{
                          backgroundColor: colors.bgPrimary,
                          color: colors.textPrimary,
                        }}
                      >
                        {expandedInvestigation === `non-matched-${idx}` ? '▼' : '▶'} Details
                      </div>
                      {expandedInvestigation === `non-matched-${idx}` && res.investigation && (
                        <div
                          className="p-2 rounded font-mono text-xs overflow-auto max-h-32 mt-2"
                          style={{
                            backgroundColor: colors.bgPrimary,
                            color: colors.textSecondary,
                          }}
                        >
                          {JSON.stringify(res.investigation, null, 2)}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full" style={{ backgroundColor: colors.bgPrimary }}>
      {/* Header */}
      <div
        className="px-4 py-3 border-b text-xs uppercase tracking-wider flex items-center justify-between"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgTertiary,
          color: colors.textSecondary,
        }}
      >
        <span>Evaluation Results</span>
        {result && (
          <div className="flex gap-2">
            <button
              onClick={handleCopy}
              title="Copy results"
              className="px-2 py-1 rounded text-xs flex items-center gap-1 transition-opacity"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
              }}
            >
              <Copy size={12} />
              Copy
            </button>
            <button
              onClick={onClear}
              title="Clear results"
              className="px-2 py-1 rounded text-xs flex items-center gap-1 transition-opacity"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
              }}
            >
              <Trash2 size={12} />
              Clear
            </button>
          </div>
        )}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-auto" style={{ backgroundColor: colors.bgSecondary }}>
        {!result ? (
          <div className="p-4" style={{ color: colors.textSecondary }}>
            <div className="text-xs">Run evaluation to see results</div>
          </div>
        ) : isRuleSetResult ? (
          <div className="p-4">
            {/* Filters for rule set results */}
            <div className="flex gap-2 mb-3 flex-wrap">
              <button
                onClick={() => setShowMatched(!showMatched)}
                className="px-2 py-1 rounded text-xs flex items-center gap-1"
                style={{
                  backgroundColor: showMatched ? colors.successGreen : colors.bgTertiary,
                  color: showMatched ? colors.bgPrimary : colors.textPrimary,
                }}
              >
                {showMatched ? <Eye size={12} /> : <EyeOff size={12} />}
                Matched ({result.results?.filter((r: any) => r.matched).length || 0})
              </button>
              <button
                onClick={() => setShowNonMatched(!showNonMatched)}
                className="px-2 py-1 rounded text-xs flex items-center gap-1"
                style={{
                  backgroundColor: showNonMatched ? colors.errorRed : colors.bgTertiary,
                  color: showNonMatched ? colors.bgPrimary : colors.textPrimary,
                }}
              >
                {showNonMatched ? <Eye size={12} /> : <EyeOff size={12} />}
                Non-Matched ({result.results?.filter((r: any) => !r.matched).length || 0})
              </button>
            </div>
            {renderRuleSetResults()}
          </div>
        ) : (
          <div className="p-4 font-mono text-xs space-y-3">
            {/* Status Summary */}
            <div
              className="p-3 rounded"
              style={{
                backgroundColor: colors.bgPrimary,
                borderLeft: `2px solid ${getStatusColor(result)}`,
              }}
            >
              <div style={{ color: getStatusColor(result) }} className="font-medium">
                {result.evaluate_all
                  ? `${result.results?.filter((r: any) => r.matched).length || 0}/${result.results?.length || 0} matched`
                  : result.matched
                    ? '✓ MATCHED'
                    : '✗ NO MATCH'}
              </div>
              {result.evaluate_all ? (
                <div style={{ color: colors.textSecondary }} className="text-xs mt-1">
                  Evaluated against all rules
                </div>
              ) : (
                <>
                  <div style={{ color: colors.textSecondary }} className="text-xs mt-1">
                    Class: {result.class_name}
                  </div>
                  <div style={{ color: colors.textSecondary }} className="text-xs">
                    Version: {result.version_id}
                  </div>
                </>
              )}
            </div>

            {/* Results */}
            <div>
              <div style={{ color: colors.textSecondary }} className="text-xs mb-2">
                // Full Results
              </div>
              {renderResults(result)}
            </div>
          </div>
        )}
      </div>

      {/* Footer */}
      <div
        className="px-4 py-2 border-t text-xs space-y-1"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgTertiary,
          color: colors.textSecondary,
        }}
      >
        {result ? (
          <>
            {isRuleSetResult ? (
              <>
                <div>
                  Text: {result.text_converted ? 'JSON converted' : 'Plain text'} ({result.text_preview?.substring(0, 50)}...)
                </div>
                <div>
                  Evaluated at: {new Date(result.evaluated_at).toLocaleTimeString()}
                </div>
              </>
            ) : (
              <>
                <div>
                  Text length: {result.text_preview?.length || 'N/A'} chars
                </div>
                <div>
                  Evaluated at: {result.timestamp ? new Date(result.timestamp).toLocaleTimeString() : 'N/A'}
                </div>
              </>
            )}
          </>
        ) : (
          'No results'
        )}
      </div>
    </div>
  )
}

export default EvaluationResultsPanel
