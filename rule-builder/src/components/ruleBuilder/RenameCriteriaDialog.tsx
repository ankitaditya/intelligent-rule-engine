import { useState, useEffect } from 'react'
import { AlertCircle, Loader } from 'lucide-react'
import { useThemeContext } from '../../context/ThemeContext'
import { useNotification } from '../../hooks/useNotification'
import criteriaService from '../../services/criteriaService'

interface RenameCriteriaDialogProps {
  isOpen: boolean
  currentClassName: string
  localOnly?: boolean
  onClose: () => void
  onSuccess: (oldName: string, newName: string) => void
}

// Validate criteria class name format: category.subcategory
function isValidClassName(name: string): { valid: boolean; error?: string } {
  if (!name || !name.trim()) {
    return { valid: false, error: 'Class name cannot be empty' }
  }

  const parts = name.split('.')
  if (parts.length < 2) {
    return { valid: false, error: 'Class name must follow format: category.subcategory' }
  }

  for (const part of parts) {
    if (!part || !part.match(/^[a-z0-9_]+$/)) {
      return {
        valid: false,
        error: 'Each part must contain only lowercase letters, numbers, and underscores'
      }
    }
  }

  return { valid: true }
}

export function RenameCriteriaDialog({
  isOpen,
  currentClassName,
  localOnly,
  onClose,
  onSuccess
}: RenameCriteriaDialogProps) {
  const { colors } = useThemeContext()
  const { success, error: notifyError } = useNotification()
  
  const [newClassName, setNewClassName] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)

  // Reset state when dialog opens/closes
  useEffect(() => {
    if (isOpen) {
      setNewClassName('')
      setValidationError(null)
    }
  }, [isOpen])

  const handleValidation = (value: string) => {
    setNewClassName(value)
    
    // Don't validate while typing if field is empty
    if (!value.trim()) {
      setValidationError(null)
      return
    }

    // Don't validate if same as current
    if (value === currentClassName) {
      setValidationError('New class name must be different')
      return
    }

    const validation = isValidClassName(value)
    setValidationError(validation.error || null)
  }

  const handleRename = async () => {
    // Final validation
    if (!newClassName.trim()) {
      setValidationError('Class name cannot be empty')
      return
    }

    const validation = isValidClassName(newClassName)
    if (!validation.valid) {
      setValidationError(validation.error || null)
      return
    }

    if (newClassName === currentClassName) {
      setValidationError('New class name must be different')
      return
    }

    setIsLoading(true)
    try {
      if (!localOnly) {
        await criteriaService.renameCriteria(currentClassName, newClassName)
      }
      success(`Successfully renamed "${currentClassName}" to "${newClassName}"`)
      onSuccess(currentClassName, newClassName)
      onClose()
    } catch (err: any) {
      const errorMessage = err.response?.data?.detail || err.message || 'Failed to rename criteria'
      setValidationError(errorMessage)
      notifyError(`Rename failed: ${errorMessage}`)
    } finally {
      setIsLoading(false)
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div
        className="rounded-lg p-6 w-full max-w-md shadow-xl"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        {/* Header */}
        <h2 className="text-lg font-semibold mb-4" style={{ color: colors.textPrimary }}>
          Rename Criteria Class
        </h2>

        {/* Current name display */}
        <div className="mb-4 p-3 rounded" style={{ backgroundColor: colors.bgSecondary }}>
          <p className="text-xs" style={{ color: colors.textSecondary }}>Current name:</p>
          <p className="font-mono text-sm truncate" style={{ color: colors.textPrimary }}>
            {currentClassName}
          </p>
        </div>

        {/* Input field */}
        <div className="mb-4">
          <label className="block text-sm font-medium mb-2" style={{ color: colors.textPrimary }}>
            New Class Name
          </label>
          <input
            type="text"
            value={newClassName}
            onChange={(e) => handleValidation(e.target.value)}
            placeholder="e.g., disputes.vcc_overcharge"
            disabled={isLoading}
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: validationError ? '#ef4444' : colors.border,
            }}
            className="w-full px-3 py-2 border rounded text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
          />
        </div>

        {/* Validation error message */}
        {validationError && (
          <div className="mb-4 flex gap-2 p-3 rounded" style={{ backgroundColor: '#7f1d1d' }}>
            <AlertCircle size={16} className="flex-shrink-0 mt-0.5 text-red-400" />
            <p className="text-sm text-red-200">{validationError}</p>
          </div>
        )}

        {/* Formatting hint */}
        <div className="mb-4 p-3 rounded" style={{ backgroundColor: colors.bgSecondary }}>
          <p className="text-xs" style={{ color: colors.textSecondary }}>
            Format: <span className="font-mono">category.subcategory</span>
            <br />
            Allowed: lowercase letters, numbers, underscores
          </p>
        </div>

        {/* Action buttons */}
        <div className="flex gap-3 justify-end">
          <button
            onClick={onClose}
            disabled={isLoading}
            className="px-4 py-2 rounded text-sm font-medium transition-colors"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              opacity: isLoading ? 0.5 : 1,
              cursor: isLoading ? 'not-allowed' : 'pointer'
            }}
          >
            Cancel
          </button>
          <button
            onClick={handleRename}
            disabled={isLoading || !newClassName.trim() || validationError !== null}
            className="px-4 py-2 rounded text-sm font-medium text-white transition-colors flex items-center gap-2"
            style={{
              backgroundColor:
                isLoading || !newClassName.trim() || validationError !== null
                  ? '#666666'
                  : '#3b82f6',
              cursor: isLoading || !newClassName.trim() || validationError ? 'not-allowed' : 'pointer'
            }}
          >
            {isLoading ? (
              <>
                <Loader size={16} className="animate-spin" />
                Renaming...
              </>
            ) : (
              'Rename'
            )}
          </button>
        </div>
      </div>
    </div>
  )
}
