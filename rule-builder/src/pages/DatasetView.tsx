import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { ChevronRight, Plus, Zap, UploadCloud, Hand, Trash2, Loader, Download, Wand2, CheckCircle } from 'lucide-react'
import { MdDataset } from "react-icons/md"
import { useTheme } from '../hooks/useTheme'
import type { Dataset } from '../services/datasetService'
import datasetService from '../services/datasetService'
import { CSVImportModal } from '../components/datasets/CSVImportModal'
import { GenerateSyntheticModal } from '../components/datasets/GenerateSyntheticModal'
import { ManualEntryModal } from '../components/datasets/ManualEntryModal'

export function DatasetView() {
  const navigate = useNavigate()
  const { colors } = useTheme()
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedRow, setSelectedRow] = useState<string | null>(null)
  const [hoveredButton, setHoveredButton] = useState<string | null>(null)
  
  // Modal states
  const [csvModalOpen, setCSVModalOpen] = useState(false)
  const [manualModalOpen, setManualModalOpen] = useState(false)
  const [syntheticModalOpen, setSyntheticModalOpen] = useState(false)
  const [syntheticDatasetId, setSyntheticDatasetId] = useState<string | null>(null)
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null)
  const [scaffoldStatus, setScaffoldStatus] = useState<Record<string, 'idle' | 'loading' | 'done' | 'error'>>({})
  const [scaffoldResults, setScaffoldResults] = useState<Record<string, string>>({})

  useEffect(() => {
    loadDatasets()
  }, [])

  const loadDatasets = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await datasetService.listDatasets()
      setDatasets(response.datasets)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load datasets'
      setError(message)
      console.error('Error loading datasets:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleScaffoldRules = useCallback(async (datasetId: string) => {
    setScaffoldStatus(prev => ({ ...prev, [datasetId]: 'loading' }))
    try {
      // Get dataset records to extract categories and sample texts
      const dataset = await datasetService.getDataset(datasetId, true)
      const records = dataset.records || []

      // Group texts by root category
      const categoryTexts: Record<string, string[]> = {}
      for (const rec of records) {
        if (rec.category && rec.text) {
          const root = rec.category.split('.')[0]
          const className = `${root}.criteria_1`
          if (!categoryTexts[className]) categoryTexts[className] = []
          categoryTexts[className].push(rec.text)
        }
      }

      const allCategories = Object.keys(categoryTexts)
      if (allCategories.length === 0) {
        setScaffoldStatus(prev => ({ ...prev, [datasetId]: 'error' }))
        setScaffoldResults(prev => ({ ...prev, [datasetId]: 'No categories found in dataset records' }))
        return
      }

      // Send ALL categories — backend creates new or updates existing
      const token = localStorage.getItem('auth_token')
      const res = await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8001'}/api/v1/ai/scaffold-rules`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          categories: allCategories.map(cls => ({
            class_name: cls,
            sample_texts: categoryTexts[cls].slice(0, 10),
          })),
        }),
      })
      const data = await res.json()

      if (data.success || data.created_count > 0) {
        setScaffoldStatus(prev => ({ ...prev, [datasetId]: 'done' }))
        setScaffoldResults(prev => ({
          ...prev,
          [datasetId]: `${data.created_count}/${allCategories.length} rules created/updated via AI` +
            (data.failed_count > 0 ? ` (${data.failed_count} failed)` : ''),
        }))
      } else {
        setScaffoldStatus(prev => ({ ...prev, [datasetId]: 'error' }))
        setScaffoldResults(prev => ({
          ...prev,
          [datasetId]: data.results?.map((r: any) => r.error).filter(Boolean).join('; ') || 'All scaffolding failed',
        }))
      }
    } catch (err) {
      setScaffoldStatus(prev => ({ ...prev, [datasetId]: 'error' }))
      setScaffoldResults(prev => ({ ...prev, [datasetId]: err instanceof Error ? err.message : 'Failed' }))
    }
  }, [])

  const handleDeleteDataset = async (datasetId: string) => {
    try {
      await datasetService.deleteDataset(datasetId)
      setDeleteConfirm(null)
      await loadDatasets()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete dataset')
    }
  }

  const handleRowClick = (id: string) => {
    setSelectedRow(id)
    setTimeout(() => navigate(`/datasets/${id}`), 200)
  }

  const handleEvaluateClick = (id: string) => {
    setSelectedRow(id)
    setTimeout(() => navigate(`/analytics?dataset=${id}`), 200)
  }

  const handleCSVImportSuccess = () => {
    setCSVModalOpen(false)
    loadDatasets()
  }

  const handleManualEntrySuccess = () => {
    setManualModalOpen(false)
    loadDatasets()
  }

  const handleSyntheticSuccess = () => {
    setSyntheticModalOpen(false)
    loadDatasets()
  }

  const openSyntheticModal = (datasetId: string) => {
    setSyntheticDatasetId(datasetId)
    setSyntheticModalOpen(true)
  }

  return (
    <div
      className="h-full w-full flex flex-col text-xs"
      style={{
        backgroundColor: colors.bgPrimary,
        color: colors.textPrimary,
      }}
    >
      {/* Tab Bar */}
      <div
        className="h-10 flex items-center px-4 text-xs border-b"
        style={{
          backgroundColor: colors.tabBg,
          borderBottomColor: colors.border,
        }}
      >
        <div
          className="flex items-center gap-2 px-3 py-2 border-b-2"
          style={{
            backgroundColor: colors.bgPrimary,
            borderBottomColor: colors.brandRed,
            color: colors.textPrimary,
          }}
        >
          <MdDataset /> datasets.json
          <button
            className="ml-2 p-1 rounded transition-colors"
            style={{
              backgroundColor: 'transparent',
              color: colors.textSecondary,
            }}
            onMouseOver={(e) => {
              (e.currentTarget as HTMLButtonElement).style.backgroundColor =
                colors.bgTertiary
            }}
            onMouseOut={(e) => {
              (e.currentTarget as HTMLButtonElement).style.backgroundColor =
                'transparent'
            }}
          >
            ✕
          </button>
        </div>
      </div>

      {/* Header with Action Buttons */}
      <div
        className="px-6 py-4 border-b"
        style={{
          backgroundColor: colors.tabBg,
          borderBottomColor: colors.border,
        }}
      >
        <div className="flex items-center justify-between mb-2">
          <div>
            <h2
              className="text-xl font-semibold"
              style={{ color: colors.textPrimary }}
            >
              Available Datasets
            </h2>
            <p className="text-xs mt-1" style={{ color: colors.textSecondary }}>
              Click on a dataset to view analytics
            </p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => datasetService.downloadCsvTemplate()}
              className="px-3 py-2 rounded text-xs font-medium flex items-center gap-2 transition-colors"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.textSecondary,
              }}
              onMouseOver={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.border
              }}
              onMouseOut={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.bgTertiary
              }}
              title="Download CSV template for importing datasets"
            >
              <Download size={14} /> Download Template
            </button>
            <button
              onClick={() => setCSVModalOpen(true)}
              className="px-3 py-2 rounded text-xs font-medium flex items-center gap-2 transition-colors"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.textSecondary,
              }}
              onMouseOver={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.border
              }}
              onMouseOut={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.bgTertiary
              }}
            >
              <UploadCloud size={14} /> Import CSV
            </button>
            <button
              onClick={() => setManualModalOpen(true)}
              className="px-3 py-2 rounded text-xs font-medium flex items-center gap-2 transition-colors"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.textSecondary,
              }}
              onMouseOver={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.border
              }}
              onMouseOut={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.bgTertiary
              }}
            >
              <Hand size={14} /> Manual Entry
            </button>
            <button
              onClick={() => setCSVModalOpen(true)}
              className="px-3 py-2 rounded text-xs font-medium flex items-center gap-2 transition-colors"
              style={{
                backgroundColor: colors.brandRed,
                color: colors.bgPrimary,
              }}
              onMouseOver={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.brandRedHover
              }}
              onMouseOut={(e) => {
                (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.brandRed
              }}
            >
              <Plus size={14} /> New Dataset
            </button>
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="flex-1 overflow-auto">
        {loading ? (
          <div
            className="flex items-center justify-center h-full"
            style={{ color: colors.textSecondary }}
          >
            <Loader size={24} className="animate-spin mr-2" /> Loading datasets...
          </div>
        ) : error ? (
          <div className="p-6" style={{ color: colors.errorRed }}>
            <p>Error: {error}</p>
            <button
              onClick={loadDatasets}
              className="mt-4 px-4 py-2 rounded text-sm"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.textSecondary,
              }}
            >
              Retry
            </button>
          </div>
        ) : datasets.length === 0 ? (
          <div
            className="flex flex-col items-center justify-center h-full"
            style={{ color: colors.textSecondary }}
          >
            <MdDataset size={48} className="mb-4 opacity-50" />
            <p className="text-sm">No datasets yet</p>
            <p className="text-xs mt-2">Create one to get started</p>
          </div>
        ) : (
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr
                className="border-b"
                style={{
                  backgroundColor: colors.tabBg,
                  borderBottomColor: colors.border,
                }}
              >
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Dataset Name
                </th>
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Source
                </th>
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Records
                </th>
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Created
                </th>
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Status
                </th>
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {datasets.map((ds) => (
                <tr
                  key={ds.id}
                  className="border-b transition-colors"
                  style={{
                    borderBottomColor: colors.border,
                    backgroundColor:
                      selectedRow === ds.id ? colors.bgTertiary : 'transparent',
                  }}
                  onMouseOver={(e) => {
                    if (selectedRow !== ds.id) {
                      (e.currentTarget as HTMLTableRowElement).style.backgroundColor =
                        colors.bgTertiary
                    }
                  }}
                  onMouseOut={(e) => {
                    if (selectedRow !== ds.id) {
                      (e.currentTarget as HTMLTableRowElement).style.backgroundColor =
                        'transparent'
                    }
                  }}
                >
                  <td
                    className="px-6 py-3 font-medium cursor-pointer"
                    onClick={() => handleRowClick(ds.id)}
                    style={{ color: colors.textPrimary }}
                  >
                    {ds.name}
                  </td>
                  <td
                    className="px-6 py-3 text-xs"
                    style={{ color: colors.textSecondary }}
                  >
                    <span
                      className="px-2 py-1 rounded"
                      style={{
                        backgroundColor: colors.bgTertiary,
                        color: colors.textSecondary,
                      }}
                    >
                      {ds.source}
                    </span>
                  </td>
                  <td className="px-6 py-3" style={{ color: colors.successGreen }}>
                    {ds.record_count}
                  </td>
                  <td className="px-6 py-3" style={{ color: colors.textSecondary }}>
                    {new Date(ds.created).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-3">
                    <span
                      className="px-3 py-1 rounded text-xs font-medium transition-colors"
                      style={{
                        backgroundColor:
                          ds.status === 'active'
                            ? colors.successGreen
                            : colors.bgTertiary,
                        color:
                          ds.status === 'active'
                            ? colors.bgPrimary
                            : colors.textPrimary,
                      }}
                    >
                      {ds.status}
                    </span>
                  </td>
                  <td className="px-6 py-3 flex gap-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        openSyntheticModal(ds.id)
                      }}
                      className="flex items-center gap-1 cursor-pointer transition-colors text-xs px-2 py-1 rounded"
                      style={{
                        backgroundColor: colors.bgTertiary,
                        color: colors.textSecondary,
                      }}
                      onMouseOver={(e) => {
                        (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.border
                      }}
                      onMouseOut={(e) => {
                        (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.bgTertiary
                      }}
                    >
                      <Zap size={12} /> Generate
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        handleScaffoldRules(ds.id)
                      }}
                      disabled={scaffoldStatus[ds.id] === 'loading'}
                      title={scaffoldResults[ds.id] || 'Create default rules for categories missing in this dataset'}
                      className="flex items-center gap-1 cursor-pointer transition-colors text-xs px-2 py-1 rounded"
                      style={{
                        backgroundColor: scaffoldStatus[ds.id] === 'done'
                          ? (colors.successGreen) + '20'
                          : colors.bgTertiary,
                        color: scaffoldStatus[ds.id] === 'done'
                          ? colors.successGreen
                          : scaffoldStatus[ds.id] === 'error'
                          ? colors.errorRed
                          : colors.textSecondary,
                        opacity: scaffoldStatus[ds.id] === 'loading' ? 0.6 : 1,
                      }}
                      onMouseOver={(e) => {
                        if (scaffoldStatus[ds.id] !== 'loading')
                          (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.border
                      }}
                      onMouseOut={(e) => {
                        (e.currentTarget as HTMLButtonElement).style.backgroundColor =
                          scaffoldStatus[ds.id] === 'done' ? (colors.successGreen) + '20' : colors.bgTertiary
                      }}
                    >
                      {scaffoldStatus[ds.id] === 'loading' ? <Loader size={12} className="animate-spin" />
                        : scaffoldStatus[ds.id] === 'done' ? <CheckCircle size={12} />
                        : <Wand2 size={12} />}
                      {scaffoldStatus[ds.id] === 'loading' ? 'Scaffolding...'
                        : scaffoldStatus[ds.id] === 'done' ? 'Scaffolded'
                        : 'Scaffold Rules'}
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        datasetService.downloadDatasetAsCsv(ds.id, ds.name).catch(err =>
                          setError(err instanceof Error ? err.message : 'Download failed')
                        )
                      }}
                      className="flex items-center gap-1 cursor-pointer transition-colors text-xs px-2 py-1 rounded"
                      style={{
                        backgroundColor: colors.bgTertiary,
                        color: colors.textSecondary,
                      }}
                      onMouseOver={(e) => {
                        (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.border
                      }}
                      onMouseOut={(e) => {
                        (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.bgTertiary
                      }}
                      title="Download dataset as CSV"
                    >
                      <Download size={12} /> Download
                    </button>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        setDeleteConfirm(ds.id)
                      }}
                      className="flex items-center gap-1 cursor-pointer transition-colors text-xs px-2 py-1"
                      style={{
                        backgroundColor: colors.bgTertiary,
                        color: colors.errorRed,
                      }}
                      onMouseOver={(e) => {
                        (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.border
                      }}
                      onMouseOut={(e) => {
                        (e.currentTarget as HTMLButtonElement).style.backgroundColor = colors.bgTertiary
                      }}
                    >
                      <Trash2 size={12} />
                    </button>
                    <button
                      className="flex items-center gap-1 cursor-pointer transition-colors text-xs px-2 py-1"
                      style={{
                        color:
                          hoveredButton === ds.id
                            ? colors.brandRedHover
                            : colors.brandRed,
                      }}
                      onClick={()=>handleEvaluateClick(ds.id)}
                      onMouseOver={() => setHoveredButton(ds.id)}
                      onMouseOut={() => setHoveredButton(null)}
                    >
                      Evaluate <ChevronRight size={14} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Status Bar */}
      <div
        className="h-6 px-4 flex items-center border-t text-xs justify-between"
        style={{
          backgroundColor: colors.tabBg,
          borderTopColor: colors.border,
          color: colors.textSecondary,
        }}
      >
        <span>
          Showing {datasets.length} datasets ({datasets.filter((d) => d.status === 'active').length} active)
        </span>
        {deleteConfirm && (
          <div className="flex gap-2 items-center" style={{ color: colors.errorRed }}>
            <span className="text-xs">Delete this dataset?</span>
            <button
              onClick={() => {
                handleDeleteDataset(deleteConfirm)
              }}
              className="px-2 py-1 rounded text-xs"
              style={{
                backgroundColor: colors.errorRed,
                color: colors.bgPrimary,
              }}
            >
              Confirm
            </button>
            <button
              onClick={() => setDeleteConfirm(null)}
              className="px-2 py-1 rounded text-xs"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.textSecondary,
              }}
            >
              Cancel
            </button>
          </div>
        )}
      </div>

      {/* Modals */}
      <CSVImportModal
        isOpen={csvModalOpen}
        onClose={() => setCSVModalOpen(false)}
        onSuccess={handleCSVImportSuccess}
      />
      <ManualEntryModal
        isOpen={manualModalOpen}
        onClose={() => setManualModalOpen(false)}
        onSuccess={handleManualEntrySuccess}
      />
      {syntheticDatasetId && (
        <GenerateSyntheticModal
          isOpen={syntheticModalOpen}
          onClose={() => setSyntheticModalOpen(false)}
          datasetId={syntheticDatasetId}
          onSuccess={handleSyntheticSuccess}
        />
      )}
    </div>
  )
}

export default DatasetView
