import { useState, useEffect } from 'react'
import { Upload, Play, Loader } from 'lucide-react'
import { useThemeContext } from '../../context/ThemeContext'
import { useNotification } from '../../hooks/useNotification'
import evaluationService from '../../services/evaluationService'
import ruleSetService from '../../services/ruleSetService'
import { MonacoEditor } from '../ui/MonacoEditor'

interface EvaluationPanelProps {
  className?: string
  versionId?: string
  onEvaluationComplete?: (result: any) => void
}

interface RuleSet {
  rule_id: string
  name: string
  class_names: string[]
  class_count: number
}

export function EvaluationPanel({
  className,
  versionId,
  onEvaluationComplete,
}: EvaluationPanelProps) {
  const { colors } = useThemeContext()
  const { success, warning, error: notifyError, loading: notifyLoading } = useNotification()
  const [inputText, setInputText] = useState('')
  const [evaluateAll, setEvaluateAll] = useState(!className)
  const [useRuleSet, setUseRuleSet] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [uploadedFileName, setUploadedFileName] = useState<string | null>(null)
  const [ruleSets, setRuleSets] = useState<RuleSet[]>([])
  const [selectedRuleSetId, setSelectedRuleSetId] = useState<string>('')
  const [rulesetsLoading, setRulesetsLoading] = useState(false)
  const [isJsonInput, setIsJsonInput] = useState(false)

  // Load rule sets on mount
  useEffect(() => {
    if (useRuleSet) {
      loadRuleSets()
    }
  }, [useRuleSet])

  const loadRuleSets = async () => {
    try {
      setRulesetsLoading(true)
      const sets = await ruleSetService.getRuleSets()
      setRuleSets(sets as any)
      if (sets.length > 0) {
        setSelectedRuleSetId(sets[0].rule_id)
      }
    } catch (err) {
      console.error('Failed to load rule sets:', err)
      notifyError('Failed to load rule sets')
    } finally {
      setRulesetsLoading(false)
    }
  }

  // Detect JSON input
  useEffect(() => {
    try {
      if (inputText.trim().startsWith('{') && inputText.trim().endsWith('}')) {
        JSON.parse(inputText)
        setIsJsonInput(true)
      } else {
        setIsJsonInput(false)
      }
    } catch {
      setIsJsonInput(false)
    }
  }, [inputText])

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    try {
      setError(null)
      const text = await evaluationService.readFileAsText(file)
      setInputText(text)
      setUploadedFileName(file.name)
      success(`Loaded file: ${file.name}`)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to read file'
      setError(message)
      notifyError(`Failed to read file: ${message}`)
    }
  }

  const handleEvaluate = async () => {
    if (!inputText.trim()) {
      setError('Please enter or upload text to evaluate')
      warning('Please enter or upload text to evaluate')
      return
    }

    if (useRuleSet && !selectedRuleSetId) {
      setError('Please select a rule set')
      warning('Please select a rule set')
      return
    }

    try {
      setLoading(true)
      setError(null)

      notifyLoading('Evaluating...')

      if (useRuleSet) {
        // Evaluate with rule set
        let result
        if (isJsonInput) {
          const jsonData = JSON.parse(inputText)
          result = await ruleSetService.evaluateWithRuleSetJson(selectedRuleSetId, jsonData)
        } else {
          result = await ruleSetService.evaluateWithRuleSet(selectedRuleSetId, inputText)
        }
        onEvaluationComplete?.(result)
      } else {
        // Original evaluation logic
        const result = await evaluationService.evaluateWithCriteria({
          text: inputText,
          class_name: evaluateAll ? undefined : className,
          version_id: evaluateAll ? undefined : versionId,
          evaluate_all: evaluateAll,
        })
        onEvaluationComplete?.(result)
      }

      success('Evaluation completed successfully')
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Evaluation failed'
      setError(message)
      notifyError(`Evaluation failed: ${message}`)
      console.error('Evaluation error:', err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col h-full" style={{ backgroundColor: colors.bgPrimary }}>
      {/* Header */}
      <div
        className="px-4 py-3 border-b text-xs uppercase tracking-wider"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgSecondary,
          color: colors.textSecondary,
        }}
      >
        Evaluation Input
      </div>

      {/* Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* File Upload Area */}
        <div
          className="border-b p-3"
          style={{
            backgroundColor: colors.bgSecondary,
            borderColor: colors.bgSecondary,
          }}
        >
          <label
            className="flex items-center gap-2 px-3 py-2 rounded cursor-pointer text-xs transition-opacity hover:opacity-80"
            style={{
              backgroundColor: colors.bgTertiary,
              color: colors.textPrimary,
            }}
          >
            <Upload size={14} />
            <span>Upload file</span>
            <input
              type="file"
              accept=".txt,.email,.eml"
              onChange={handleFileUpload}
              className="hidden"
            />
          </label>
          {uploadedFileName && (
            <div
              className="mt-2 px-2 py-1 rounded text-xs"
              style={{
                backgroundColor: colors.bgPrimary,
                color: colors.successGreen,
              }}
            >
              ✓ {uploadedFileName}
            </div>
          )}
        </div>

        {/* Text Input */}
        <div className="flex-1 relative" style={{ minHeight: '150px' }}>
          <div style={{ position: 'absolute', inset: 0 }}>
            <MonacoEditor
              value={inputText}
              onChange={(val) => setInputText(val)}
              language="plaintext"
              height="100%"
              lineNumbers={false}
              wordWrap={true}
            />
          </div>
        </div>

        {/* Stats */}
        <div
          className="px-4 py-2 border-t text-xs flex gap-4"
          style={{
            backgroundColor: colors.bgPrimary,
            borderColor: colors.bgSecondary,
            color: colors.textSecondary,
          }}
        >
          <span>Characters: {inputText.length}</span>
          <span>Words: {inputText.split(/\s+/).filter((w) => w).length}</span>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div
          className="px-4 py-2"
          style={{ backgroundColor: colors.errorRed, color: colors.bgPrimary }}
        >
          <div className="text-xs">{error}</div>
        </div>
      )}

      {/* Controls */}
      <div
        className="p-3 border-t flex gap-3 flex-wrap"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgSecondary,
        }}
      >
        {/* Evaluation Mode Toggle */}
        <div className="flex items-center gap-3 flex-wrap">
          <label className="flex items-center gap-2 cursor-pointer text-xs">
            <input
              type="radio"
              checked={!evaluateAll && !useRuleSet}
              onChange={() => {
                setEvaluateAll(false)
                setUseRuleSet(false)
              }}
              disabled={!className}
              style={{ accentColor: colors.brandRed }}
            />
            <span style={{ color: colors.textPrimary }}>Selected Class</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer text-xs">
            <input
              type="radio"
              checked={evaluateAll && !useRuleSet}
              onChange={() => {
                setEvaluateAll(true)
                setUseRuleSet(false)
              }}
              style={{ accentColor: colors.brandRed }}
            />
            <span style={{ color: colors.textPrimary }}>All Rules</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer text-xs">
            <input
              type="radio"
              checked={useRuleSet}
              onChange={() => setUseRuleSet(true)}
              style={{ accentColor: colors.brandRed }}
            />
            <span style={{ color: colors.textPrimary }}>Published Rule Set</span>
          </label>
        </div>

        {/* Rule Set Selector (show only when rule set mode is active) */}
        {useRuleSet && (
          <div className="flex items-center gap-2">
            {rulesetsLoading ? (
              <div className="text-xs" style={{ color: colors.textSecondary }}>
                Loading rule sets...
              </div>
            ) : ruleSets.length === 0 ? (
              <div className="text-xs" style={{ color: colors.errorRed }}>
                No rule sets available. Create one from the criteria tree.
              </div>
            ) : (
              <>
                <select
                  value={selectedRuleSetId}
                  onChange={(e) => setSelectedRuleSetId(e.target.value)}
                  className="px-2 py-1.5 rounded text-xs"
                  style={{
                    backgroundColor: colors.bgSecondary,
                    color: colors.textPrimary,
                    borderColor: colors.bgSecondary,
                    border: `1px solid ${colors.bgSecondary}`,
                  }}
                >
                  {ruleSets.map((rs) => (
                    <option key={rs.rule_id} value={rs.rule_id}>
                      {rs.name} ({rs.class_count} classes)
                    </option>
                  ))}
                </select>
                {isJsonInput && (
                  <div className="px-2 py-1 rounded text-xs" style={{ color: colors.successGreen }}>
                    JSON detected (will be converted to text)
                  </div>
                )}
              </>
            )}
          </div>
        )}

        <div className="flex-1" />

        {/* Evaluate Button */}
        <button
          onClick={handleEvaluate}
          disabled={
            !inputText.trim() ||
            loading ||
            (!useRuleSet && !className && !evaluateAll) ||
            (useRuleSet && !selectedRuleSetId)
          }
          className="px-4 py-2 rounded flex items-center gap-2 transition-opacity font-medium text-xs"
          style={{
            backgroundColor: colors.brandRed,
            color: colors.bgPrimary,
            opacity:
              !inputText.trim() ||
              loading ||
              (!useRuleSet && !className && !evaluateAll) ||
              (useRuleSet && !selectedRuleSetId)
                ? 0.5
                : 1,
            cursor:
              !inputText.trim() ||
              loading ||
              (!useRuleSet && !className && !evaluateAll) ||
              (useRuleSet && !selectedRuleSetId)
                ? 'not-allowed'
                : 'pointer',
          }}
        >
          {loading ? (
            <>
              <Loader size={16} className="animate-spin" />
              <span>Evaluating...</span>
            </>
          ) : (
            <>
              <Play size={16} />
              <span>Evaluate</span>
            </>
          )}
        </button>
      </div>
    </div>
  )
}

export default EvaluationPanel
