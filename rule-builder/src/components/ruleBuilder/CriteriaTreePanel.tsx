import { useState, useEffect, useMemo, useCallback, useRef } from 'react'
import { ChevronDown, ChevronRight, Loader, RefreshCw, Search, X, Plus, Edit, Check, Trash2, CheckSquare, Square, Layers, Zap } from 'lucide-react'
import { useThemeContext } from '../../context/ThemeContext'
import { useNotification } from '../../hooks/useNotification'
import { useKeyboardShortcuts } from '../../hooks/useKeyboardShortcuts'
import { useAppDispatch, useAppSelector } from '../../store/hooks'
import { fetchCriteriaTree, removeClass, removeVersion, renameClass, activateVersionAction } from '../../store/slices/criteriaSlice'
import {
  selectCriteriaClasses,
  selectCriteriaIsLoading,
  selectCriteriaIsLoaded,
  selectCriteriaError,
} from '../../store/selectors/criteriaSelectors'
import { ContextMenu } from './ContextMenu'
import { RenameCriteriaDialog } from './RenameCriteriaDialog'
import { PublishRuleSetDialog } from '../PublishRuleSetDialog'
import criteriaService from '../../services/criteriaService'
import type { CriteriaClass, CriteriaVersion } from '../../services/criteriaService'

interface SelectedItem {
  className: string
  versionId: string
}

interface TreeNode {
  name: string
  fullPath: string
  children: Map<string, TreeNode>
  versions?: CriteriaVersion[]
  isLeaf: boolean
}

interface CriteriaTreePanelProps {
  onSelectVersion: (item: SelectedItem) => void
  selectedVersion?: SelectedItem
}

// Helper: Build hierarchical tree from flat criteria classes
function buildHierarchicalTree(classes: CriteriaClass[]): TreeNode {
  const root: TreeNode = {
    name: 'root',
    fullPath: '',
    children: new Map(),
    isLeaf: false,
    versions: []
  }

  for (const criteriaClass of classes) {
    const segments = criteriaClass.class_name.split('.')
    let currentNode = root

    for (let i = 0; i < segments.length; i++) {
      const segment = segments[i]
      const fullPath = segments.slice(0, i + 1).join('.')
      const isLastSegment = i === segments.length - 1

      if (!currentNode.children.has(segment)) {
        currentNode.children.set(segment, {
          name: segment,
          fullPath,
          children: new Map(),
          isLeaf: isLastSegment,
          versions: isLastSegment ? criteriaClass.versions : []
        })
      }

      currentNode = currentNode.children.get(segment)!
      
      // Update versions for leaf nodes
      if (isLastSegment && currentNode.versions) {
        currentNode.versions = criteriaClass.versions
      }
    }
  }

  return root
}

// Helper: Find matching leaf nodes in tree for search
function findMatchingLeaves(node: TreeNode, query: string, results: TreeNode[] = []): TreeNode[] {
  if (node.isLeaf && node.fullPath.toLowerCase().includes(query.toLowerCase())) {
    results.push(node)
  }

  for (const child of node.children.values()) {
    findMatchingLeaves(child, query, results)
  }

  return results
}

