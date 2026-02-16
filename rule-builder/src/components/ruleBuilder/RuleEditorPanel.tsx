import { useState, useEffect, useCallback } from 'react'
import { Edit2, Save, Trash2, Loader, AlertCircle } from 'lucide-react'
import { useThemeContext } from '../../context/ThemeContext'
import { useNotification } from '../../hooks/useNotification'
import { RuleAssistantModal } from '../assistant-ui/rule-assistant-modal'
import criteriaService from '../../services/criteriaService'
import type { RuleNode } from '../../services/criteriaService'
import { QueryBuilderEditor } from '../queryBuilder'
import { MonacoEditor } from '../ui/MonacoEditor'

interface RuleEditorPanelProps {
  className?: string
  versionId?: string
  onRuleLoaded?: (rule: RuleNode) => void
}

export function RuleEditorPanel({
  className,
  versionId,
  onRuleLoaded,
}: RuleEditorPanelProps) {
  const { colors } = useThemeContext()
  const { error: notifyError } = useNotification()
  const [rule, setRule] = useState<RuleNode | null>(null)
  const [displayRule, setDisplayRule] = useState<string>('')
  const [editMode, setEditMode] = useState(false)
  const [editedRule, setEditedRule] = useState<string>('')
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [validationErrors, setValidationErrors] = useState<string[]>([])
  const [activeTab, setActiveTab] = useState<'query' | 'json' | 'ai'>('query')

  const EMPTY_RULE_TEMPLATE = '{\n  "op": "AND",\n  "left": { "keyword": "hello" },\n  "right": { "keyword": "world" }\n}'

  // Callback when the AI assistant generates a rule
  const handleRuleGenerated = useCallback((generatedRule: Record<string, unknown>) => {
    setRule(generatedRule as unknown as RuleNode)
    const ruleStr = JSON.stringify(generatedRule, null, 2)
    setDisplayRule(ruleStr)
    setEditedRule(ruleStr)
    setActiveTab('json')
    setEditMode(true)
  }, [])

  // Whether we have a selected criteria (even if rule is empty/new)
  const hasSelection = Boolean(className && versionId)

  // Fetch rule when className or versionId changes
  useEffect(() => {
    if (!className || !versionId) {
      setRule(null)
      setDisplayRule('')
      setEditedRule('')
      setEditMode(false)
      return
    }

    const fetchRule = async () => {
      try {
        setLoading(true)
        setError(null)
        setValidationErrors([])
        const ruleData = await criteriaService.fetchRuleForVersion(className, versionId)
        if (ruleData.rule) {
          setRule(ruleData.rule)
          setDisplayRule(JSON.stringify(ruleData.rule, null, 2))
          setEditedRule(JSON.stringify(ruleData.rule, null, 2))
          onRuleLoaded?.(ruleData.rule)
        } else {
          // Version exists but has no rule yet — start in edit mode
          setRule(null)
          setDisplayRule('')
          setEditedRule(EMPTY_RULE_TEMPLATE)
          setEditMode(true)
          setActiveTab('json')
        }
      } catch {
        // New criteria or no rule yet — allow creating one
        setRule(null)
        setDisplayRule('')
        setEditedRule(EMPTY_RULE_TEMPLATE)
        setError(null)
        setEditMode(true)
        setActiveTab('json')
      } finally {
        setLoading(false)
      }
    }

    fetchRule()
  }, [className, versionId, onRuleLoaded])

  const handleEditToggle = () => {
    if (editMode) {
      // Cancel edit — revert to original or template
      setEditedRule(displayRule || EMPTY_RULE_TEMPLATE)
      setEditMode(false)
    } else {
      // Enter edit mode
      if (!editedRule) {
        setEditedRule(displayRule || EMPTY_RULE_TEMPLATE)
      }
      setEditMode(true)
      setValidationErrors([])
    }
  }

  const handleSave = async () => {
    if (!className) return

    try {
      setSaving(true)
      setError(null)
      setValidationErrors([])

      // Parse edited rule
      let parsedRule: RuleNode
      try {
        parsedRule = JSON.parse(editedRule)
      } catch (e) {
        setValidationErrors(['Invalid JSON format'])
        notifyError('Invalid JSON format')
        return
      }

      // Preview to validate
      const preview = await criteriaService.previewRule(className, {
        rule: parsedRule,
      })

      if (!preview.valid) {
        setValidationErrors(preview.errors)
        notifyError(`Validation failed: ${preview.errors.join(', ')}`)
        return
      }

      // Save the criteria
      await criteriaService.createCriteria(className, {
        rule: parsedRule,
        description: `Updated criteria for ${className}`,
        created_by: 'ui-user',
      })

      setRule(parsedRule)
      setDisplayRule(editedRule)
      setEditMode(false)
      setValidationErrors([])
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to save rule'
      setError(message)
      notifyError(`Failed to save rule: ${message}`)
      console.error('Error saving rule:', err)
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!className || !confirm(`Delete all criteria for ${className}?`)) return

    try {
      setSaving(true)
      setError(null)
      await criteriaService.deleteCriteria(className)
      setRule(null)
      setDisplayRule('')
      setEditedRule('')
      setEditMode(false)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to delete rule'
      setError(message)
      notifyError(`Failed to delete rule: ${message}`)
      console.error('Error deleting rule:', err)
    } finally {
      setSaving(false)
    }
  }

  const formatJson = (json: string) => {
    try {
      const parsed = JSON.parse(json)
      setEditedRule(JSON.stringify(parsed, null, 2))
    } catch {
      // Keep current value if invalid
    }
  }

  return (
    <div className="flex flex-col h-full" style={{ backgroundColor: colors.bgPrimary }}>
      {/* Tabs */}
      <div
        className="flex border-b"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgTertiary,
        }}
      >
        <button
          onClick={() => setActiveTab('query')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'query'
              ? 'border-blue-500 text-blue-600'
              : 'border-transparent text-gray-600 hover:text-gray-900'
          }`}
        >
          Query Builder
        </button>
        <button
          onClick={() => setActiveTab('json')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'json'
              ? 'border-blue-500 text-blue-600'
              : 'border-transparent text-gray-600 hover:text-gray-900'
          }`}
        >
          JSON Editor
        </button>
        {/* <button
          onClick={() => setActiveTab('ai')}
          className={`px-4 py-2 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'ai'
              ? 'border-blue-500 text-blue-600'
              : 'border-transparent text-gray-600 hover:text-gray-900'
          }`}
        >
          AI Assistant
        </button> */}
      </div>

      {/* Header */}
      <div
        className="px-4 py-3 border-b text-xs uppercase tracking-wider flex items-center justify-between"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgTertiary,
          color: colors.textSecondary,
        }}
      >
        <span>
          Rule {activeTab === 'query' ? 'Query Builder' : 'JSON'} {className && `(${className})`}
        </span>
        {activeTab === 'json' && (
          <div className="flex gap-2">
            <button
              onClick={handleEditToggle}
              disabled={!hasSelection || loading || saving}
              className="px-2 py-1 rounded text-xs flex items-center gap-1 transition-opacity"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
                opacity: !hasSelection || loading || saving ? 0.5 : 1,
                cursor: !hasSelection || loading || saving ? 'not-allowed' : 'pointer',
              }}
              title={editMode ? 'Cancel' : 'Edit'}
            >
              <Edit2 size={12} />
              {editMode ? 'Cancel' : 'Edit'}
            </button>
            {editMode && (
              <button
                onClick={handleSave}
                disabled={saving}
                className="px-2 py-1 rounded text-xs flex items-center gap-1 transition-opacity"
                style={{
                  backgroundColor: colors.successGreen,
                  color: colors.bgPrimary,
                  opacity: saving ? 0.5 : 1,
                  cursor: saving ? 'not-allowed' : 'pointer',
                }}
                title="Save changes"
              >
                <Save size={12} />
                {saving ? 'Saving...' : 'Save'}
              </button>
            )}
            <button
              onClick={handleDelete}
              disabled={!rule || loading || saving}
              className="px-2 py-1 rounded text-xs flex items-center gap-1 transition-opacity"
              style={{
                backgroundColor: colors.errorRed,
                color: colors.bgPrimary,
                opacity: !rule || loading || saving ? 0.5 : 1,
                cursor: !rule || loading || saving ? 'not-allowed' : 'pointer',
              }}
              title="Delete criteria"
            >
              <Trash2 size={12} />
              Delete
            </button>
          </div>
        )}
      </div>

      {/* Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {loading ? (
          <div
            className="flex items-center justify-center h-full"
            style={{ color: colors.textSecondary }}
          >
            <Loader size={20} className="animate-spin" />
          </div>
        ) : !hasSelection ? (
          <div className="p-4" style={{ color: colors.textSecondary }}>
            <div className="text-xs">Select a criteria version to view the rule</div>
          </div>
        ) : activeTab === 'query' ? (
          rule ? (
          // Query Builder Tab
          <QueryBuilderEditor
            rule={rule}
            onRuleChange={async (newRule) => {
              if (!className) return
              try {
                setSaving(true)
                setError(null)
                setValidationErrors([])

                // Preview to validate
                const preview = await criteriaService.previewRule(className, {
                  rule: newRule || {},
                })

                if (!preview.valid) {
                  setValidationErrors(preview.errors)
                  notifyError(`Validation failed: ${preview.errors.join(', ')}`)
                  return
                }

                // Save the criteria
                await criteriaService.createCriteria(className, {
                  rule: newRule || {},
                  description: `Updated criteria for ${className}`,
                  created_by: 'ui-user',
                })

                setRule(newRule)
                setDisplayRule(JSON.stringify(newRule, null, 2))
                setEditedRule(JSON.stringify(newRule, null, 2))
                setValidationErrors([])
              } catch (err) {
                const message = err instanceof Error ? err.message : 'Failed to save rule'
                setError(message)
                notifyError(`Failed to save rule: ${message}`)
              } finally {
                setSaving(false)
              }
            }}
          />
          ) : (
            <div className="p-4" style={{ color: colors.textSecondary }}>
              <div className="text-xs">No rule defined yet. Switch to JSON tab to create one.</div>
            </div>
          )
        ) : activeTab === 'ai' ? (
          // AI Assistant Tab
          // <RuleAssistantPanel
          //   className={className}
          //   versionId={versionId}
          //   onRuleSelect={async (newRule) => {
          //     if (!className) return
          //     try {
          //       setSaving(true)
          //       setError(null)
          //       setValidationErrors([])

          //       // Preview to validate
          //       const preview = await criteriaService.previewRule(className, {
          //         rule: newRule || {},
          //       })

          //       if (!preview.valid) {
          //         setValidationErrors(preview.errors)
          //         notifyError(`Validation failed: ${preview.errors.join(', ')}`)
          //         return
          //       }

          //       // Save the criteria
          //       await criteriaService.createCriteria(className, {
          //         rule: newRule || {},
          //         description: `Updated criteria for ${className}`,
          //         created_by: 'ui-user',
          //       })

          //       setRule(newRule)
          //       setDisplayRule(JSON.stringify(newRule, null, 2))
          //       setEditedRule(JSON.stringify(newRule, null, 2))
          //       setValidationErrors([])
          //     } catch (err) {
          //       const message = err instanceof Error ? err.message : 'Failed to save rule'
          //       setError(message)
          //       notifyError(`Failed to save rule: ${message}`)
          //     } finally {
          //       setSaving(false)
          //     }
          //   }}
          // />
          <></>
        ) : (
          // JSON Editor Tab
          <>
            {/* Error display */}
            {error && (
              <div
                className="px-4 py-2 flex gap-2 items-start"
                style={{ backgroundColor: colors.errorRed, color: colors.bgPrimary }}
              >
                <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
                <div className="text-xs">{error}</div>
              </div>
            )}

            {/* Validation errors */}
            {validationErrors.length > 0 && (
              <div
                className="px-4 py-2 flex gap-2 items-start"
                style={{ backgroundColor: colors.warningOrange, color: colors.bgPrimary }}
              >
                <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
                <div className="text-xs space-y-1">
                  {validationErrors.map((err, i) => (
                    <div key={i}>{err}</div>
                  ))}
                </div>
              </div>
            )}

            {/* JSON Editor/Viewer */}
            {editMode ? (
              <div className="flex-1 relative" style={{ minHeight: '200px' }}>
                <div style={{ position: 'absolute', inset: 0 }}>
                  <MonacoEditor
                    value={editedRule}
                    onChange={(val) => setEditedRule(val)}
                    language="json"
                    height="100%"
                    lineNumbers={true}
                    wordWrap={true}
                  />
                </div>
              </div>
            ) : (
              <pre
                className="flex-1 p-4 overflow-auto font-mono text-xs"
                style={{
                  backgroundColor: colors.bgSecondary,
                  color: colors.textPrimary,
                  whiteSpace: 'pre-wrap',
                  wordWrap: 'break-word',
                }}
              >
                <code>{displayRule}</code>
              </pre>
            )}

            {/* Format buttons */}
            {editMode && (
              <div
                className="px-4 py-2 flex gap-2 border-t"
                style={{
                  backgroundColor: colors.bgPrimary,
                  borderColor: colors.bgTertiary,
                }}
              >
                <button
                  onClick={() => formatJson(editedRule)}
                  className="px-2 py-1 rounded text-xs"
                  style={{
                    backgroundColor: colors.bgSecondary,
                    color: colors.textPrimary,
                  }}
                >
                  Format JSON
                </button>
              </div>
            )}
          </>
        )}

        {/* Rule Assistant Modal (floating AI chat) */}
        <RuleAssistantModal
          className={className}
          versionId={versionId}
          currentRule={displayRule}
          onRuleGenerated={handleRuleGenerated}
        />
      </div>
    </div>
  )
}

export default RuleEditorPanel
