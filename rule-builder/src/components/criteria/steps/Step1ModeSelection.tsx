import { useTheme } from '../../../hooks/useTheme'
import '../../../styles/criteriaWizard.css'

interface Mode {
  id: 'ai' | 'json' | 'manual'
  label: string
  description: string
  recommended?: boolean
}

interface Step1ModeSelectionProps {
  onSelect: (mode: 'ai' | 'json' | 'manual') => void
  onCancel: () => void
  selectedMode?: 'ai' | 'json' | 'manual' | null
}

const modes: Mode[] = [
  {
    id: 'ai',
    label: 'AI Assistant',
    description: 'Chat with AI to build your criteria. Best for natural language definitions.',
    recommended: true,
  },
  {
    id: 'json',
    label: 'Paste JSON',
    description: 'Paste existing criteria JSON. Great for importing from backups.',
  },
  {
    id: 'manual',
    label: 'Manual (Advanced)',
    description: 'Fill out fields manually. Use this for fine-grained control.',
  },
]

export function Step1ModeSelection({
  onSelect,
  onCancel,
  selectedMode,
}: Step1ModeSelectionProps) {
  const { colors } = useTheme()

  return (
    <div className="wizard-step">
      <div className="wizard-step-header">
        <h3 style={{ color: colors.textPrimary }}>How would you like to add criteria?</h3>
        <p style={{ color: colors.textSecondary }}>
          Choose a mode that works best for you. You can always edit later.
        </p>
      </div>

      <div className="wizard-step-content">
        <div className="mode-options">
          {modes.map((mode) => (
            <div
              key={mode.id}
              className={`mode-card ${selectedMode === mode.id ? 'selected' : ''}`}
              onClick={() => onSelect(mode.id)}
              style={{
                backgroundColor: selectedMode === mode.id ? colors.bgTertiary : colors.bgSecondary,
                borderColor: selectedMode === mode.id ? colors.successGreen : colors.border,
                cursor: 'pointer',
                transition: 'all 0.2s ease',
              }}
            >
              <div className="mode-card-header">
                <label style={{ color: colors.textPrimary }}>
                  <input
                    type="radio"
                    name="mode"
                    value={mode.id}
                    checked={selectedMode === mode.id}
                    onChange={() => onSelect(mode.id)}
                    style={{ cursor: 'pointer' }}
                  />
                  <span>{mode.label}</span>
                </label>
                {mode.recommended && (
                  <span
                    className="recommended-badge"
                    style={{
                      backgroundColor: colors.successGreen,
                      color: colors.bgPrimary,
                    }}
                  >
                    Recommended
                  </span>
                )}
              </div>
              <p
                className="mode-description"
                style={{ color: colors.textSecondary }}
              >
                {mode.description}
              </p>
            </div>
          ))}
        </div>
      </div>

      <div className="wizard-step-footer">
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
        <button
          onClick={() => selectedMode && onSelect(selectedMode)}
          className="wizard-button primary"
          disabled={!selectedMode}
          style={{
            backgroundColor: selectedMode ? colors.successGreen : colors.bgTertiary,
            color: selectedMode ? colors.bgPrimary : colors.textTertiary,
            cursor: selectedMode ? 'pointer' : 'not-allowed',
            opacity: selectedMode ? 1 : 0.5,
          }}
        >
          Next
        </button>
      </div>
    </div>
  )
}

export default Step1ModeSelection
