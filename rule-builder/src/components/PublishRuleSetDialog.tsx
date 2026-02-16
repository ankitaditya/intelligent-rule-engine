import { useState } from 'react'
import { X, Loader } from 'lucide-react'
import { useThemeContext } from '../context/ThemeContext'
import { useNotification } from '../hooks/useNotification'
import ruleSetService from '../services/ruleSetService'

interface PublishRuleSetDialogProps {
  isOpen: boolean
  onClose: () => void
  selectedClasses: string[]
  onPublishSuccess?: (ruleId: string) => void
}

export function PublishRuleSetDialog({
  isOpen,
  onClose,
  selectedClasses,
  onPublishSuccess,
}: PublishRuleSetDialogProps) {
  const { colors } = useThemeContext()
  const { success, error: notifyError, loading: notifyLoading } = useNotification()

  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [publishedRuleId, setPublishedRuleId] = useState<string | null>(null)

  if (!isOpen) return null

  const handlePublish = async () => {
    // Validation
    if (!name.trim()) {
      setError('Rule set name is required')
      notifyError('Please enter a rule set name')
      return
    }

    if (selectedClasses.length === 0) {
      setError('At least one class must be selected')
      notifyError('Please select at least one class')
      return
    }

    try {
      setLoading(true)
      setError(null)
      notifyLoading('Publishing rule set...')

      const response = await ruleSetService.publishRuleSet({
        name: name.trim(),
        class_names: selectedClasses,
        description: description.trim() || undefined,
      })

      setPublishedRuleId(response.rule_id)
      success(`Rule set published: ${response.rule_id}`)
      onPublishSuccess?.(response.rule_id)

      // Reset form after successful publish
      setTimeout(() => {
        setName('')
        setDescription('')
        onClose()
      }, 2000)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to publish rule set'
      setError(message)
      notifyError(`Failed to publish: ${message}`)
    } finally {
      setLoading(false)
    }
  }

  const handleCopyRuleId = () => {
    if (publishedRuleId) {
      navigator.clipboard.writeText(publishedRuleId)
      success('Rule ID copied to clipboard')
    }
  }

  // Success state
  if (publishedRuleId) {
    return (
      <div
        className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
        style={{ backgroundColor: 'rgba(0, 0, 0, 0.5)' }}
      >
        <div
          className="rounded-lg shadow-lg max-w-md w-full mx-4"
          style={{ backgroundColor: colors.bgPrimary, borderColor: colors.bgTertiary }}
        >
          {/* Header */}
          <div
            className="px-6 py-4 border-b flex items-center justify-between"
            style={{
              backgroundColor: colors.bgSecondary,
              borderColor: colors.bgTertiary,
            }}
          >
            <h2 className="text-lg font-semibold" style={{ color: colors.textPrimary }}>
              ✓ Rule Set Published
            </h2>
            <button
              onClick={onClose}
              className="text-lg hover:opacity-70"
              style={{ color: colors.textSecondary }}
            >
              <X size={20} />
            </button>
          </div>

          {/* Content */}
          <div className="p-6 space-y-4">
            <div>
              <p className="text-xs mb-2" style={{ color: colors.textSecondary }}>
                Rule ID:
              </p>
              <div
                className="p-3 rounded font-mono text-xs break-all flex items-center justify-between gap-2"
                style={{ backgroundColor: colors.bgTertiary, color: colors.textPrimary }}
              >
                <span>{publishedRuleId}</span>
                <button
                  onClick={handleCopyRuleId}
                  className="px-2 py-1 rounded hover:opacity-70 text-xs"
                  style={{ backgroundColor: colors.brandRed, color: colors.bgPrimary }}
                >
                  Copy
                </button>
              </div>
            </div>

            <div>
              <p className="text-xs mb-2" style={{ color: colors.textSecondary }}>
                Classes Included:
              </p>
              <div
                className="p-3 rounded max-h-32 overflow-y-auto"
                style={{ backgroundColor: colors.bgTertiary }}
              >
                {selectedClasses.map((className, index) => (
                  <div
                    key={index}
                    className="text-xs py-1"
                    style={{ color: colors.textPrimary }}
                  >
                    • {className}
                  </div>
                ))}
              </div>
            </div>

            <p className="text-xs" style={{ color: colors.textSecondary }}>
              Use this Rule ID to evaluate text/JSON against all selected classes.
            </p>
          </div>

          {/* Footer */}
          <div
            className="px-6 py-4 border-t flex gap-3 justify-end"
            style={{
              backgroundColor: colors.bgPrimary,
              borderColor: colors.bgTertiary,
            }}
          >
            <button
              onClick={onClose}
              className="px-4 py-2 rounded text-xs font-medium"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
              }}
            >
              Close
            </button>
          </div>
        </div>
      </div>
    )
  }

  // Input state
  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
      style={{ backgroundColor: 'rgba(0, 0, 0, 0.5)' }}
    >
      <div
        className="rounded-lg shadow-lg max-w-md w-full mx-4"
        style={{ backgroundColor: colors.bgPrimary, borderColor: colors.bgTertiary }}
      >
        {/* Header */}
        <div
          className="px-6 py-4 border-b flex items-center justify-between"
          style={{
            backgroundColor: colors.bgSecondary,
            borderColor: colors.bgTertiary,
          }}
        >
          <h2 className="text-lg font-semibold" style={{ color: colors.textPrimary }}>
            Publish Rule Set
          </h2>
          <button
            onClick={onClose}
            disabled={loading}
            className="text-lg hover:opacity-70 disabled:opacity-50"
            style={{ color: colors.textSecondary }}
          >
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-4">
          {/* Name Input */}
          <div>
            <label className="text-xs font-medium block mb-2" style={{ color: colors.textPrimary }}>
              Rule Set Name *
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => {
                setName(e.target.value)
                setError(null)
              }}
              placeholder="e.g., VCC & Payment Checks"
              disabled={loading}
              className="w-full px-3 py-2 rounded text-xs focus:outline-none disabled:opacity-50"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
                borderColor: error ? '#ff4444' : colors.bgTertiary,
                border: `1px solid ${error ? '#ff4444' : colors.bgTertiary}`,
              }}
            />
          </div>

          {/* Description Input */}
          <div>
            <label
              className="text-xs font-medium block mb-2"
              style={{ color: colors.textPrimary }}
            >
              Description (Optional)
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="What is this rule set for?"
              disabled={loading}
              rows={2}
              className="w-full px-3 py-2 rounded text-xs focus:outline-none resize-none disabled:opacity-50"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
                borderColor: colors.bgTertiary,
                border: `1px solid ${colors.bgTertiary}`,
              }}
            />
          </div>

          {/* Selected Classes */}
          <div>
            <label className="text-xs font-medium block mb-2" style={{ color: colors.textPrimary }}>
              Selected Classes ({selectedClasses.length})
            </label>
            <div
              className="p-3 rounded max-h-32 overflow-y-auto border"
              style={{
                backgroundColor: colors.bgSecondary,
                borderColor: colors.bgTertiary,
              }}
            >
              {selectedClasses.length === 0 ? (
                <div className="text-xs" style={{ color: colors.textSecondary }}>
                  No classes selected
                </div>
              ) : (
                selectedClasses.map((className, index) => (
                  <div
                    key={index}
                    className="text-xs py-1"
                    style={{ color: colors.textPrimary }}
                  >
                    • {className}
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Error Display */}
          {error && (
            <div
              className="p-3 rounded text-xs"
              style={{ backgroundColor: colors.errorRed, color: colors.bgPrimary }}
            >
              {error}
            </div>
          )}
        </div>

        {/* Footer */}
        <div
          className="px-6 py-4 border-t flex gap-3 justify-end"
          style={{
            backgroundColor: colors.bgPrimary,
            borderColor: colors.bgTertiary,
          }}
        >
          <button
            onClick={onClose}
            disabled={loading}
            className="px-4 py-2 rounded text-xs font-medium disabled:opacity-50"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
            }}
          >
            Cancel
          </button>
          <button
            onClick={handlePublish}
            disabled={loading || selectedClasses.length === 0}
            className="px-4 py-2 rounded text-xs font-medium flex items-center gap-2 disabled:opacity-50"
            style={{
              backgroundColor: colors.brandRed,
              color: colors.bgPrimary,
            }}
          >
            {loading ? (
              <>
                <Loader size={14} className="animate-spin" />
                Publishing...
              </>
            ) : (
              'Publish'
            )}
          </button>
        </div>
      </div>
    </div>
  )
}

export default PublishRuleSetDialog
