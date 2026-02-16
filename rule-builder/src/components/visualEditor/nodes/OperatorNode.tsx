import { Handle, Position } from 'reactflow'
import { Trash2 } from 'lucide-react'

export function OperatorNode(props: any) {
  const { id, data, selected } = props
  const isAnd = data.operator === 'AND'

  const handleDelete = () => {
    data.onDelete?.(id)
  }

  return (
    <div
      className={`
        px-4 py-2 rounded-full border-2 transition-all font-bold
        ${selected ? 'border-blue-500 shadow-lg' : isAnd ? 'border-red-400' : 'border-blue-400'}
        ${isAnd ? 'bg-red-100 text-red-700' : 'bg-blue-100 text-blue-700'}
        hover:shadow-md cursor-pointer
        flex items-center justify-center gap-2
        min-w-[80px]
      `}
    >
      <span className="text-lg">{isAnd ? 'AND' : 'OR'}</span>
      <button
        onClick={handleDelete}
        className={`p-1 rounded hover:bg-white hover:bg-opacity-40 ${isAnd ? 'text-red-600' : 'text-blue-600'}`}
        title="Delete"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <Trash2 size={14} />
      </button>

      <Handle type="target" position={Position.Top} />
      <Handle type="source" position={Position.Left} id="left" />
      <Handle type="source" position={Position.Right} id="right" />
      <Handle type="source" position={Position.Bottom} />
    </div>
  )
}