export function CriteriaTreePanel({ onSelectVersion, selectedVersion }: CriteriaTreePanelProps) {
  const { colors } = useThemeContext()
  const { info, error: notifyError, success } = useNotification()
  const dispatch = useAppDispatch()
  
  // Redux selectors
  const reduxClasses = useAppSelector(selectCriteriaClasses)
  const isLoading = useAppSelector(selectCriteriaIsLoading)
  const isLoaded = useAppSelector(selectCriteriaIsLoaded)
  const reduxError = useAppSelector(selectCriteriaError)
  
  // Local state for unsaved criteria (temporary until saved)
  const [unsavedClasses, setUnsavedClasses] = useState<CriteriaClass[]>([])
  
  // Merged classes: Redux + local unsaved
  const classes = useMemo(() => [...unsavedClasses, ...reduxClasses], [unsavedClasses, reduxClasses])
  
  // Use Redux error if present, otherwise null
  const error = reduxError
  
  // Local state
  const [expandedNodes, setExpandedNodes] = useState<Set<string>>(new Set())
  const [searchQuery, setSearchQuery] = useState('')
  const [contextMenu, setContextMenu] = useState<{ x: number; y: number; className?: string } | null>(null)
  const [renameDialogOpen, setRenameDialogOpen] = useState(false)
  const [renameClassName, setRenameClassName] = useState<string>('')
  const [isCacheBypassed, setIsCacheBypassed] = useState(false)
  const [selectedClasses, setSelectedClasses] = useState<Set<string>>(new Set())
  const [publishDialogOpen, setPublishDialogOpen] = useState(false)
  const searchInputRef = useRef<HTMLInputElement>(null)

  // Fetch criteria tree on mount (with Redux caching)
  useEffect(() => {
    if (!isLoaded && !isLoading) {
      dispatch(fetchCriteriaTree({ forceRefresh: false }))
    }
  }, [dispatch, isLoaded, isLoading])

  // Show notification when successfully loaded
  useEffect(() => {
    if (isLoaded && !isLoading && classes.length > 0 && isCacheBypassed) {
      info(`Loaded ${classes.length} criteria classes`)
      setIsCacheBypassed(false)
    }
  }, [isLoaded, classes.length, isCacheBypassed])

  // Handle manual refresh (bypass cache)
  const handleRefresh = useCallback(() => {
    dispatch(fetchCriteriaTree({ forceRefresh: true }))
    setIsCacheBypassed(true)
  }, [dispatch])

  // Keyboard shortcuts
  useKeyboardShortcuts([
    {
      key: 'k',
      metaKey: true,
      callback: () => {
        searchInputRef.current?.focus()
      },
    },
    {
      key: 'r',
      metaKey: true,
      callback: () => {
        handleRefresh()
      },
    },
  ])

  const toggleNode = (fullPath: string) => {
    setExpandedNodes((prev) => {
      const newSet = new Set(prev)
      if (newSet.has(fullPath)) {
        newSet.delete(fullPath)
      } else {
        newSet.add(fullPath)
      }
      return newSet
    })
  }

  const toggleClassSelection = (className: string) => {
    setSelectedClasses((prev) => {
      const newSet = new Set(prev)
      if (newSet.has(className)) {
        newSet.delete(className)
      } else {
        newSet.add(className)
      }
      return newSet
    })
  }

  const clearSelection = () => {
    setSelectedClasses(new Set())
  }

  const selectAllClasses = useCallback(() => {
    const allLeafNames = classes.map(c => c.class_name)
    setSelectedClasses(new Set(allLeafNames))
  }, [classes])

  const handleDeleteSelected = useCallback(async () => {
    if (selectedClasses.size === 0) return
    const count = selectedClasses.size
    if (!confirm(`Delete ${count} selected criteria class${count > 1 ? 'es' : ''}? This cannot be undone.`)) return

    let successCount = 0
    for (const className of selectedClasses) {
      try {
        await criteriaService.deleteCriteria(className)
        dispatch(removeClass(className))
        successCount++
      } catch (e) {
        console.error(`Failed to delete ${className}:`, e)
      }
    }
    setSelectedClasses(new Set())
    if (successCount > 0) {
      success(`Deleted ${successCount} criteria class${successCount > 1 ? 'es' : ''}`)
    }
  }, [selectedClasses, dispatch])

  const handleGroupSelected = useCallback(async () => {
    if (selectedClasses.size < 2) {
      notifyError('Select at least 2 classes to group')
      return
    }
    const operator = prompt('Group operator: AND or OR?', 'AND')?.toUpperCase()
    if (!operator || (operator !== 'AND' && operator !== 'OR')) return

    const groupName = prompt('Enter group name (e.g., "dispute.grouped"):', '')
    if (!groupName?.trim()) return

    // Build a combined rule that ANDs/ORs the selected class rules
    try {
      const selectedNames = Array.from(selectedClasses)
      // Create a new criteria with a grouped rule referencing the selected classes
      const ruleTree: any = selectedNames.reduce((acc, name, idx) => {
        const node = { keyword: name.split('.').pop() || name }
        if (idx === 0) return node
        return { op: operator, left: acc, right: node }
      }, null as any)

      await criteriaService.createCriteria(groupName.trim(), { rule: ruleTree })
      dispatch(fetchCriteriaTree({ forceRefresh: true }))
      success(`Created grouped rule: ${groupName}`)
      setSelectedClasses(new Set())
    } catch (e) {
      console.error('Failed to create group:', e)
      notifyError('Failed to create grouped rule')
    }
  }, [selectedClasses, dispatch, notifyError])

  // Version context menu state
  const [versionContextMenu, setVersionContextMenu] = useState<{
    x: number; y: number; className: string; versionId: string
  } | null>(null)

  const handleVersionContextMenu = useCallback((e: React.MouseEvent, className: string, versionId: string) => {
    e.preventDefault()
    e.stopPropagation()
    setVersionContextMenu({ x: e.clientX, y: e.clientY, className, versionId })
  }, [])

  const handleDeleteVersion = useCallback(async (className: string, versionId: string) => {
    if (!confirm(`Delete version ${versionId} from ${className}?`)) return
    try {
      await criteriaService.deleteVersion(className, versionId)
      dispatch(removeVersion({ className, versionId }))
      success(`Deleted version ${versionId}`)
    } catch (e) {
      console.error('Failed to delete version:', e)
      notifyError('Failed to delete version')
    }
  }, [dispatch])

  const handleActivateVersion = useCallback(async (className: string, versionId: string) => {
    try {
      await criteriaService.activateVersion(className, versionId)
      dispatch(activateVersionAction({ className, versionId }))
      success(`Activated version ${versionId}`)
    } catch (e) {
      console.error('Failed to activate version:', e)
      notifyError('Failed to activate version')
    }
  }, [dispatch])

  const expandAll = useCallback(() => {
    const tree = buildHierarchicalTree(classes)
    const allPaths = new Set<string>()
    const traverse = (node: TreeNode) => {
      if (node.fullPath) allPaths.add(node.fullPath)
      for (const child of node.children.values()) {
        traverse(child)
      }
    }
    traverse(tree)
    setExpandedNodes(allPaths)
  }, [classes])

  const collapseAll = useCallback(() => {
    setExpandedNodes(new Set())
  }, [])

  // Build tree and filter based on search
  const { tree, filteredLeaves, nodesToExpand } = useMemo(() => {
    const tree = buildHierarchicalTree(classes)
    
    if (!searchQuery.trim()) {
      return { tree, filteredLeaves: [], nodesToExpand: new Set<string>() }
    }

    const query = searchQuery.toLowerCase()
    const leaves = findMatchingLeaves(tree, query)
    const nodesToExpand = new Set<string>()

    // Find all nodes in paths to leaves
    for (const leaf of leaves) {
      const path = leaf.fullPath.split('.')
      for (let i = 1; i < path.length; i++) {
        nodesToExpand.add(path.slice(0, i).join('.'))
      }
      nodesToExpand.add(leaf.fullPath)
    }

    return { tree, filteredLeaves: leaves, nodesToExpand }
  }, [classes, searchQuery])

  const isSelectedVersion = (className: string, versionId: string) =>
    selectedVersion?.className === className && selectedVersion?.versionId === versionId

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'Active':
        return colors.successGreen
      case 'Draft':
        return colors.warningOrange
      case 'Inactive':
        return colors.textSecondary
      default:
        return colors.textSecondary
    }
  }

  const handleContextMenu = useCallback((e: React.MouseEvent, className?: string) => {
    e.preventDefault()
    setContextMenu({
      x: e.clientX,
      y: e.clientY,
      className,
    })
  }, [])

  const handleCreateNewCriteria = useCallback(() => {
    // Generate unique class name with timestamp
    const timestamp = new Date().toISOString().replace(/[^0-9]/g, '').slice(0, 14)
    const newClassName = `new_criteria.${timestamp}`
    
    // Create template rule: simple 2-keyword AND
    const templateRule = {
      op: 'AND',
      left: { keyword: 'hello' },
      right: { keyword: 'world' }
    }
    
    // Create new criteria class with one version
    const newCriteriaClass: CriteriaClass = {
      class_name: newClassName,
      versions: [
        {
          version_id: 'v1',
          status: 'Draft',
          active: false,
          created_at: new Date().toISOString(),
          created_by: 'ui-user',
          rule: templateRule,
          unsaved: true, // Mark as unsaved/temporary
        }
      ]
    }
    
    // Add to local unsaved classes
    setUnsavedClasses(prev => [newCriteriaClass, ...prev])
    
    // Expand the new class (expand first segment)
    const firstSegment = newClassName.split('.')[0]
    setExpandedNodes(prev => new Set(prev).add(firstSegment))
    
    // Auto-select the new criteria
    onSelectVersion({
      className: newClassName,
      versionId: 'v1'
    })
    
    info(`Created new criteria: ${newClassName}`)
  }, [info, onSelectVersion])

  const handleSaveUnsavedCriteria = useCallback(async (className: string, versionId: string) => {
    try {
      const criteriaClass = classes.find(c => c.class_name === className)
      if (!criteriaClass) {
        notifyError('Criteria not found')
        return
      }

      const version = criteriaClass.versions.find((v: CriteriaVersion) => v.version_id === versionId)
      if (!version || !version.rule) {
        notifyError('Invalid criteria or rule not defined')
        return
      }

      // Call API to create criteria
      await criteriaService.createCriteria(className, {
        rule: version.rule,
        description: `Auto-created criteria: ${className}`,
        created_by: 'ui-user',
      })

      // Remove from unsaved classes (move to Redux via refresh)
      setUnsavedClasses(prev => prev.filter(c => c.class_name !== className))
      
      // Refresh criteria tree from API
      dispatch(fetchCriteriaTree({ forceRefresh: true }))

      info(`Saved criteria: ${className}`)
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to save criteria'
      notifyError(`Save failed: ${message}`)
      console.error('Error saving criteria:', err)
    }
  }, [classes, info, notifyError, dispatch])

   const handleDeleteUnsavedCriteria = useCallback((className: string) => {
    if (!window.confirm(`Delete criteria "${className}"? This cannot be undone.`)) {
      return
    }

    setUnsavedClasses(prev => prev.filter(c => c.class_name !== className))
    
    // Deselect if this was the selected criteria
    if (selectedVersion?.className === className) {
      onSelectVersion(undefined as any)
    }

    info(`Deleted criteria: ${className}`)
  }, [selectedVersion, onSelectVersion, info])

  // Track if rename is for an unsaved (local-only) criteria
  const [renameIsUnsaved, setRenameIsUnsaved] = useState(false)

  const handleRenameClick = useCallback((className: string, isUnsaved = false) => {
    setRenameClassName(className)
    setRenameIsUnsaved(isUnsaved)
    setRenameDialogOpen(true)
  }, [])

  const handleRenameSuccess = useCallback((oldName: string, newName: string) => {
    if (renameIsUnsaved) {
      // Local rename for unsaved criteria — no API call
      setUnsavedClasses(prev => prev.map(c =>
        c.class_name === oldName ? { ...c, class_name: newName } : c
      ))
      // Update expanded nodes
      const oldFirst = oldName.split('.')[0]
      const newFirst = newName.split('.')[0]
      setExpandedNodes(prev => {
        const next = new Set(prev)
        next.delete(oldFirst)
        next.add(newFirst)
        return next
      })
    } else {
      // Optimistic rename: update Redux store directly
      dispatch(renameClass({ oldName, newName }))
    }
    
    // If the renamed criteria was selected, update selection to new name
    if (selectedVersion?.className === oldName) {
      onSelectVersion({
        className: newName,
        versionId: selectedVersion.versionId
      })
    }
  }, [dispatch, selectedVersion, onSelectVersion, renameIsUnsaved])

  // Recursive tree node renderer
  const renderTreeNode = (node: TreeNode, level: number): React.ReactNode => {
    const isExpanded = expandedNodes.has(node.fullPath)
    const shouldShowSearch = searchQuery.trim() && filteredLeaves.length > 0

    // Skip rendering if filtered and this node/leaf not in results
    if (shouldShowSearch && !nodesToExpand.has(node.fullPath)) {
      return null
    }

    if (node.isLeaf) {
      // Render leaf node with versions
      const isSelected = selectedClasses.has(node.fullPath)
      return (
        <div key={node.fullPath}>
          <div
            className="flex items-center gap-2 px-3 py-2 hover:opacity-80 transition-opacity group"
            style={{
              paddingLeft: `${level * 16 + 12}px`,
              backgroundColor: expandedNodes.has(node.fullPath)
                ? colors.bgTertiary
                : 'transparent',
            }}
          >
            {/* Checkbox for selection */}
            
            <button
              onClick={() => toggleNode(node.fullPath)}
              onContextMenu={(e) => handleContextMenu(e, node.fullPath)}
              className="flex items-center gap-2 flex-1 text-left"
              style={{
                color: colors.textPrimary,
              }}
              title={node.fullPath}
            >
              {node.versions && node.versions.length > 0 ? (
                isExpanded ? (
                  <ChevronDown size={16} />
                ) : (
                  <ChevronRight size={16} />
                )
              ) : (
                <div style={{ width: 16 }} />
              )}
              <input
                type="checkbox"
                checked={isSelected}
                onChange={() => toggleClassSelection(node.fullPath)}
                style={{
                  accentColor: colors.brandRed,
                  cursor: 'pointer',
                  width: 14,
                  height: 14,
                }}
                title="Select for publishing"
              />
              <span className="text-xs font-mono flex-1">{node.name}</span>
              {node.versions && node.versions.length > 0 && (
                <span
                  className="px-1.5 py-0.5 rounded text-xs font-medium"
                  style={{
                    backgroundColor: colors.bgPrimary,
                    color: colors.textSecondary,
                  }}
                >
                  {node.versions.length}
                </span>
              )}
            </button>
          </div>

          {/* Versions */}
          {isExpanded && node.versions && node.versions.length > 0 && (
            <div>
              {node.versions.map((version) => (
                <button
                  key={`${node.fullPath}-${version.version_id}`}
                  onClick={() =>
                    onSelectVersion({
                      className: node.fullPath,
                      versionId: version.version_id,
                    })
                  }
                  onContextMenu={(e) => handleVersionContextMenu(e, node.fullPath, version.version_id)}
                  className="pl-2 flex items-center gap-2 px-3 py-2 text-xs hover:opacity-80 transition-opacity"
                  style={{
                    paddingLeft: `${(level + 1) * 16 + 12}px`,
                    backgroundColor: isSelectedVersion(node.fullPath, version.version_id)
                      ? colors.bgTertiary
                      : 'transparent',
                    color: colors.textPrimary,
                    borderLeft: isSelectedVersion(node.fullPath, version.version_id)
                      ? `2px solid ${colors.brandRed}`
                      : 'transparent',
                  }}
                  title={version.version_id}
                >
                  <span className="font-mono truncate">
                    {version.version_id}
                    {version.unsaved && (
                      <span style={{ color: colors.warningOrange, marginLeft: '4px' }}>
                        ●
                      </span>
                    )}
                  </span>
                  <span
                    className="px-2 py-0.5 rounded text-xs font-medium"
                    style={{
                      backgroundColor: colors.bgPrimary,
                      color: getStatusColor(version.status),
                    }}
                  >
                    {version.status}
                  </span>
                  {version.unsaved && (
                    <span
                      className="px-1.5 py-0.5 rounded text-xs font-medium"
                      style={{
                        backgroundColor: colors.warningOrange,
                        color: colors.bgPrimary,
                      }}
                    >
                      Unsaved
                    </span>
                  )}
                  <span
                    className="text-xs ml-auto text-nowrap"
                    style={{ color: colors.textSecondary }}
                  >
                    {version.created_by}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      )
    } else {
      // Render parent node
      return (
        <div key={node.fullPath}>
          <button
            onClick={() => toggleNode(node.fullPath)}
            onContextMenu={(e) => handleContextMenu(e, node.fullPath)}
            className="pl-2 flex items-center gap-2 px-3 py-2 hover:opacity-80 transition-opacity"
            style={{
              paddingLeft: `${level * 16 + 12}px`,
              backgroundColor: isExpanded ? colors.bgTertiary : 'transparent',
              color: colors.textPrimary,
            }}
            title={node.fullPath}
          >
            {isExpanded ? (
              <ChevronDown size={16} />
            ) : (
              <ChevronRight size={16} />
            )}
            <span className="text-xs font-mono flex-1">{node.name}</span>
            <span
              className="px-1.5 py-0.5 rounded text-xs font-medium"
              style={{
                backgroundColor: colors.bgPrimary,
                color: colors.textSecondary,
              }}
            >
              {node.children.size}
            </span>
          </button>

          {/* Children */}
          {isExpanded && (
            <div>
              {Array.from(node.children.values()).map((child) =>
                renderTreeNode(child, level + 1)
              )}
            </div>
          )}
        </div>
      )
    }
  }

  return (
    <div className="flex flex-col h-full" style={{ backgroundColor: colors.bgPrimary }}>
      {/* Header with controls */}
      <div
        className="px-4 py-3 border-b space-y-3"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgTertiary,
        }}
      >
        <div className="flex items-center justify-between">
          <div className="text-xs uppercase tracking-wider" style={{ color: colors.textSecondary }}>
            Criteria Classes
          </div>
          <button
            onClick={handleCreateNewCriteria}
            disabled={isLoading}
            className="p-1 hover:opacity-70 disabled:opacity-50"
            style={{ color: colors.textSecondary }}
            title="Create new criteria"
          >
            <Plus size={16} />
          </button>
          <button
            onClick={handleRefresh}
            disabled={isLoading}
            className="p-1 hover:opacity-70 disabled:opacity-50"
            style={{ color: colors.textSecondary }}
            title="Refresh criteria tree (Cmd+R)"
          >
            <RefreshCw size={16} className={isLoading ? 'animate-spin' : ''} />
          </button>
        </div>

        {/* Search input */}
        <div className="relative">
          <div className="absolute left-2 top-1/2 transform -translate-y-1/2">
            <Search size={14} style={{ color: colors.textSecondary }} />
          </div>
          <input
            ref={searchInputRef}
            type="text"
            placeholder="Search criteria... (⌘K)"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-7 pr-7 py-1.5 text-xs rounded"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: colors.bgSecondary,
              border: `1px solid ${colors.bgSecondary}`,
            }}
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-2 top-1/2 transform -translate-y-1/2 hover:opacity-70"
              style={{ color: colors.textSecondary }}
            >
              <X size={14} />
            </button>
          )}
        </div>

        {/* Expand/Collapse buttons */}
        <div className="flex gap-2">
          <button
            onClick={expandAll}
            className="flex-1 px-2 py-1 text-xs rounded hover:opacity-70 transition-opacity"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              border: `1px solid ${colors.bgSecondary}`,
            }}
          >
            Expand All
          </button>
          <button
            onClick={collapseAll}
            className="flex-1 px-2 py-1 text-xs rounded hover:opacity-70 transition-opacity"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              border: `1px solid ${colors.bgSecondary}`,
            }}
          >
            Collapse All
          </button>
        </div>
        {/* Select All / Deselect All */}
        <div className="flex items-center gap-2">
          <button
            onClick={selectAllClasses}
            className="px-2 py-1 rounded text-xs font-medium flex items-center gap-1 hover:opacity-80 transition-opacity"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              border: `1px solid ${colors.bgSecondary}`,
            }}
            title="Select All"
          >
            <CheckSquare size={12} />
            All
          </button>
          {selectedClasses.size > 0 && (
            <button
              onClick={clearSelection}
              className="px-2 py-1 rounded text-xs font-medium flex items-center gap-1 hover:opacity-80 transition-opacity"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
                border: `1px solid ${colors.bgSecondary}`,
              }}
              title="Deselect All"
            >
              <Square size={12} />
              None
            </button>
          )}
        </div>
      </div>

      {/* Content */}
      <div
        className="flex-1 overflow-auto"
        style={{
          backgroundColor: colors.bgSecondary,
        }}
      >
        {isLoading ? (
          <div
            className="flex items-center justify-center h-full"
            style={{ color: colors.textSecondary }}
          >
            <Loader size={20} className="animate-spin" />
          </div>
        ) : error ? (
          <div className="p-4" style={{ color: colors.errorRed }}>
            <div className="text-xs font-mono">{error}</div>
          </div>
        ) : classes.length === 0 ? (
          <div className="p-4" style={{ color: colors.textSecondary }}>
            <div className="text-xs">
              {searchQuery ? 'No criteria match your search' : 'No criteria classes available'}
            </div>
          </div>
        ) : (
          <div className="py-2">
            {Array.from(tree.children.values()).map((rootNode) => (
              <div key={rootNode.fullPath}>
                {renderTreeNode(rootNode, 0)}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Footer with stats and publish button */}
      <div
        className="px-4 py-3 border-t space-y-2"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgTertiary,
        }}
      >
        <div className="flex justify-between text-xs" style={{ color: colors.textSecondary }}>
          <span>{classes.length} criteria classes</span>
          <span>{classes.reduce((sum, c) => sum + c.versions.length, 0)} versions</span>
        </div>

        {/* Selection info and publish button */}
        {selectedClasses.size > 0 && (
          <div className="flex items-center gap-2 flex-wrap">
            <div className="text-xs flex-1" style={{ color: colors.brandRed }}>
              {selectedClasses.size} class{selectedClasses.size !== 1 ? 'es' : ''} selected
            </div>
            <button
              onClick={() => setPublishDialogOpen(true)}
              className="px-3 py-1 rounded text-xs font-medium flex items-center gap-1 transition-opacity"
              style={{
                backgroundColor: colors.brandRed,
                color: colors.bgPrimary,
              }}
              title="Publish selected as rule set"
            >
              <Check size={14} />
              Publish
            </button>
            <button
              onClick={handleGroupSelected}
              className="px-3 py-1 rounded text-xs font-medium flex items-center gap-1 transition-opacity"
              style={{
                backgroundColor: colors.bgTertiary,
                color: colors.textPrimary,
              }}
              title="Group selected into a combined rule"
            >
              <Layers size={14} />
              Group
            </button>
            <button
              onClick={handleDeleteSelected}
              className="px-3 py-1 rounded text-xs font-medium flex items-center gap-1 transition-opacity"
              style={{
                backgroundColor: '#7f1d1d',
                color: '#fca5a5',
              }}
              title="Delete all selected criteria"
            >
              <Trash2 size={14} />
              Delete
            </button>
            <button
              onClick={clearSelection}
              className="px-2 py-1 rounded text-xs transition-opacity"
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
              }}
            >
              Clear
            </button>
          </div>
        )}
      </div>

      {/* Publish Rule Set Dialog */}
      <PublishRuleSetDialog
        isOpen={publishDialogOpen}
        onClose={() => setPublishDialogOpen(false)}
        selectedClasses={Array.from(selectedClasses)}
        onPublishSuccess={() => {
          clearSelection()
          setPublishDialogOpen(false)
        }}
      />

      {/* Context Menu */}
      {contextMenu && (() => {
        // Check if context menu is for an unsaved criteria
        const isForUnsavedCriteria = contextMenu.className && classes.find(c => 
          c.class_name === contextMenu.className && 
          c.versions.some(v => v.unsaved)
        );

        const menuItems: Array<{ label: string; icon: React.ReactNode; onClick: () => void; danger?: boolean }> = [
          {
            label: 'New Criteria',
            icon: <Plus size={14} />,
            onClick: () => {
              handleCreateNewCriteria();
              setContextMenu(null);
            },
          },
        ];

        // Add save/delete/rename options for unsaved criteria
        if (isForUnsavedCriteria && contextMenu.className) {
          const unsavedVersion = classes
            .find(c => c.class_name === contextMenu.className)
            ?.versions.find(v => v.unsaved);

          menuItems.push({
            label: 'Rename',
            icon: <Edit size={14} />,
            onClick: () => {
              handleRenameClick(contextMenu.className!, true);
              setContextMenu(null);
            },
          });

          if (unsavedVersion) {
            menuItems.push({
              label: 'Save Criteria',
              icon: <Plus size={14} />,
              onClick: () => {
                handleSaveUnsavedCriteria(contextMenu.className!, unsavedVersion.version_id);
                setContextMenu(null);
              },
            });

            menuItems.push({
              label: 'Delete',
              icon: <X size={14} />,
              onClick: () => {
                handleDeleteUnsavedCriteria(contextMenu.className!);
                setContextMenu(null);
              },
              danger: true,
            });
          }
        } else if (contextMenu.className && !isForUnsavedCriteria) {
          // Add rename option for saved criteria
          menuItems.push({
            label: 'Rename',
            icon: <Edit size={14} />,
            onClick: () => {
              handleRenameClick(contextMenu.className!);
              setContextMenu(null);
            },
          });
          // Add delete option for saved criteria
          menuItems.push({
            label: 'Delete',
            icon: <Trash2 size={14} />,
            onClick: async () => {
              const cn = contextMenu.className!;
              setContextMenu(null);
              if (!confirm(`Delete criteria "${cn}" and all its versions? This cannot be undone.`)) return;
              try {
                await criteriaService.deleteCriteria(cn);
                dispatch(removeClass(cn));
                success(`Deleted criteria: ${cn}`);
              } catch (e) {
                console.error('Failed to delete:', e);
                notifyError('Failed to delete criteria');
              }
            },
            danger: true,
          });
        }

        return (
          <>
            <ContextMenu
              x={contextMenu.x}
              y={contextMenu.y}
              items={menuItems}
              onClose={() => setContextMenu(null)}
            />
          </>
        );
      })()}
      {renameDialogOpen && (
        <RenameCriteriaDialog
              isOpen={renameDialogOpen}
              currentClassName={renameClassName}
              localOnly={renameIsUnsaved}
              onClose={() => {
                setRenameDialogOpen(false);
                setRenameClassName('');
                setRenameIsUnsaved(false);
              }}
              onSuccess={handleRenameSuccess}
            />)}
      {/* Version Context Menu */}
      {versionContextMenu && (
        <ContextMenu
          x={versionContextMenu.x}
          y={versionContextMenu.y}
          items={[
            {
              label: 'Activate Version',
              icon: <Zap size={14} />,
              onClick: () => {
                handleActivateVersion(versionContextMenu.className, versionContextMenu.versionId)
                setVersionContextMenu(null)
              },
            },
            {
              label: 'Delete Version',
              icon: <Trash2 size={14} />,
              onClick: () => {
                handleDeleteVersion(versionContextMenu.className, versionContextMenu.versionId)
                setVersionContextMenu(null)
              },
              danger: true,
            },
          ]}
          onClose={() => setVersionContextMenu(null)}
        />
      )}
    </div>
  )
}

export default CriteriaTreePanel

