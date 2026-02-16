import { useState } from 'react'
import { Upload, X, AlertCircle } from 'lucide-react'
import { useTheme } from '../../hooks/useTheme'
import datasetService from '../../services/datasetService'

interface CSVImportModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: (datasetId: string) => void
}

export function CSVImportModal({ isOpen, onClose, onSuccess }: CSVImportModalProps) {
  const { colors } = useTheme()
  const [file, setFile] = useState<File | null>(null)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [warnings, setWarnings] = useState<string[]>([])

  if (!isOpen) return null

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0]
    if (!selectedFile) return

    setError(null)
    setWarnings([])

    if (!selectedFile.name.endsWith('.csv')) {
      setError('Please select a CSV file')
      return
    }

    setFile(selectedFile)
    setName(selectedFile.name.replace('.csv', ''))
  }

  const handleImport = async () => {
    if (!file) {
      setError('Please select a CSV file')
      return
    }

    if (!name.trim()) {
      setError('Please enter a dataset name')
      return
    }

    try {
      setLoading(true)
      setError(null)

      const result = await datasetService.importCSV(file, name.trim(), description)

      if (result.dataset_id) {
        setWarnings(result.warnings || [])
        if (result.validation?.is_valid || result.record_count > 0) {
          onSuccess(result.dataset_id)
        } else {
          setError('Failed to import CSV or no valid records found')
        }
      } else {
        setError(result.message || 'Import failed')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to import CSV')
    } finally {
      setLoading(false)
    }
  }

  const handleClose = () => {
    setName('')
    setDescription('')
    setError(null)
    setWarnings([])
    onClose()
  }

  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
      onClick={handleClose}
    >
      <div
        className="bg-gray-900 rounded-lg shadow-xl max-w-2xl w-full mx-4"
        onClick={(e) => e.stopPropagation()}
        style={{ backgroundColor: colors.bgPrimary }}
      >
        {/* Header */}
        <div
          className="px-6 py-4 border-b flex items-center justify-between"
          style={{ borderBottomColor: colors.border }}
        >
          <h2 className="text-lg font-semibold" style={{ color: colors.textPrimary }}>
            Import Dataset from CSV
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
        <div className="p-6 space-y-4 max-h-96 overflow-y-auto">
          {/* Name Input */}
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: colors.textPrimary }}>
              Dataset Name
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., AP Emails Q1 2024"
              className="w-full px-3 py-2 rounded border text-sm"
              style={{
                backgroundColor: colors.bgSecondary,
                borderColor: colors.border,
                color: colors.textPrimary,
              }}
            />
          </div>

          {/* Description Input */}
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: colors.textPrimary }}>
              Description (Optional)
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Dataset description..."
              className="w-full px-3 py-2 rounded border text-sm"
              rows={3}
              style={{
                backgroundColor: colors.bgSecondary,
                borderColor: colors.border,
                color: colors.textPrimary,
              }}
            />
          </div>

          {/* File Upload */}
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: colors.textPrimary }}>
              CSV File
            </label>
            <div
              className="border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors"
              style={{
                borderColor: file ? colors.successGreen : colors.border,
                backgroundColor: colors.bgSecondary,
              }}
            >
              <input
                type="file"
                accept=".csv"
                onChange={handleFileSelect}
                className="hidden"
                id="csv-upload"
              />
              <label htmlFor="csv-upload" className="cursor-pointer block">
                <Upload size={32} className="mx-auto mb-2" style={{ color: colors.textSecondary }} />
                <p className="text-sm" style={{ color: colors.textSecondary }}>
                  {file ? file.name : 'Click to select or drag CSV file'}
                </p>
              </label>
            </div>
          </div>

          {/* Warnings */}
          {warnings.length > 0 && (
            <div
              className="rounded-lg p-4 space-y-1 border"
              style={{
                backgroundColor: colors.bgSecondary,
                borderColor: colors.border,
              }}
            >
              <p className="text-sm font-medium" style={{ color: '#dcdcaa' }}>
                ⚠️ Warnings
              </p>
              {warnings.map((w, i) => (
                <p key={i} className="text-xs" style={{ color: colors.textSecondary }}>
                  • {w}
                </p>
              ))}
            </div>
          )}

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
            onClick={handleImport}
            disabled={!file || !name.trim() || loading}
            className="px-4 py-2 rounded text-sm font-medium transition-colors disabled:opacity-50"
            style={{
              backgroundColor: colors.brandRed,
              color: colors.bgPrimary,
            }}
          >
            {loading ? 'Importing...' : 'Import'}
          </button>
        </div>
      </div>
    </div>
  )
}
