import { ChevronDown, ChevronRight, File, Folder, Loader } from 'lucide-react'
import { useState, useEffect } from 'react'
import { FaFilePrescription } from "react-icons/fa"
import { FaRegDotCircle } from "react-icons/fa"
import { useTheme } from '../../hooks/useTheme'
// import criteriaService from '../../services/criteriaService'

export interface SelectedVersion {
  className: string
  versionId: string
}

interface CriteriaVersion {
  version_id: string
}

interface CriteriaClass {
  class_name: string
  versions: CriteriaVersion[]
}

interface CriteriaTree {
  classes: CriteriaClass[]
}

interface TreeNode {
  id: string
  label: string
  icon?: React.ReactNode
  children?: TreeNode[]
  type: 'file' | 'folder'
  className?: string
}

interface TreeItemProps {
  node: TreeNode
  onSelect?: (id: string) => void
  selectedId?: string
  selectedVersions?: Set<string>
  onToggleVersion?: (versionId: string) => void
}

function TreeItem({ node, onSelect, selectedId, selectedVersions, onToggleVersion }: TreeItemProps) {
  const { colors } = useTheme()
  const [expanded, setExpanded] = useState(true)
  const isFolder = node.type === 'folder'
  const isSelected = selectedVersions?.has(node.id) || false

  return (
    <div className="w-full">
      <div
        className="flex items-center gap-1 px-3 py-1 text-xs cursor-pointer rounded transition-colors"
        style={{
          backgroundColor: selectedId === node.id ? colors.brandRed : isSelected ? colors.brandRed + '40' : 'transparent',
          color: selectedId === node.id ? 'white' : colors.textPrimary,
        }}
        onMouseOver={(e) => {
          if (selectedId !== node.id && !isSelected) {
            e.currentTarget.style.backgroundColor = colors.bgTertiary
          }
        }}
        onMouseOut={(e) => {
          if (selectedId !== node.id && !isSelected) {
            e.currentTarget.style.backgroundColor = 'transparent'
          }
        }}
        onClick={() => {
          if (isFolder) setExpanded(!expanded)
          if (onSelect) onSelect(node.id)
        }}
      >
        {isFolder ? (
          expanded ? (
            <ChevronDown size={12} className="flex-shrink-0" />
          ) : (
            <ChevronRight size={12} className="flex-shrink-0" />
          )
        ) : (
          <div className="w-3" />
        )}
        
        {!isFolder && (
          <input
            type="checkbox"
            checked={isSelected}
            onChange={(e) => {
              e.stopPropagation()
              if (onToggleVersion) onToggleVersion(node.id)
            }}
            className="flex-shrink-0 w-4 h-4"
            style={{
              cursor: 'pointer',
              accentColor: colors.brandRed,
            }}
          />
        )}
        
        <span className="flex-shrink-0">{node.icon}</span>
        <span className="truncate">{node.label}</span>
      </div>
      {isFolder && expanded && node.children && (
        <div className="pl-2">
          {node.children.map((child) => (
            <TreeItem 
              key={child.id} 
              node={child} 
              onSelect={onSelect} 
              selectedId={selectedId}
              selectedVersions={selectedVersions}
              onToggleVersion={onToggleVersion}
            />
          ))}
        </div>
      )}
    </div>
  )
}

export function ExplorerPanel({ 
  onSelect,
  onSelectVersions
}: { 
  onSelect?: (id: string) => void
  onSelectVersions?: (versions: SelectedVersion[]) => void
}) {
  const { colors } = useTheme()
  const [selectedId, setSelectedId] = useState<string>()
  const [selectedVersions, setSelectedVersions] = useState<Set<string>>(new Set())
  const [ruleCategories, setRuleCategories] = useState<TreeNode[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const loadCriteria = async () => {
      try {
        setLoading(true)
        setError(null)
        // const tree = await criteriaService.fetchCriteriaTree()
        const tree: CriteriaTree = { classes: [] }
        
        const categories: TreeNode[] = tree.classes.map((criteriaClass) => ({
          id: criteriaClass.class_name,
          label: criteriaClass.class_name,
          type: 'folder',
          icon: <Folder size={14} />,
          children: criteriaClass.versions.map((version: CriteriaVersion) => ({
            id: `${criteriaClass.class_name}-${version.version_id}`,
            label: version.version_id,
            type: 'file',
            icon: <File size={12} />,
            className: criteriaClass.class_name,
          })),
        }))
        
        setRuleCategories(categories)
      } catch (err) {
        const message = err instanceof Error ? err.message : 'Failed to load criteria'
        setError(message)
        console.error('Error loading criteria tree:', err)
        setRuleCategories([])
      } finally {
        setLoading(false)
      }
    }

    loadCriteria()
  }, [])

  const handleSelect = (id: string) => {
    setSelectedId(id)
    if (onSelect) onSelect(id)
  }

  const handleToggleVersion = (versionId: string) => {
    const newSelected = new Set(selectedVersions)
    
    if (newSelected.has(versionId)) {
      newSelected.delete(versionId)
    } else {
      newSelected.add(versionId)
    }
    
    setSelectedVersions(newSelected)
    
    const selectedList = Array.from(newSelected).map(id => {
      const [className, ver] = id.split('-')
      return { className, versionId: ver }
    })
    
    if (onSelectVersions) onSelectVersions(selectedList)
  }

  return (
    <div
      className="flex flex-col h-full transition-colors"
      style={{ backgroundColor: colors.panelBg }}
    >
      <div
        className="h-10 px-4 flex items-center border-b transition-colors"
        style={{
          borderColor: colors.textTertiary,
          backgroundColor: colors.panelAlt,
        }}
      >
        <FaFilePrescription className='mr-2'/> <h2
          className="text-xs font-semibold uppercase tracking-wider transition-colors"
          style={{ color: colors.textSecondary }}
        >
          RULES EXPLORER
        </h2>
      </div>

      <div className="flex-1 overflow-auto p-2 space-y-1">
        {loading ? (
          <div
            className="flex items-center justify-center h-full gap-2"
            style={{ color: colors.textSecondary }}
          >
            <Loader size={16} className="animate-spin" />
            <span className="text-xs">Loading criteria...</span>
          </div>
        ) : error ? (
          <div style={{ color: colors.brandRed }} className="p-2 text-xs">
            {error}
          </div>
        ) : ruleCategories.length === 0 ? (
          <div style={{ color: colors.textSecondary }} className="p-2 text-xs">
            No criteria available
          </div>
        ) : (
          ruleCategories.map((category) => (
            <TreeItem
              key={category.id}
              node={category}
              onSelect={handleSelect}
              selectedId={selectedId}
              selectedVersions={selectedVersions}
              onToggleVersion={handleToggleVersion}
            />
          ))
        )}
      </div>

      <div
        className="h-10 px-4 flex items-center gap-2 border-t text-xs transition-colors"
        style={{
          borderColor: colors.textTertiary,
          backgroundColor: colors.panelAlt,
          color: colors.textSecondary,
        }}
      >
        <span><FaRegDotCircle /></span>
        <span>
          {ruleCategories.length} rules · {selectedVersions.size} selected
        </span>
      </div>
    </div>
  )
}
