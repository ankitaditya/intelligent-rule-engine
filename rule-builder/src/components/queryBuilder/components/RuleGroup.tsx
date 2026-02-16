import React, { useCallback } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import { RuleField } from './RuleField'
import { OperatorSelector } from './OperatorSelector'
import type { QueryGroup, QueryRule } from '../types'

interface RuleGroupProps {
  group: QueryGroup
  onChange: (group: QueryGroup) => void
  onDelete?: () => void
  depth?: number
  isRoot?: boolean
}

const MAX_DEPTH = 20

export const RuleGroup = React.memo(
  ({ group, onChange, onDelete, depth = 0, isRoot = false }: RuleGroupProps) => {
    const handleOperatorChange = useCallback(
      (newOperator: 'AND' | 'OR' | 'NOT') => {
        const updated: QueryGroup = { ...group, operator: newOperator }
        // NOT is unary — keep only the first rule
        if (newOperator === 'NOT' && updated.rules.length > 1) {
          updated.rules = [updated.rules[0]]
        }
        onChange(updated)
      },
      [group, onChange]
    )

    const handleRuleChange = useCallback(
      (index: number, newRule: QueryRule | QueryGroup) => {
        const newRules = [...group.rules]
        newRules[index] = newRule
        onChange({
          ...group,
          rules: newRules,
        })
      },
      [group, onChange]
    )

    const handleRuleDelete = useCallback(
      (index: number) => {
        const newRules = group.rules.filter((_, i) => i !== index)
        onChange({
          ...group,
          rules: newRules,
        })
      },
      [group, onChange]
    )

    const handleAddRule = useCallback(() => {
      const newRule: QueryRule = {
        type: 'keyword',
        value: '',
      }
      onChange({
        ...group,
        rules: [...group.rules, newRule],
      })
    }, [group, onChange])

    const handleAddGroup = useCallback(() => {
      if (depth >= MAX_DEPTH) {
        alert(`Maximum nesting depth (${MAX_DEPTH}) reached`)
        return
      }
      const newGroup: QueryGroup = {
        operator: 'AND',
        rules: [{ type: 'keyword', value: '' }],
      }
      onChange({
        ...group,
        rules: [...group.rules, newGroup],
      })
    }, [group, onChange, depth])

    const canAddMore = depth < MAX_DEPTH
    const isNotFull = group.operator === 'NOT' && group.rules.length >= 1

    return (
      <div className={`rule-group ${isRoot ? 'root' : ''}`} style={{ marginLeft: `${depth * 20}px` }}>
        {!isRoot && (
          <div className="group-header">
            <OperatorSelector operator={group.operator} onChange={handleOperatorChange} />
            {onDelete && (
              <button className="group-delete-btn" onClick={onDelete} aria-label="Delete group">
                <Trash2 size={16} />
              </button>
            )}
          </div>
        )}

        {isRoot && (
          <div className="group-header">
            <OperatorSelector operator={group.operator} onChange={handleOperatorChange} />
          </div>
        )}

        <div className="group-content">
          {group.rules.map((rule, index) => (
            <div key={index} className="group-rule-item">
              {isGroup(rule) ? (
                <RuleGroup
                  group={rule}
                  onChange={(newGroup) => handleRuleChange(index, newGroup)}
                  onDelete={() => handleRuleDelete(index)}
                  depth={depth + 1}
                />
              ) : (
                <RuleField
                  rule={rule}
                  onChange={(newRule) => handleRuleChange(index, newRule)}
                  onDelete={() => handleRuleDelete(index)}
                />
              )}
            </div>
          ))}
        </div>

        {!isRoot && (
          <div className="group-actions">
            {canAddMore && !isNotFull && (
              <>
                <button className="add-rule-btn" onClick={handleAddRule}>
                  <Plus size={14} /> Add Rule
                </button>
                <button className="add-group-btn" onClick={handleAddGroup}>
                  <Plus size={14} /> Add Group
                </button>
              </>
            )}
          </div>
        )}

        {isRoot && (
          <div className="group-actions root-actions">
            {!isNotFull && (
              <button className="add-rule-btn" onClick={handleAddRule}>
                <Plus size={14} /> Add Condition
              </button>
            )}
            {canAddMore && !isNotFull && (
              <button className="add-group-btn" onClick={handleAddGroup}>
                <Plus size={14} /> Add Group
              </button>
            )}
          </div>
        )}
      </div>
    )
  }
)

RuleGroup.displayName = 'RuleGroup'

function isGroup(rule: QueryRule | QueryGroup): rule is QueryGroup {
  return 'operator' in rule
}
