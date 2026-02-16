import { useState } from 'react'
import { useTheme } from '../../hooks/useTheme'
import { Step1ModeSelection } from './steps/Step1ModeSelection'
import { Step2CreateAI } from './steps/Step2CreateAI'
import { Step2CreateJSON } from './steps/Step2CreateJSON'
import { Step2CreateManual } from './steps/Step2CreateManual'
import { Step3Review } from './steps/Step3Review'
import '../../styles/criteriaWizard.css'

interface CriteriaWizardProps {
  isOpen: boolean
  onClose: () => void
  onSaveSuccess?: () => void
}

export function CriteriaWizard({
  isOpen,
  onClose,
  onSaveSuccess,
}: CriteriaWizardProps) {
  const { colors } = useTheme()
  const [step, setStep] = useState<1 | 2 | 3>(1)
  const [mode, setMode] = useState<'ai' | 'json' | 'manual' | null>(null)
  const [criteria, setCriteria] = useState<any>(null)

  // Reset on close
  const handleClose = () => {
    setStep(1)
    setMode(null)
    setCriteria(null)
    onClose()
  }

  // Handle mode selection
  const handleModeSelect = (selectedMode: 'ai' | 'json' | 'manual') => {
    setMode(selectedMode)
    setStep(2)
  }

  // Handle step 2 completion
  const handleStep2Complete = (generatedCriteria: any) => {
    setCriteria(generatedCriteria)
    setStep(3)
  }

  // Handle edit (go back to step 2)
  const handleEdit = () => {
    setStep(2)
  }

  // Handle save success
  const handleSaveSuccess = () => {
    if (onSaveSuccess) {
      onSaveSuccess()
    }
    handleClose()
  }

  if (!isOpen) {
    return null
  }

  return (
    <>
      {/* Backdrop */}
      <div
        className="wizard-backdrop"
        onClick={handleClose}
        style={{
          backgroundColor: 'rgba(0, 0, 0, 0.5)',
        }}
      />

      {/* Modal */}
      <div
        className="wizard-modal"
        style={{
          backgroundColor: colors.bgSecondary,
          borderColor: colors.border,
        }}
      >
        {/* Header */}
        <div
          className="wizard-modal-header"
          style={{
            backgroundColor: colors.bgPrimary,
            borderBottomColor: colors.border,
            color: colors.textPrimary,
          }}
        >
          <div className="wizard-title">Add New Criteria</div>
          <button
            onClick={handleClose}
            className="wizard-close-button"
            style={{
              backgroundColor: 'transparent',
              color: colors.textPrimary,
              border: 'none',
              cursor: 'pointer',
              fontSize: '20px',
              padding: '0 8px',
            }}
            title="Close wizard"
          >
            ✕
          </button>
        </div>

        {/* Progress Indicator */}
        <div
          className="wizard-progress"
          style={{
            backgroundColor: colors.bgPrimary,
            borderBottomColor: colors.border,
          }}
        >
          <div className="progress-steps">
            {[1, 2, 3].map((s) => (
              <div
                key={s}
                className={`progress-step ${s === step ? 'active' : s < step ? 'complete' : ''}`}
                style={{
                  backgroundColor: s === step ? colors.successGreen : s < step ? colors.successGreen : colors.bgSecondary,
                  color: s <= step ? colors.bgPrimary : colors.textSecondary,
                }}
              >
                {s}
              </div>
            ))}
          </div>
          <div className="progress-labels">
            <span className={step === 1 ? 'active' : ''}>Mode</span>
            <span className={step === 2 ? 'active' : ''}>Create</span>
            <span className={step === 3 ? 'active' : ''}>Review</span>
          </div>
        </div>

        {/* Content */}
        <div
          className="wizard-modal-content"
          style={{
            backgroundColor: colors.bgSecondary,
          }}
        >
          {step === 1 && (
            <Step1ModeSelection
              onSelect={handleModeSelect}
              onCancel={handleClose}
              selectedMode={mode}
            />
          )}

          {step === 2 && mode === 'ai' && (
            <Step2CreateAI
              onNext={handleStep2Complete}
              onBack={() => setStep(1)}
            />
          )}

          {step === 2 && mode === 'json' && (
            <Step2CreateJSON
              onNext={handleStep2Complete}
              onBack={() => setStep(1)}
            />
          )}

          {step === 2 && mode === 'manual' && (
            <Step2CreateManual
              onNext={handleStep2Complete}
              onBack={() => setStep(1)}
            />
          )}

          {step === 3 && criteria && (
            <Step3Review
              criteria={criteria}
              onEdit={handleEdit}
              onSaveSuccess={handleSaveSuccess}
              onCancel={handleClose}
            />
          )}
        </div>
      </div>
    </>
  )
}

export default CriteriaWizard
