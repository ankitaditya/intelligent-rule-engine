import { useState, useEffect } from 'react'
import { useTheme } from '../../../hooks/useTheme'
import '../../../styles/criteriaWizard.css'

interface Step2CreateJSONProps {
  onNext: (criteria: any) => void
  onBack: () => void
  initialValue?: string
}

export function Step2CreateJSON({
  onNext,
  onBack,
  initialValue = '',
}: Step2CreateJSONProps) {
  const { colors } = useTheme()
  const [jsonInput, setJsonInput] = useState(initialValue)
  const [jsonError, setJsonError] = useState<string | null>(null)
  const [parsedJSON, setParsedJSON] = useState<any>(null)

  // Validate JSON in real-time
  useEffect(() => {
    if (!jsonInput.trim()) {
      setJsonError('JSON is required')
      setParsedJSON(null)
      return
    }

    try {
      const parsed = JSON.parse(jsonInput)
      
      // Validate required fields
      if (!parsed.rule) {
        setJsonError('Missing required field: "rule"')
        setParsedJSON(null)
        return
      }
      
      setJsonError(null)
      setParsedJSON(parsed)
    } catch (e) {
      const message = e instanceof Error ? e.message : 'Invalid JSON'
      setJsonError(`JSON Error: ${message}`)
      setParsedJSON(null)
    }
  }, [jsonInput])

  const handleFormat = () => {
    try {
      const parsed = JSON.parse(jsonInput)
      setJsonInput(JSON.stringify(parsed, null, 2))
      setJsonError(null)
      setParsedJSON(parsed)
    } catch (e) {
      const message = e instanceof Error ? e.message : 'Invalid JSON'
      setJsonError(`Format Error: ${message}`)
    }
  }

  const handleNext = () => {
    if (parsedJSON && !jsonError) {
      onNext(parsedJSON)
    }
  }

  return (
    <div className="wizard-step">
      <div className="wizard-step-header">
        <h3 style={{ color: colors.textPrimary }}>Paste Criteria JSON</h3>
        <p style={{ color: colors.textSecondary }}>
          Paste valid criteria JSON. Required field: "rule"
        </p>
      </div>

      <div className="wizard-step-content">
        {/* JSON Input */}
        <div className="json-input-wrapper">
          <textarea
            value={jsonInput}
            onChange={(e) => setJsonInput(e.target.value)}
            placeholder="Paste your criteria JSON here..."
            className="json-textarea"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: jsonError ? colors.errorRed : colors.border,
              borderWidth: jsonError ? '2px' : '1px',
            }}
            spellCheck="false"
          />
          {jsonError && (
            <div
              className="validation-error"
              style={{
                color: colors.errorRed,
                backgroundColor: `${colors.errorRed}15`,
              }}
            >
              {jsonError}
            </div>
          )}
        </div>

        {/* Preview */}
        {parsedJSON && !jsonError && (
          <div className="json-preview">
            <h4 style={{ color: colors.textPrimary }}>Preview</h4>
            <pre
              style={{
                backgroundColor: colors.bgPrimary,
                color: colors.textSecondary,
                borderColor: colors.successGreen,
              }}
            >
              <code>{JSON.stringify(parsedJSON, null, 2)}</code>
            </pre>
          </div>
        )}
      </div>

      <div className="wizard-step-actions">
        <button
          onClick={handleFormat}
          className="wizard-button secondary"
          style={{
            backgroundColor: colors.bgSecondary,
            color: colors.textPrimary,
            borderColor: colors.border,
          }}
        >
          Format JSON
        </button>
      </div>

      <div className="wizard-step-footer">
        <button
          onClick={onBack}
          className="wizard-button secondary"
          style={{
            backgroundColor: colors.bgSecondary,
            color: colors.textPrimary,
            borderColor: colors.border,
          }}
        >
          Back
        </button>
        <button
          onClick={handleNext}
          className="wizard-button primary"
          disabled={!parsedJSON || !!jsonError}
          style={{
            backgroundColor: parsedJSON && !jsonError ? colors.successGreen : colors.bgTertiary,
            color: parsedJSON && !jsonError ? colors.bgPrimary : colors.textTertiary,
            cursor: parsedJSON && !jsonError ? 'pointer' : 'not-allowed',
            opacity: parsedJSON && !jsonError ? 1 : 0.5,
          }}
        >
          Review
        </button>
      </div>
    </div>
  )
}

export default Step2CreateJSON
