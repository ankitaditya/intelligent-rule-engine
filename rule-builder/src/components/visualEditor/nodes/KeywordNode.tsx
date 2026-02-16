import { useState } from 'react'
import { Handle, Position } from 'reactflow'
import { Trash2, Edit2, Check, X } from 'lucide-react'

export function KeywordNode(props: any) {
  const { id, data, selected } = props
  const [isEditing, setIsEditing] = useState(false)
  const [editValue, setEditValue] = useState(data.value || '')

  const handleSave = () => {
    data.onUpdate?.(id, { value: editValue })
    setIsEditing(false)
  }

  const handleDelete = () => {
    data.onDelete?.(id)
  }

  return (
    <div
      className={`
        px-3 py-2 rounded-lg border-2 transition-all
        ${selected ? 'border-blue-500 bg-blue-50 shadow-lg' : 'border-green-400 bg-green-50'}
        hover:shadow-md cursor-pointer max-w-xs
      `}
    >
      <div className="flex items-center gap-2 mb-2">
        <span className="text-xs font-semibold text-green-700 bg-green-100 px-2 py-1 rounded">KEYWORD</span>
      </div>

      {isEditing ? (
        <div className="flex gap-1 mb-2">
          <input
            type="text"
            value={editValue}
            onChange={(e) => setEditValue(e.target.value)}
            className="flex-1 px-2 py-1 text-xs border border-gray-300 rounded"
            placeholder="Enter keyword"
            autoFocus
          />
          <button onClick={handleSave} className="p-1 text-green-600 hover:bg-green-100 rounded">
            <Check size={16} />
          </button>
          <button onClick={() => setIsEditing(false)} className="p-1 text-red-600 hover:bg-red-100 rounded">
            <X size={16} />
          </button>
        </div>
      ) : (
        <div className="text-xs text-gray-700 font-medium break-words mb-2 max-w-xs">{editValue || '(empty)'}</div>
      )}

      <div className="flex gap-1">
        <button
          onClick={() => setIsEditing(true)}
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
