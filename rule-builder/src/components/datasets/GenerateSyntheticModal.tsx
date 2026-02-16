import { useState, useEffect } from 'react'
import { X, Loader, AlertCircle, Search } from 'lucide-react'
import { useTheme } from '../../hooks/useTheme'
import datasetService, { type CriteriaClassOption } from '../../services/datasetService'

interface GenerateSyntheticModalProps {
  isOpen: boolean
  onClose: () => void
  datasetId: string
  onSuccess: () => void
}

const EXAMPLE_COUNTS = [5, 10, 100]

export function GenerateSyntheticModal({
  isOpen,
  onClose,
  datasetId,
  onSuccess,
}: GenerateSyntheticModalProps) {
  const { colors } = useTheme()
  const [criteriaClasses, setCriteriaClasses] = useState<CriteriaClassOption[]>([])
  const [exampleCount, setExampleCount] = useState(10)
  const [selectedClasses, setSelectedClasses] = useState<Set<string>>(new Set())
  const [description, setDescription] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingCategories, setLoadingCategories] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [progress, setProgress] = useState<string | null>(null)
  const [searchQuery, setSearchQuery] = useState('')

  useEffect(() => {
    if (isOpen) {
      loadCategories()
    }
  }, [isOpen])

  const loadCategories = async () => {
    try {
      setLoadingCategories(true)
      const classes = await datasetService.getAvailableCategories()
      setCriteriaClasses(classes)
      setSelectedClasses(new Set(classes.map(c => c.class_name)))
    } catch (err) {
      setError('Failed to load available criteria classes')
      console.error('Error loading categories:', err)
    } finally {
      setLoadingCategories(false)
    }
  }

  if (!isOpen) return null

  const handleCategoryToggle = (className: string) => {
    const newSelected = new Set(selectedClasses)
    if (newSelected.has(className)) {
      newSelected.delete(className)
    } else {
      newSelected.add(className)
    }
    setSelectedClasses(newSelected)
  }

  const handleSelectAll = () => {
    setSelectedClasses(new Set(criteriaClasses.map(c => c.class_name)))
  }

  const handleDeselectAll = () => {
    setSelectedClasses(new Set())
  }

  // Filter criteria based on search query
  const filteredClasses = criteriaClasses.filter(cat =>
    cat.class_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    cat.rule.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const handleGenerate = async () => {
    if (selectedClasses.size === 0) {
      setError('Please select at least one criteria class')
      return
    }

    try {
      setLoading(true)
      setError(null)
      setProgress('Generating synthetic data...')

      const result = await datasetService.generateSynthetic(
        datasetId,
        exampleCount,
        Array.from(selectedClasses),
        description
      )

      setProgress(`Successfully generated ${result.created_records} examples`)

      setTimeout(() => {
        onSuccess()
        handleClose()
      }, 2000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate synthetic data')
      setProgress(null)
    } finally {
      setLoading(false)
    }
  }

  const handleClose = () => {
    setExampleCount(10)
    setSelectedClasses(new Set(criteriaClasses.map(c => c.class_name)))
    setDescription('')
    setSearchQuery('')
    setError(null)
    setProgress(null)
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
            Generate Synthetic Dataset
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
        <div className="p-6 space-y-6 max-h-96 overflow-y-auto">
          {/* Example Count Selection */}
          <div>
            <label className="block text-sm font-medium mb-3" style={{ color: colors.textPrimary }}>
              Number of Examples
            </label>
            <div className="flex gap-3">
              {EXAMPLE_COUNTS.map((count) => (
                <button
                  key={count}
                  onClick={() => setExampleCount(count)}
                  className="px-4 py-2 rounded font-medium text-sm transition-colors"
                  style={{
                    backgroundColor:
                      exampleCount === count ? colors.brandRed : colors.bgTertiary,
                    color:
                      exampleCount === count ? colors.bgPrimary : colors.textSecondary,
                  }}
                >
                  {count} / class
                </button>
              ))}
            </div>
            <p className="text-xs mt-2" style={{ color: colors.textSecondary }}>
              💡 {exampleCount} × {selectedClasses.size} classes = {exampleCount * selectedClasses.size} total examples
            </p>
          </div>

          {/* Criteria Class Selection */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <label className="block text-sm font-medium" style={{ color: colors.textPrimary }}>
                Criteria Classes to Include ({selectedClasses.size} selected)
              </label>
              <div className="flex gap-2">
                <button
                  onClick={handleSelectAll}
                  className="text-xs px-2 py-1 rounded"
                  style={{
                    backgroundColor: colors.bgTertiary,
                    color: colors.textSecondary,
                  }}
                >
                  Select All
                </button>
                <button
                  onClick={handleDeselectAll}
                  className="text-xs px-2 py-1 rounded"
                  style={{
                    backgroundColor: colors.bgTertiary,
                    color: colors.textSecondary,
                  }}
                >
                  Clear All
                </button>
              </div>
            </div>
            
            {loadingCategories ? (
              <div className="flex items-center gap-2" style={{ color: colors.textSecondary }}>
                <Loader size={16} className="animate-spin" />
                Loading criteria classes...
              </div>
            ) : criteriaClasses.length === 0 ? (
              <p className="text-sm" style={{ color: colors.errorRed }}>
                No criteria classes available
              </p>
            ) : (
              <>
                {/* Search Input */}
                <div className="mb-3 relative">
                  <Search size={16} className="absolute left-3 top-2.5" style={{ color: colors.textSecondary }} />
                  <input
                    type="text"
                    placeholder="Search criteria by name or rule..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 rounded border text-sm"
                    style={{
                      backgroundColor: colors.bgSecondary,
                      borderColor: colors.border,
                      color: colors.textPrimary,
                    }}
                  />
                </div>

                {/* Criteria List */}
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {filteredClasses.length === 0 ? (
                    <p className="text-xs" style={{ color: colors.textSecondary }}>
                      No criteria match your search
                    </p>
                  ) : (
                    filteredClasses.map((crit) => (
                      <label
                        key={crit.class_name}
                        className="flex items-start gap-2 p-2 rounded cursor-pointer transition-colors"
                        style={{
                          backgroundColor: selectedClasses.has(crit.class_name)
                            ? colors.bgTertiary
                            : 'transparent',
                        }}
                      >
                        <input
                          type="checkbox"
                          checked={selectedClasses.has(crit.class_name)}
                          onChange={() => handleCategoryToggle(crit.class_name)}
                          className="rounded mt-0.5 flex-shrink-0"
                        />
                        <div className="flex-1 min-w-0">
                          <p className="text-xs font-medium" style={{ color: colors.textPrimary }}>
                            {crit.class_name}
                          </p>
                          <p className="text-xs mt-1 line-clamp-2" style={{ color: colors.textSecondary }}>
                            {crit.rule}
                          </p>
                        </div>
                      </label>
                    ))
                  )}
                </div>
              </>
            )}
          </div>

          {/* Description */}
          <div>
            <label className="block text-sm font-medium mb-2" style={{ color: colors.textPrimary }}>
              Context/Description (Optional)
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g., Focus on Q1 vendor interactions, include edge cases..."
              className="w-full px-3 py-2 rounded border text-sm"
              rows={3}
              style={{
                backgroundColor: colors.bgSecondary,
                borderColor: colors.border,
                color: colors.textPrimary,
              }}
            />
          </div>

          {/* Progress/Status */}
          {progress && (
            <div
              className="rounded-lg p-4 flex items-center gap-3 border"
              style={{
                backgroundColor: colors.bgSecondary,
                borderColor: colors.successGreen,
              }}
            >
              <Loader size={20} style={{ color: colors.successGreen }} className="animate-spin" />
              <p className="text-sm" style={{ color: colors.successGreen }}>
                {progress}
              </p>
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
            onClick={handleGenerate}
            disabled={selectedClasses.size === 0 || loading || loadingCategories}
            className="px-4 py-2 rounded text-sm font-medium transition-colors disabled:opacity-50 flex items-center gap-2"
            style={{
              backgroundColor: colors.brandRed,
              color: colors.bgPrimary,
            }}
          >
            {loading && <Loader size={16} className="animate-spin" />}
            {loading ? 'Generating...' : 'Generate'}
          </button>
        </div>
      </div>
    </div>
  )
}
