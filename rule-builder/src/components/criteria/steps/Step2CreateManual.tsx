import { useState, useMemo } from 'react'
import { useTheme } from '../../../hooks/useTheme'
import '../../../styles/criteriaWizard.css'

interface Step2CreateManualProps {
  onNext: (criteria: any) => void
  onBack: () => void
}

export function Step2CreateManual({
  onNext,
  onBack,
}: Step2CreateManualProps) {
  const { colors } = useTheme()
  const [className, setClassName] = useState('')
  const [description, setDescription] = useState('')
  const [versionId, setVersionId] = useState('v1')
  const [active, setActive] = useState(true)
  const [ruleJSON, setRuleJSON] = useState('')
  const [ruleError, setRuleError] = useState<string | null>(null)

  // Parse and validate rule JSON
  const parsedRule = useMemo(() => {
    if (!ruleJSON.trim()) {
      setRuleError('Rule JSON is required')
      return null
    }

    try {
      const parsed = JSON.parse(ruleJSON)
      
      // Basic validation - rule should be object with operators or leaf nodes
      if (typeof parsed !== 'object' || parsed === null) {
        setRuleError('Rule must be a JSON object')
        return null
      }

      setRuleError(null)
      return parsed
    } catch (e) {
      const message = e instanceof Error ? e.message : 'Invalid JSON'
      setRuleError(`Invalid Rule JSON: ${message}`)
      return null
    }
  }, [ruleJSON])

  // Build final criteria object
  const finalCriteria = useMemo(() => {
    if (!className.trim() || !parsedRule || ruleError) {
      return null
    }

    return {
      class_name: className.trim(),
      description: description.trim() || undefined,
      version_id: versionId.trim() || 'v1',
      active,
      rule: parsedRule,
    }
  }, [className, description, versionId, active, parsedRule, ruleError])

  const canProceed = !!finalCriteria && !ruleError && className.trim().length > 0

  const handleFormatRule = () => {
    try {
      const parsed = JSON.parse(ruleJSON)
      setRuleJSON(JSON.stringify(parsed, null, 2))
      setRuleError(null)
    } catch (e) {
      const message = e instanceof Error ? e.message : 'Invalid JSON'
      setRuleError(`Format Error: ${message}`)
    }
  }

  return (
    <div className="wizard-step">
      <div className="wizard-step-header">
        <h3 style={{ color: colors.textPrimary }}>Manual Criteria Entry</h3>
        <p style={{ color: colors.textSecondary }}>
          Fill in the form fields. Required: Class Name and Rule JSON.
        </p>
      </div>

      <div className="wizard-step-content">
        {/* Class Name */}
        <div className="form-group">
          <label style={{ color: colors.textPrimary }}>
            Class Name <span style={{ color: colors.errorRed }}>*</span>
          </label>
          <input
            type="text"
            value={className}
            onChange={(e) => setClassName(e.target.value)}
            placeholder="e.g., disputes_chargebacks.vcc_overcharge"
            className="form-input"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: colors.border,
            }}
          />
          {className && (
            <small style={{ color: colors.textSecondary }}>
              {className.length} characters
            </small>
          )}
        </div>

        {/* Description */}
        <div className="form-group">
          <label style={{ color: colors.textPrimary }}>Description</label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional: Describe what this criteria does..."
            className="form-textarea"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: colors.border,
              height: '80px',
            }}
          />
        </div>

        {/* Version ID */}
        <div className="form-group">
          <label style={{ color: colors.textPrimary }}>Version ID</label>
          <input
            type="text"
            value={versionId}
            onChange={(e) => setVersionId(e.target.value)}
            placeholder="e.g., v1, v2, main"
            className="form-input"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: colors.border,
            }}
          />
        </div>

        {/* Active */}
        <div className="form-group">
          <label style={{ color: colors.textPrimary }}>
            <input
              type="checkbox"
              checked={active}
              onChange={(e) => setActive(e.target.checked)}
              style={{ marginRight: '8px' }}
            />
            Active
          </label>
          <small style={{ color: colors.textSecondary }}>
            Inactive criteria won't be evaluated
          </small>
        </div>

        {/* Rule JSON */}
        <div className="form-group">
          <label style={{ color: colors.textPrimary }}>
            Rule JSON <span style={{ color: colors.errorRed }}>*</span>
          </label>
          <textarea
            value={ruleJSON}
            onChange={(e) => setRuleJSON(e.target.value)}
            placeholder={`Paste rule JSON, e.g.:\n{\n  "op": "AND",\n  "left": {"keyword": "vcc"},\n  "right": {"keyword": "overcharge"}\n}`}
            className="form-textarea"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: ruleError ? colors.errorRed : colors.border,
              borderWidth: ruleError ? '2px' : '1px',
              height: '150px',
              fontFamily: 'monospace',
            }}
            spellCheck="false"
          />
          {ruleError && (
            <div
              style={{
                color: colors.errorRed,
                marginTop: '6px',
                fontSize: '12px',
              }}
            >
              {ruleError}
            </div>
          )}
        </div>

        {/* Preview */}
        {finalCriteria && (
          <div className="form-preview">
            <h4 style={{ color: colors.textPrimary }}>Preview</h4>
            <pre
              style={{
                backgroundColor: colors.bgPrimary,
                color: colors.textSecondary,
                borderColor: colors.successGreen,
                borderWidth: '1px',
                borderStyle: 'solid',
                padding: '12px',
                borderRadius: '4px',
              }}
            >
              <code>{JSON.stringify(finalCriteria, null, 2)}</code>
            </pre>
          </div>
        )}
      </div>

      <div className="wizard-step-actions">
        <button
          onClick={handleFormatRule}
          className="wizard-button secondary"
          style={{
            backgroundColor: colors.bgSecondary,
            color: colors.textPrimary,
            borderColor: colors.border,
          }}
        >
          Format Rule JSON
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
          onClick={() => canProceed && onNext(finalCriteria)}
          className="wizard-button primary"
          disabled={!canProceed}
          style={{
            backgroundColor: canProceed ? colors.successGreen : colors.bgTertiary,
            color: canProceed ? colors.bgPrimary : colors.textTertiary,
            cursor: canProceed ? 'pointer' : 'not-allowed',
            opacity: canProceed ? 1 : 0.5,
          }}
        >
          Review
        </button>
      </div>
    </div>
  )
}

export default Step2CreateManual
