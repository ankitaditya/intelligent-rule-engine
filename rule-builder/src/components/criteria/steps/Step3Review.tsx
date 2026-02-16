import { useState } from 'react'
import { useTheme } from '../../../hooks/useTheme'
import criteriaService from '../../../services/criteriaService'
import '../../../styles/criteriaWizard.css'

interface Step3ReviewProps {
  criteria: any
  onEdit: () => void
  onSaveSuccess: () => void
  onCancel: () => void
}

export function Step3Review({
  criteria,
  onEdit,
  onSaveSuccess,
  onCancel,
}: Step3ReviewProps) {
  const { colors } = useTheme()
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSave = async () => {
    if (!criteria.class_name) {
      setError('Class name is required')
      return
    }

    setSaving(true)
    setError(null)

    try {
      await criteriaService.createCriteria(criteria.class_name, {
        rule: criteria.rule,
        description: criteria.description || undefined,
        created_by: 'ui-user',
      })

      onSaveSuccess()
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to save criteria'
      setError(message)
      console.error('Save error:', err)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="wizard-step">
      <div className="wizard-step-header">
        <h3 style={{ color: colors.textPrimary }}>Review &amp; Save</h3>
        <p style={{ color: colors.textSecondary }}>
          Review your criteria before saving. You can edit it later if needed.
        </p>
      </div>

      <div className="wizard-step-content review-mode-layout">
        {/* Criteria Summary */}
        <div
          className="review-summary"
          style={{
            backgroundColor: colors.bgSecondary,
            borderColor: colors.border,
            padding: '16px',
            borderRadius: '6px',
            marginBottom: '16px',
          }}
        >
          <div className="review-field">
            <label style={{ color: colors.textPrimary }}>Class Name:</label>
            <span style={{ color: colors.textSecondary }}>
              {criteria.class_name || 'N/A'}
            </span>
          </div>

          {criteria.description && (
            <div className="review-field">
              <label style={{ color: colors.textPrimary }}>Description:</label>
              <span style={{ color: colors.textSecondary }}>
                {criteria.description}
              </span>
            </div>
          )}

          <div className="review-field">
            <label style={{ color: colors.textPrimary }}>Version ID:</label>
            <span style={{ color: colors.textSecondary }}>
              {criteria.version_id || 'v1'}
            </span>
          </div>

          <div className="review-field">
            <label style={{ color: colors.textPrimary }}>Active:</label>
            <span style={{ color: criteria.active !== false ? colors.successGreen : colors.errorRed }}>
              {criteria.active !== false ? 'Yes' : 'No'}
            </span>
          </div>
        </div>

        {/* Rule JSON */}
        <div className="review-rule">
          <label style={{ color: colors.textPrimary, display: 'block', marginBottom: '8px' }}>
            Rule JSON:
          </label>
          <pre
            style={{
              backgroundColor: colors.bgPrimary,
              color: colors.textSecondary,
              padding: '12px',
              borderRadius: '6px',
              borderColor: colors.border,
              borderWidth: '1px',
              borderStyle: 'solid',
              maxHeight: '300px',
              overflowY: 'auto',
              fontSize: '11px',
              lineHeight: '1.4',
              fontFamily: 'monospace',
            }}
          >
            <code>{JSON.stringify(criteria.rule, null, 2)}</code>
          </pre>
        </div>

        {/* Error Display */}
        {error && (
          <div
            style={{
              backgroundColor: `${colors.errorRed}15`,
              borderColor: colors.errorRed,
              borderWidth: '1px',
              borderStyle: 'solid',
              borderRadius: '4px',
              padding: '12px',
              color: colors.errorRed,
              marginTop: '12px',
              fontSize: '12px',
            }}
          >
            Error: {error}
          </div>
        )}
      </div>

      <div className="wizard-step-footer">
        <div className="wizard-button-group">
          <button
            onClick={onEdit}
            className="wizard-button secondary"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: colors.border,
            }}
          >
            Edit
          </button>
          <button
            onClick={onCancel}
            className="wizard-button secondary"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: colors.border,
            }}
          >
            Cancel
          </button>
        </div>
        <button
          onClick={handleSave}
          className="wizard-button primary"
          disabled={saving}
          style={{
            backgroundColor: colors.successGreen,
            color: colors.bgPrimary,
            cursor: saving ? 'not-allowed' : 'pointer',
            opacity: saving ? 0.7 : 1,
          }}
        >
          {saving ? 'Saving...' : 'Save Criteria'}
        </button>
      </div>
    </div>
  )
}

export default Step3Review
