import { useState } from 'react'
import { X, Plus, Trash2, AlertCircle } from 'lucide-react'
import { useTheme } from '../../hooks/useTheme'
import type { DatasetRecord } from '../../services/datasetService'
import datasetService from '../../services/datasetService'

interface ManualEntryModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: (datasetId: string) => void
}

export function ManualEntryModal({ isOpen, onClose, onSuccess }: ManualEntryModalProps) {
  const { colors } = useTheme()
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [records, setRecords] = useState<Array<{ text: string; category?: string }>>([
    { text: '', category: '' },
  ])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!isOpen) return null

  const handleAddRow = () => {
    setRecords([...records, { text: '', category: '' }])
  }

  const handleRemoveRow = (index: number) => {
    if (records.length > 1) {
      setRecords(records.filter((_, i) => i !== index))
    }
  }

  const handleUpdateRow = (
    index: number,
    field: 'text' | 'category',
    value: string
  ) => {
    const updated = [...records]
    updated[index] = { ...updated[index], [field]: value }
    setRecords(updated)
  }

  const handleCreateDataset = async () => {
    if (!name.trim()) {
      setError('Dataset name is required')
      return
    }

    const validRecords = records
      .filter((r) => r.text.trim())
      .map((r, i) => ({
        id: `rec-${i}`,
        text: r.text.trim(),
        category: r.category?.trim() || undefined,
      }))

    if (validRecords.length === 0) {
      setError('Please add at least one record with text')
      return
    }

    try {
      setLoading(true)
      setError(null)

      const dataset = await datasetService.createDataset(
        name.trim(),
        validRecords as DatasetRecord[],
        'manual',
        description,
        validRecords.some((r) => r.category)
      )

      onSuccess(dataset.id)
      handleClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create dataset')
    } finally {
      setLoading(false)
    }
  }

  const handleClose = () => {
    setName('')
    setDescription('')
    setRecords([{ text: '', category: '' }])
    setError(null)
    onClose()
  }

  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
      onClick={handleClose}
    >
      <div
        className="bg-gray-900 rounded-lg shadow-xl max-w-4xl w-full mx-4"
        onClick={(e) => e.stopPropagation()}
        style={{ backgroundColor: colors.bgPrimary }}
      >
        {/* Header */}
        <div
          className="px-6 py-4 border-b flex items-center justify-between"
          style={{ borderBottomColor: colors.border }}
        >
          <h2 className="text-lg font-semibold" style={{ color: colors.textPrimary }}>
            Create Dataset Manually
          </h2>
          <button
            onClick={handleClose}
            className="p-1 hover:bg-gray-800 rounded"
            style={{ color: colors.textSecondary, backgroundColor: 'transparent' }}
          >
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-4">
          {/* Dataset Info */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-2" style={{ color: colors.textPrimary }}>
                Dataset Name
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Manual Test Dataset"
                className="w-full px-3 py-2 rounded border text-sm"
                style={{
                  backgroundColor: colors.bgSecondary,
                  borderColor: colors.border,
                  color: colors.textPrimary,
                }}
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-2" style={{ color: colors.textPrimary }}>
                Description (Optional)
              </label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Dataset description..."
                className="w-full px-3 py-2 rounded border text-sm"
                style={{
                  backgroundColor: colors.bgSecondary,
                  borderColor: colors.border,
                  color: colors.textPrimary,
                }}
              />
            </div>
          </div>

          {/* Records Table */}
          <div className="border rounded-lg overflow-hidden" style={{ borderColor: colors.border }}>
            <div
              className="overflow-x-auto"
              style={{ maxHeight: '400px', overflowY: 'auto' }}
            >
              <table className="w-full text-xs">
                <thead>
                  <tr style={{ backgroundColor: colors.bgTertiary }}>
                    <th
                      className="px-4 py-2 text-left font-medium"
                      style={{ color: colors.textSecondary }}
                    >
                      Email Body / Text
                    </th>
                    <th
                      className="px-4 py-2 text-left font-medium w-32"
                      style={{ color: colors.textSecondary }}
                    >
                      Category (Optional)
                    </th>
                    <th
                      className="px-4 py-2 text-center font-medium w-10"
                      style={{ color: colors.textSecondary }}
                    >
                      Action
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((record, index) => (
                    <tr
                      key={index}
                      style={{ borderBottomColor: colors.border }}
                      className="border-b"
                    >
                      <td
                        className="px-4 py-2"
                        style={{
                          backgroundColor: colors.bgSecondary,
                        }}
                      >
                        <textarea
                          value={record.text}
                          onChange={(e) =>
                            handleUpdateRow(index, 'text', e.target.value)
                          }
                          placeholder="Enter email body or text..."
                          className="w-full px-2 py-1 rounded border text-xs resize-none"
                          rows={2}
                          style={{
                            backgroundColor: colors.bgPrimary,
                            borderColor: colors.border,
                            color: colors.textPrimary,
                          }}
                        />
                      </td>
                      <td
                        className="px-4 py-2"
                        style={{
                          backgroundColor: colors.bgSecondary,
                        }}
                      >
                        <input
                          type="text"
                          value={record.category}
                          onChange={(e) =>
                            handleUpdateRow(index, 'category', e.target.value)
                          }
                          placeholder="e.g., payment_status"
                          className="w-full px-2 py-1 rounded border text-xs"
                          style={{
                            backgroundColor: colors.bgPrimary,
                            borderColor: colors.border,
                            color: colors.textPrimary,
                          }}
                        />
                      </td>
                      <td
                        className="px-4 py-2 text-center"
                        style={{
                          backgroundColor: colors.bgSecondary,
                        }}
                      >
                        <button
                          onClick={() => handleRemoveRow(index)}
                          disabled={records.length === 1}
                          className="p-1 rounded hover:bg-opacity-80 disabled:opacity-50"
                          style={{
                            color: colors.errorRed,
                          }}
                        >
                          <Trash2 size={16} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Add Row Button */}
          <button
            onClick={handleAddRow}
            className="flex items-center gap-2 px-4 py-2 rounded text-sm font-medium transition-colors"
            style={{
              backgroundColor: colors.bgTertiary,
              color: colors.textSecondary,
            }}
          >
            <Plus size={16} />
            Add Row
          </button>

          {/* Stats */}
          <div className="flex gap-4 text-xs" style={{ color: colors.textSecondary }}>
            <span>Total rows: {records.length}</span>
            <span>Valid records: {records.filter((r) => r.text.trim()).length}</span>
            <span>
              With categories:{' '}
              {records.filter((r) => r.category?.trim()).length}
            </span>
          </div>

          {/* Error */}
          {error && (
            <div
              className="rounded-lg p-4 flex items-start gap-3 border"
              style={{
                backgroundColor: colors.bgSecondary,
                borderColor: colors.errorRed,
              }}
            >
              <AlertCircle size={20} style={{ color: colors.errorRed, flexShrink: 0 }} />
              <p className="text-sm" style={{ color: colors.errorRed }}>
                {error}
              </p>
            </div>
          )}
        </div>

        {/* Footer */}
        <div
          className="px-6 py-4 border-t flex items-center justify-end gap-3"
          style={{ borderTopColor: colors.border }}
        >
          <button
            onClick={handleClose}
            className="px-4 py-2 rounded text-sm font-medium transition-colors"
            style={{
              backgroundColor: colors.bgTertiary,
              color: colors.textSecondary,
            }}
          >
            Cancel
          </button>
          <button
            onClick={handleCreateDataset}
            disabled={loading || !name.trim()}
            className="px-4 py-2 rounded text-sm font-medium transition-colors disabled:opacity-50"
            style={{
              backgroundColor: colors.brandRed,
              color: colors.bgPrimary,
            }}
          >
            {loading ? 'Creating...' : 'Create Dataset'}
          </button>
        </div>
      </div>
    </div>
  )
}
