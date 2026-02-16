import { useState } from 'react'
import { Handle, Position } from 'reactflow'
import { Trash2, Edit2, Check, X, ChevronDown, ChevronUp } from 'lucide-react'

export function GenAINode(props: any) {
  const { id, data, selected } = props
  const [isEditing, setIsEditing] = useState(false)
  const [isExpanded, setIsExpanded] = useState(false)
  const [editData, setEditData] = useState({
    model: data.model || 'gpt-4.1',
    temperature: data.temperature ?? 0.3,
    top_p: data.top_p ?? 0.1,
    system_prompt: data.system_prompt || '',
    query: data.query || '',
  })

  const handleSave = () => {
    data.onUpdate?.(id, editData)
    setIsEditing(false)
  }

  const handleDelete = () => {
    data.onDelete?.(id)
  }

  return (
    <div
      className={`
        px-3 py-2 rounded-lg border-2 transition-all
        ${selected ? 'border-blue-500 bg-blue-50 shadow-lg' : 'border-purple-400 bg-purple-50'}
        hover:shadow-md cursor-pointer max-w-sm
      `}
    >
      <div className="flex items-center gap-2 mb-2">
        <span className="text-xs font-semibold text-purple-700 bg-purple-100 px-2 py-1 rounded">GENAI</span>
      </div>

      {!isEditing ? (
        <div className="space-y-2">
          <div className="text-xs text-gray-700 font-medium">
            <span className="font-semibold text-purple-700">{editData.model}</span>
          </div>
          <div className="text-xs text-gray-600">
            <div>Temp: {editData.temperature.toFixed(1)}</div>
            <div>Top-P: {editData.top_p.toFixed(1)}</div>
          </div>

          {isExpanded && (
            <div className="text-xs text-gray-700 bg-white bg-opacity-50 p-2 rounded border border-purple-200 max-h-48 overflow-y-auto">
              <div className="font-semibold mb-1">System:</div>
              <div className="mb-2 whitespace-pre-wrap break-words">{editData.system_prompt?.substring(0, 100)}...</div>
              <div className="font-semibold mb-1">Query:</div>
              <div className="whitespace-pre-wrap break-words">{editData.query?.substring(0, 100)}...</div>
            </div>
          )}

          <div className="flex gap-1">
            <button
              onClick={() => setIsExpanded(!isExpanded)}
              className="p-1 text-purple-600 hover:bg-purple-100 rounded text-xs"
              title="Expand"
            >
              {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            </button>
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
        </div>
      ) : (
        <div className="space-y-2 max-w-sm">
          <div className="text-xs">
            <label className="font-semibold text-gray-700">Model</label>
            <input
              type="text"
              value={editData.model}
              onChange={(e) => setEditData({ ...editData, model: e.target.value })}
              className="w-full px-2 py-1 border border-gray-300 rounded text-xs"
            />
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs">
            <div>
              <label className="font-semibold text-gray-700">Temperature</label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.1"
                value={editData.temperature}
                onChange={(e) => setEditData({ ...editData, temperature: parseFloat(e.target.value) })}
                className="w-full px-2 py-1 border border-gray-300 rounded"
              />
            </div>
            <div>
              <label className="font-semibold text-gray-700">Top-P</label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.1"
                value={editData.top_p}
                onChange={(e) => setEditData({ ...editData, top_p: parseFloat(e.target.value) })}
                className="w-full px-2 py-1 border border-gray-300 rounded"
              />
            </div>
          </div>

          <div className="text-xs">
            <label className="font-semibold text-gray-700">System Prompt</label>
            <textarea
              value={editData.system_prompt}
              onChange={(e) => setEditData({ ...editData, system_prompt: e.target.value })}
              className="w-full px-2 py-1 border border-gray-300 rounded text-xs"
              rows={2}
            />
          </div>

          <div className="text-xs">
            <label className="font-semibold text-gray-700">Query</label>
            <textarea
              value={editData.query}
              onChange={(e) => setEditData({ ...editData, query: e.target.value })}
              className="w-full px-2 py-1 border border-gray-300 rounded text-xs"
              rows={2}
            />
          </div>

          <div className="flex gap-1">
            <button onClick={handleSave} className="p-1 text-green-600 hover:bg-green-100 rounded">
              <Check size={16} />
            </button>
            <button onClick={() => setIsEditing(false)} className="p-1 text-red-600 hover:bg-red-100 rounded">
              <X size={16} />
            </button>
          </div>
        </div>
      )}

      <Handle type="target" position={Position.Top} />
      <Handle type="source" position={Position.Bottom} />
    </div>
  )
}
