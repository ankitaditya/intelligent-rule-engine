import React, { useState } from 'react'
import { Trash2 } from 'lucide-react'
import type { QueryRule } from '../types'
import { MonacoEditor } from '../../ui/MonacoEditor'

interface RuleFieldProps {
  rule: QueryRule
  onChange: (rule: QueryRule) => void
  onDelete: () => void
}

export function RuleField({ rule, onChange, onDelete }: RuleFieldProps) {
  const [error, setError] = useState<string>('')

  const handleTypeChange = (type: 'keyword' | 'regex' | 'genai' | 'similarity') => {
    if (type === 'keyword') {
      onChange({ type: 'keyword', value: '' })
    } else if (type === 'regex') {
      onChange({ type: 'regex', value: '.*' })
    } else if (type === 'genai') {
      onChange({
        type: 'genai',
        value: {
          model: 'gpt-4.1',
          temperature: 0.3,
          top_p: 0.1,
          system_prompt: '',
          query: '',
        },
      })
    } else if (type === 'similarity') {
      onChange({
        type: 'similarity',
        value: {
          threshold: 0.70,
          reference_texts: [],
          description: '',
        },
      })
    }
    setError('')
  }

  const handleValueChange = (value: any) => {
    onChange({ ...rule, value })
    setError('')

    if (rule.type === 'regex') {
      try {
        new RegExp(value, 'i')
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Invalid regex')
      }
    }
  }

  const handleWeightChange = (weight: number) => {
    onChange({ ...rule, weight })
  }

  return (
    <div className="rule-field">
      <div className="rule-field-content">
        <select
          className="rule-type-select"
          value={rule.type}
          onChange={(e) => handleTypeChange(e.target.value as any)}
        >
          <option value="keyword">Keyword</option>
          <option value="regex">Regex</option>
          <option value="genai">GenAI</option>
          <option value="similarity">Similarity</option>
        </select>

        {rule.type === 'keyword' && (
          <input
            type="text"
            className="rule-value-input"
            placeholder="Enter keyword"
            value={rule.value || ''}
            onChange={(e) => handleValueChange(e.target.value)}
          />
        )}

        {rule.type === 'regex' && (
          <input
            type="text"
            className={`rule-value-input ${error ? 'error' : ''}`}
            placeholder="Enter regex pattern"
            value={rule.value || ''}
            onChange={(e) => handleValueChange(e.target.value)}
          />
        )}

        {rule.type === 'genai' && (
          <GenAIInput value={rule.value} onChange={handleValueChange} />
        )}

        {rule.type === 'similarity' && (
          <SimilarityInput value={rule.value} onChange={handleValueChange} />
        )}

        <div className="rule-weight-control" title={`Weight: ${rule.weight ?? 1.0}`}>
          <input
            type="range"
            className="rule-weight-slider"
            min="0.1"
            max="2.0"
            step="0.1"
            value={rule.weight ?? 1.0}
            onChange={(e) => handleWeightChange(parseFloat(e.target.value))}
          />
          <span className="rule-weight-label">{(rule.weight ?? 1.0).toFixed(1)}</span>
        </div>

        <button className="rule-delete-btn" onClick={onDelete} aria-label="Delete rule">
          <Trash2 size={16} />
        </button>
      </div>

      {error && <div className="rule-error">{error}</div>}
    </div>
  )
}

interface GenAIInputProps {
  value: any
  onChange: (value: any) => void
}

