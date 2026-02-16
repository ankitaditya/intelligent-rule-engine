import { useState } from 'react'
import { Handle, Position } from 'reactflow'
import { Trash2, Edit2, Check, X, AlertCircle } from 'lucide-react'

export function RegexNode(props: any) {
  const { id, data, selected } = props
  const [isEditing, setIsEditing] = useState(false)
  const [editValue, setEditValue] = useState(data.value || '')
  const [regexError, setRegexError] = useState<string | null>(null)

  const validateRegex = (pattern: string): boolean => {
    try {
      new RegExp(pattern)
      setRegexError(null)
      return true
    } catch (e) {
      setRegexError(e instanceof Error ? e.message : 'Invalid regex')
      return false
    }
  }

  const handleSave = () => {
    if (validateRegex(editValue)) {
      data.onUpdate?.(id, { value: editValue })
      setIsEditing(false)
    }
  }

  const handleDelete = () => {
    data.onDelete?.(id)
  }

  return (
    <div
      className={`
        px-3 py-2 rounded-lg border-2 transition-all
        ${selected ? 'border-blue-500 bg-blue-50 shadow-lg' : 'border-orange-400 bg-orange-50'}
        hover:shadow-md cursor-pointer max-w-xs
      `}
    >
      <div className="flex items-center gap-2 mb-2">
        <span className="text-xs font-semibold text-orange-700 bg-orange-100 px-2 py-1 rounded">REGEX</span>
      </div>

      {isEditing ? (
        <div className="flex flex-col gap-1 mb-2">
          <input
            type="text"
            value={editValue}
            onChange={(e) => {
              setEditValue(e.target.value)
              validateRegex(e.target.value)
            }}
            className={`flex-1 px-2 py-1 text-xs border rounded ${regexError ? 'border-red-500 bg-red-50' : 'border-gray-300'}`}
            placeholder="Enter regex pattern"
            autoFocus
          />
          {regexError && (
            <div className="text-xs text-red-600 flex items-center gap-1">
              <AlertCircle size={12} />
              {regexError}
            </div>
          )}
          <div className="flex gap-1">
            <button
              onClick={handleSave}
              disabled={!!regexError}
              className="p-1 text-green-600 hover:bg-green-100 rounded disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Check size={16} />
            </button>
            <button onClick={() => setIsEditing(false)} className="p-1 text-red-600 hover:bg-red-100 rounded">
              <X size={16} />
            </button>
          </div>
        </div>
      ) : (
        <div className="text-xs text-gray-700 font-medium break-words mb-2 max-w-xs font-mono text-xs">
          {editValue || '(empty)'}
        </div>
      )}

      <div className="flex gap-1">
        <button
          onClick={() => {
            validateRegex(editValue)
            setIsEditing(true)
          }}
          className="p-1 text-blue-600 hover:bg-blue-100 rounded text-xs"
          title="Edit"
        >
          <Edit2 size={14} />
        </button>
        <button onClick={handleDelete} className="p-1 text-red-600 hover:bg-red-100 rounded text-xs" title="Delete">
          <Trash2 size={14} />
        </button>
      </div>

      <Handle type="target" position={Position.Top} />
      <Handle type="source" position={Position.Bottom} />
    </div>
  )
}
