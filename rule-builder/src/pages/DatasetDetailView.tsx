import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Loader, Trash2, Edit2, Download, CheckCircle, XCircle } from 'lucide-react'
import { useTheme } from '../hooks/useTheme'
import datasetService from '../services/datasetService'
import metricsService from '../services/metricsService'
import type { Dataset, DatasetRecord } from '../services/datasetService'
import type { RecordResult } from '../services/metricsService'

export function DatasetDetailView() {
  const { datasetId } = useParams<{ datasetId: string }>()
  const navigate = useNavigate()
  const { colors } = useTheme()
  const [dataset, setDataset] = useState<Dataset | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editText, setEditText] = useState('')
  const [editCategory, setEditCategory] = useState('')
  const [searchText, setSearchText] = useState('')
  const [recordResults, setRecordResults] = useState<Map<number, RecordResult>>(new Map())
  const [expandedRows, setExpandedRows] = useState<Set<string>>(new Set())

  useEffect(() => {
    loadDataset()
  }, [datasetId])

  // Load cached evaluation results
  useEffect(() => {
    if (datasetId) {
      metricsService.getEvaluationStatus(datasetId).then((status: any) => {
        if (status?.metrics?.record_results) {
          const map = new Map<number, RecordResult>()
          for (const rr of status.metrics.record_results) {
            map.set(rr.index, rr)
          }
          setRecordResults(map)
        }
      }).catch(() => { /* ignore — no cached results */ })
    }
  }, [datasetId])

  const loadDataset = async () => {
    if (!datasetId) return
    try {
      setLoading(true)
      setError(null)
      const ds = await datasetService.getDataset(datasetId, true)
      setDataset(ds)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load dataset'
      setError(message)
      console.error('Failed to load dataset:', err)
    } finally {
      setLoading(false)
    }
  }

  const handleEditRecord = (record: DatasetRecord) => {
    setEditingId(record.id)
    setEditText(record.text)
    setEditCategory(record.category || '')
  }

  const handleSaveEdit = async () => {
    if (!dataset || !editingId) return

    try {
      const updatedRecords = dataset.records?.map(r =>
        r.id === editingId ? { ...r, text: editText, category: editCategory } : r
      )

      const updated = await datasetService.updateDataset(datasetId || '', {
        ...dataset,
        records: updatedRecords,
      })

      setDataset(updated)
      setEditingId(null)
    } catch (err) {
      console.error('Failed to save record:', err)
    }
  }

  const handleDeleteRecord = async (recordId: string) => {
    if (!dataset) return

    const updatedRecords = dataset.records?.filter(r => r.id !== recordId)
    try {
      const updated = await datasetService.updateDataset(datasetId || '', {
        ...dataset,
        records: updatedRecords,
        record_count: (updatedRecords?.length || 0),
      })
      setDataset(updated)
    } catch (err) {
      console.error('Failed to delete record:', err)
    }
  }

  const filteredRecords = dataset?.records?.filter(r =>
    r.text.toLowerCase().includes(searchText.toLowerCase()) ||
    (r.category && r.category.toLowerCase().includes(searchText.toLowerCase()))
  ) || []

  if (loading) {
    return (
      <div
        className="h-full w-full flex items-center justify-center"
        style={{ backgroundColor: colors.bgPrimary, color: colors.textSecondary }}
      >
        <Loader size={24} className="animate-spin mr-2" /> Loading dataset...
      </div>
    )
  }

  if (error || !dataset) {
    return (
      <div
        className="h-full w-full flex flex-col items-center justify-center p-6"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        <p style={{ color: colors.errorRed }}>Error: {error || 'Dataset not found'}</p>
        <button
          onClick={() => navigate('/datasets')}
          className="mt-4 px-4 py-2 rounded text-sm flex items-center gap-2"
          style={{
            backgroundColor: colors.bgTertiary,
            color: colors.textSecondary,
          }}
        >
          <ArrowLeft size={14} /> Back to Datasets
        </button>
      </div>
    )
  }

  return (
    <div
      className="h-full w-full flex flex-col text-xs"
      style={{
        backgroundColor: colors.bgPrimary,
        color: colors.textPrimary,
      }}
    >
      {/* Header */}
      <div
        className="px-6 py-4 border-b flex items-center justify-between"
        style={{
          backgroundColor: colors.tabBg,
          borderBottomColor: colors.border,
        }}
      >
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/datasets')}
            className="p-2 rounded transition-colors"
            style={{ backgroundColor: colors.bgTertiary, color: colors.textSecondary }}
          >
            <ArrowLeft size={16} />
          </button>
          <div>
            <h1 className="text-lg font-semibold">{dataset.name}</h1>
            <p style={{ color: colors.textSecondary }} className="text-xs">
              {dataset.description || 'No description'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span style={{ color: colors.textSecondary }}>
            Source: <span style={{ color: colors.brandRed }}>{dataset.source}</span>
          </span>
          <span style={{ color: colors.textSecondary }} className="border-l pl-2">
            Records: <span style={{ color: colors.successGreen }}>{dataset.record_count}</span>
          </span>
          <button
            onClick={() =>
              datasetService.downloadDatasetAsCsv(dataset.id, dataset.name).catch(err =>
                setError(err instanceof Error ? err.message : 'Download failed')
              )
            }
            className="ml-2 px-3 py-1.5 rounded text-xs font-medium flex items-center gap-1.5 transition-colors"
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
            <Download size={12} /> Download CSV
          </button>
        </div>
      </div>

      {/* Search Bar */}
      <div
        className="px-6 py-3 border-b"
        style={{
          backgroundColor: colors.tabBg,
          borderBottomColor: colors.border,
        }}
      >
        <input
          type="text"
          placeholder="Search records..."
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          className="w-full px-3 py-2 rounded text-xs"
          style={{
            backgroundColor: colors.bgPrimary,
            color: colors.textPrimary,
            border: `1px solid ${colors.border}`,
          }}
        />
      </div>

      {/* Records Table */}
      <div className="flex-1 overflow-auto">
        {filteredRecords.length === 0 ? (
          <div
            className="flex items-center justify-center h-full"
            style={{ color: colors.textSecondary }}
          >
            <p>No records found</p>
          </div>
        ) : (
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr
                style={{
                  backgroundColor: colors.tabBg,
                  borderBottomColor: colors.border,
                }}
                className="border-b"
              >
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  ID
                </th>
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Text
                </th>
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Category
                </th>
                {recordResults.size > 0 && (
                  <th
                    className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                    style={{ color: colors.textSecondary }}
                  >
                    Predicted
                  </th>
                )}
                <th
                  className="px-6 py-3 text-left text-xs uppercase tracking-wider font-medium"
                  style={{ color: colors.textSecondary }}
                >
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {filteredRecords.map((record, idx) => {
                const rr = recordResults.get(idx)
                const predicted = rr?.predicted_category
                const expected = record.category
                const isCorrect = expected
                  ? (expected.split('.')[0] === (predicted || '').split('.')[0])
                  : rr?.matched
                return (
                <tr
                  key={record.id}
                  style={{ borderBottomColor: colors.border }}
                  className="border-b hover:opacity-80 transition-opacity"
                >
                  <td className="px-6 py-3 font-mono text-xs" style={{ color: colors.textSecondary }}>
                    {record.id}
                  </td>
                  <td
                    className="px-6 py-3 cursor-pointer"
                    style={{ color: colors.textPrimary, maxWidth: '500px' }}
                    onClick={() => {
                      if (editingId !== record.id) {
                        setExpandedRows(prev => {
                          const next = new Set(prev)
                          next.has(record.id) ? next.delete(record.id) : next.add(record.id)
                          return next
                        })
                      }
                    }}
                  >
                    {editingId === record.id ? (
                      <textarea
                        value={editText}
                        onChange={(e) => setEditText(e.target.value)}
                        className="w-full px-2 py-1 rounded text-xs font-mono"
                        style={{
                          backgroundColor: colors.bgTertiary,
                          color: colors.textPrimary,
                          border: `1px solid ${colors.border}`,
                          resize: 'vertical',
                        }}
                        rows={6}
                      />
                    ) : expandedRows.has(record.id) ? (
                      <div
                        className="text-xs whitespace-pre-wrap break-words"
                        style={{
                          maxHeight: '300px',
                          overflow: 'auto',
                          padding: '4px',
                          borderRadius: '4px',
                          backgroundColor: colors.bgTertiary,
                          lineHeight: '1.5',
                        }}
                      >
                        {record.text}
                      </div>
                    ) : (
                      <div className="text-xs" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: '500px' }}>
                        {record.text.length > 120 ? record.text.slice(0, 120) + '…' : record.text}
                      </div>
                    )}
                  </td>
                  <td className="px-6 py-3" style={{ color: colors.textSecondary }}>
                    {editingId === record.id ? (
                      <input
                        type="text"
                        value={editCategory}
                        onChange={(e) => setEditCategory(e.target.value)}
                        placeholder="category"
                        className="w-32 px-2 py-1 rounded text-xs"
                        style={{
                          backgroundColor: colors.bgTertiary,
                          color: colors.textPrimary,
                          border: `1px solid ${colors.border}`,
                        }}
                      />
                    ) : (
                      <span
                        className="px-2 py-1 rounded text-xs"
                        style={{
                          backgroundColor: colors.bgTertiary,
                          color: colors.textSecondary,
                        }}
                      >
                        {record.category || '-'}
                      </span>
                    )}
                  </td>
                  {recordResults.size > 0 && (
                    <td className="px-6 py-3">
                      {predicted ? (
                        <span className="px-2 py-1 rounded text-xs flex items-center gap-1 w-fit" style={{
                          backgroundColor: isCorrect ? colors.successGreen + '20' : colors.errorRed + '20',
                          color: isCorrect ? colors.successGreen : colors.errorRed,
                        }}>
                          {isCorrect ? <CheckCircle size={10} /> : <XCircle size={10} />}
                          {predicted}
                        </span>
                      ) : (
                        <span className="px-2 py-1 rounded text-xs" style={{ backgroundColor: colors.bgTertiary, color: colors.textSecondary }}>
                          no_match
                        </span>
                      )}
                    </td>
                  )}
                  <td className="px-6 py-3 flex gap-2">
                    {editingId === record.id ? (
                      <>
                        <button
                          onClick={handleSaveEdit}
                          className="px-2 py-1 rounded text-xs"
                          style={{
                            backgroundColor: colors.successGreen,
                            color: colors.bgPrimary,
                          }}
                        >
                          Save
                        </button>
                        <button
                          onClick={() => setEditingId(null)}
                          className="px-2 py-1 rounded text-xs"
                          style={{
                            backgroundColor: colors.bgTertiary,
                            color: colors.textSecondary,
                          }}
                        >
                          Cancel
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          onClick={() => handleEditRecord(record)}
                          className="p-1 rounded transition-colors"
                          style={{
                            backgroundColor: colors.bgTertiary,
                            color: colors.textSecondary,
                          }}
                          title="Edit record"
                        >
                          <Edit2 size={12} />
                        </button>
                        <button
                          onClick={() => handleDeleteRecord(record.id)}
                          className="p-1 rounded transition-colors"
                          style={{
                            backgroundColor: colors.bgTertiary,
                            color: colors.errorRed,
                          }}
                          title="Delete record"
                        >
                          <Trash2 size={12} />
                        </button>
                      </>
                    )}
                  </td>
                </tr>
                )})}
            </tbody>
          </table>
        )}
      </div>

      {/* Footer */}
      <div
        className="h-6 px-4 flex items-center border-t text-xs justify-between"
        style={{
          backgroundColor: colors.tabBg,
          borderTopColor: colors.border,
          color: colors.textSecondary,
        }}
      >
        <span>
          Showing {filteredRecords.length} of {dataset.record_count} records
        </span>
      </div>
    </div>
  )
}

export default DatasetDetailView