function GenAIInput({ value, onChange }: GenAIInputProps) {
  const [expanded, setExpanded] = useState(false)

  const handleModelChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onChange({ ...value, model: e.target.value })
  }

  const handleTemperatureChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onChange({ ...value, temperature: parseFloat(e.target.value) })
  }

  const handleTopPChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onChange({ ...value, top_p: parseFloat(e.target.value) })
  }

  return (
    <div className="genai-input-wrapper">
      <button
        className="genai-toggle-btn"
        onClick={() => setExpanded(!expanded)}
        type="button"
      >
        Model: {value?.model || 'gpt-4.1'}
        <span className={expanded ? '▼' : '▶'} style={{ marginLeft: '8px' }}>
        </span>
      </button>

      {expanded && (
        <div className="genai-expanded-panel">
          <div className="genai-field">
            <label>Model</label>
            <input
              type="text"
              value={value?.model || ''}
              onChange={handleModelChange}
              placeholder="gpt-4.1"
            />
          </div>

          <div className="genai-field-group">
            <div className="genai-field">
              <label>Temperature</label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.1"
                value={value?.temperature ?? 0.3}
                onChange={handleTemperatureChange}
              />
            </div>
            <div className="genai-field">
              <label>Top P</label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.1"
                value={value?.top_p ?? 0.1}
                onChange={handleTopPChange}
              />
            </div>
          </div>

          <div className="genai-field">
            <label>System Prompt</label>
            <MonacoEditor
              value={value?.system_prompt || ''}
              onChange={(val) => onChange({ ...value, system_prompt: val })}
              language="plaintext"
              height="80px"
              lineNumbers={false}
            />
          </div>

          <div className="genai-field">
            <label>Query</label>
            <MonacoEditor
              value={value?.query || ''}
              onChange={(val) => onChange({ ...value, query: val })}
              language="plaintext"
              height="80px"
              lineNumbers={false}
            />
          </div>
        </div>
      )}
    </div>
  )
}

interface SimilarityInputProps {
  value: any
  onChange: (value: any) => void
}

function SimilarityInput({ value, onChange }: SimilarityInputProps) {
  const [expanded, setExpanded] = useState(true)
  const [newRef, setNewRef] = useState('')

  const threshold = value?.threshold ?? 0.70
  const referenceTexts: string[] = value?.reference_texts || []
  const description = value?.description || ''

  const handleAddRef = () => {
    if (!newRef.trim()) return
    onChange({
      ...value,
      reference_texts: [...referenceTexts, newRef.trim()],
    })
    setNewRef('')
  }

  const handleRemoveRef = (index: number) => {
    onChange({
      ...value,
      reference_texts: referenceTexts.filter((_: string, i: number) => i !== index),
    })
  }

  return (
    <div className="genai-input-wrapper">
      <button
        className="genai-toggle-btn"
        onClick={() => setExpanded(!expanded)}
        type="button"
      >
        Similarity (threshold: {threshold})
        <span style={{ marginLeft: '8px' }}>{expanded ? '▼' : '▶'}</span>
      </button>

      {expanded && (
        <div className="genai-expanded-panel">
          <div className="genai-field">
            <label>Threshold ({threshold})</label>
            <input
              type="range"
              min="0.1"
              max="1.0"
              step="0.05"
              value={threshold}
              onChange={(e) =>
                onChange({ ...value, threshold: parseFloat(e.target.value) })
              }
              style={{ width: '100%' }}
            />
          </div>

          <div className="genai-field">
            <label>Description</label>
            <input
              type="text"
              value={description}
              onChange={(e) =>
                onChange({ ...value, description: e.target.value })
              }
              placeholder="Category description for semantic matching"
              style={{ width: '100%' }}
            />
          </div>

          <div className="genai-field">
            <label>Reference Texts ({referenceTexts.length})</label>
            <div style={{ display: 'flex', gap: '4px', marginBottom: '4px' }}>
              <input
                type="text"
                value={newRef}
                onChange={(e) => setNewRef(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleAddRef()}
                placeholder="Add example text and press Enter"
                style={{ flex: 1 }}
              />
              <button
                type="button"
                onClick={handleAddRef}
                className="add-rule-btn"
                style={{ padding: '2px 8px', fontSize: '12px' }}
              >
                Add
              </button>
            </div>
            {referenceTexts.map((text: string, idx: number) => (
              <div
                key={idx}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '4px',
                  fontSize: '11px',
                  padding: '2px 4px',
                  background: 'var(--vscode-input-background, #333)',
                  borderRadius: '3px',
                  marginBottom: '2px',
                }}
              >
                <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {text}
                </span>
                <button
                  type="button"
                  onClick={() => handleRemoveRef(idx)}
                  style={{
                    background: 'none',
                    border: 'none',
                    cursor: 'pointer',
                    color: 'var(--vscode-errorForeground, #f44)',
                    fontSize: '14px',
                    padding: '0 2px',
                  }}
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
