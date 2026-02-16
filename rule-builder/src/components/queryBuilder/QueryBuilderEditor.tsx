import { useCallback, useEffect, useState } from 'react'
import { VSCodeButton } from '../vscodeUI'
import { RuleGroup } from './components'
import { AIAssistantPopover } from '../ai/AIAssistantPopover'
import { ruleTreeToQueryGroup, queryGroupToRuleTree, validateQueryGroup } from './utils'
import { useAppDispatch, useAppSelector } from '../../store/hooks'
import { setQueryGroup, addError, clearErrors, setSaved, setSuccessMessage } from '../../store/slices'
import { useTheme } from '../../hooks/useTheme'
import type { RuleNode, QueryGroup } from './types'
import './styles/queryBuilder.css'

interface QueryBuilderEditorProps {
  rule?: RuleNode | null
  onRuleChange?: (rule: RuleNode | null) => void
  readOnly?: boolean
}

export function QueryBuilderEditor({ rule, onRuleChange, readOnly = false }: QueryBuilderEditorProps) {
  const dispatch = useAppDispatch()
  const { colors } = useTheme()
  const queryGroup = useAppSelector((state) => state.ruleBuilder.queryGroup)
  const errors = useAppSelector((state) => state.ruleBuilder.errors)
  const successMessage = useAppSelector((state) => state.ruleBuilder.successMessage)
  const [assistantOpen, setAssistantOpen] = useState(false)

  useEffect(() => {
    if (rule) {
      const result = ruleTreeToQueryGroup(rule)
      if (result.success && result.result) {
        dispatch(setQueryGroup(result.result as QueryGroup))
        dispatch(clearErrors())
      } else {
        dispatch(addError(result.error || 'Failed to load rule'))
      }
    } else {
      dispatch(setQueryGroup({ operator: 'AND', rules: [] }))
      dispatch(clearErrors())
    }
  }, [rule, dispatch])

  const handleSave = useCallback(() => {
    if (readOnly || !queryGroup) return

    const validation = validateQueryGroup(queryGroup)
    if (!validation.success) {
      dispatch(addError(validation.error || 'Validation failed'))
      return
    }

    const result = queryGroupToRuleTree(queryGroup)
    if (!result.success) {
      dispatch(addError(result.error || 'Conversion failed'))
      return
    }

    if (onRuleChange) {
      onRuleChange(result.result as RuleNode | null)
    }

    dispatch(clearErrors())
    dispatch(setSaved(true))
    dispatch(setSuccessMessage('Rule saved successfully'))
    setTimeout(() => dispatch(setSuccessMessage(null)), 2000)
  }, [queryGroup, onRuleChange, readOnly, dispatch])

  const handleClear = useCallback(() => {
    if (readOnly) return

    dispatch(setQueryGroup({ operator: 'AND', rules: [] }))
    dispatch(clearErrors())
    dispatch(setSaved(false))

    if (onRuleChange) {
      onRuleChange(null)
    }
  }, [onRuleChange, readOnly, dispatch])

  return (
    <div 
      className="query-builder-editor"
      style={{
        backgroundColor: colors.bgPrimary,
        color: colors.textPrimary,
        borderColor: colors.border,
      }}
    >
      <div 
        className="qbe-toolbar"
        style={{
          backgroundColor: colors.bgSecondary,
          borderColor: colors.border,
          borderBottomWidth: 1,
          borderBottomStyle: 'solid',
        }}
      >
        <div className="qbe-toolbar-title" style={{ color: colors.textPrimary }}>
          Query Builder
        </div>
        <div className="qbe-toolbar-actions">
          {!readOnly && (
            <>
              <VSCodeButton
                appearance="primary"
                onClick={handleSave}
                title="Save rule"
                disabled={readOnly}
              >
                Save Rule
              </VSCodeButton>
              <VSCodeButton
                appearance="secondary"
                onClick={handleClear}
                title="Clear all rules"
                disabled={readOnly}
              >
                Clear
              </VSCodeButton>
              {/* <VSCodeButton
                appearance="secondary"
                onClick={() => setAssistantOpen(true)}
                title="Open AI assistant"
              >
                AI Assistant
              </VSCodeButton> */}
            </>
          )}
        </div>
      </div>

      {errors.length > 0 && (
        <div 
          className="qbe-errors"
          style={{
            backgroundColor: colors.bgSecondary,
            borderColor: colors.errorRed,
            borderLeftWidth: 4,
            borderLeftStyle: 'solid',
          }}
        >
          {errors.map((error, idx) => (
            <div 
              key={idx} 
              className="qbe-error-item"
              style={{
                color: colors.errorRed,
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              Error: {error}
            </div>
          ))}
        </div>
      )}

      {successMessage && (
        <div 
          className="qbe-success"
          style={{
            backgroundColor: colors.bgSecondary,
            color: colors.successGreen,
            borderRadius: '4px',
            padding: '12px 16px',
          }}
        >
          Success: {successMessage}
        </div>
      )}

      <div 
        className="qbe-content"
        style={{
          backgroundColor: colors.bgPrimary,
          color: colors.textPrimary,
          borderColor: colors.border,
        }}
      >
        {!queryGroup || queryGroup.rules.length === 0 ? (
          <div 
            className="qbe-empty"
            style={{
              color: colors.textSecondary,
              padding: '32px 16px',
              textAlign: 'center',
            }}
          >
            <p>No conditions added yet.</p>
            <p>Click "Add Condition" to start building your rule.</p>
          </div>
        ) : (
          <RuleGroup group={queryGroup} onChange={(updatedGroup) => dispatch(setQueryGroup(updatedGroup))} isRoot={true} />
        )}
      </div>

      {/* AI Assistant Popover */}
      <AIAssistantPopover
        isOpen={assistantOpen}
        onClose={() => setAssistantOpen(false)}
        context={queryGroup ? JSON.stringify(queryGroup) : undefined}
      />
    </div>
  )
}
