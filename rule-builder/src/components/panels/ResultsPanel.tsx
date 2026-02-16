import { ChevronDown, ChevronRight, AlertCircle, CheckCircle2, Clock } from 'lucide-react'
import { useState } from 'react'
import { useTheme } from '../../hooks/useTheme'

interface ResultNode {
  id: string
  label: string
  status: 'success' | 'error' | 'pending' | 'info'
  value?: string | number | boolean
  children?: ResultNode[]
  expanded?: boolean
}

interface ResultsPanelProps {
  results?: ResultNode[]
  isLoading?: boolean
}

const getStatusIcon = (status: string) => {
  switch (status) {
    case 'success':
      return <CheckCircle2 size={12} className="text-[#2FBF71]" />
    case 'error':
      return <AlertCircle size={12} className="text-[#f48771]" />
    case 'pending':
      return <Clock size={12} className="text-[#ce9178]" />
    default:
      return <span className="text-[#6a6a6a]">○</span>
  }
}

const getStatusColorValue = (status: string, colors?: { successGreen: string; errorRed: string; textSecondary: string }) => {
  if (!colors) {
    switch (status) {
      case 'success':
        return '#2FBF71'
      case 'error':
        return '#D92D20'
      case 'pending':
        return '#D92D20'
      default:
        return '#8c8c8c'
    }
  }
  switch (status) {
    case 'success':
      return colors.successGreen
    case 'error':
      return colors.errorRed
    case 'pending':
      return colors.errorRed
    default:
      return colors.textSecondary
  }
}

interface TreeNodeProps {
  node: ResultNode
  level?: number
  colors: {
    bgTertiary: string
    textSecondary: string
    textPrimary: string
  }
}

function ResultTreeNode({ node, level = 0, colors }: TreeNodeProps) {
  const { colors: themeColors } = useTheme()
  const [expanded, setExpanded] = useState(node.expanded ?? true)
  const [isHovering, setIsHovering] = useState(false)
  const hasChildren = node.children && node.children.length > 0

  return (
    <div>
      <div
        className="flex items-center gap-2 px-2 py-1 text-xs rounded cursor-pointer transition-colors"
        style={{
          paddingLeft: `${8 + level * 12}px`,
          backgroundColor: isHovering ? colors.bgTertiary : 'transparent',
        }}
        onMouseOver={() => setIsHovering(true)}
        onMouseOut={() => setIsHovering(false)}
        onClick={() => setExpanded(!expanded)}
      >
        {hasChildren ? (
          expanded ? (
            <ChevronDown size={12} style={{ color: colors.textSecondary }} />
          ) : (
            <ChevronRight size={12} style={{ color: colors.textSecondary }} />
          )
        ) : (
          <div className="w-3" />
        )}
        {getStatusIcon(node.status)}
        <span style={{ color: getStatusColorValue(node.status, { successGreen: themeColors.successGreen, errorRed: themeColors.errorRed, textSecondary: colors.textSecondary }), fontWeight: 500 }}>
          {node.label}
        </span>
        {node.value !== undefined && (
          <span style={{ color: colors.textSecondary, marginLeft: 'auto' }}>
            {typeof node.value === 'boolean' ? (node.value ? '✓' : '✗') : node.value}
          </span>
        )}
      </div>
      {hasChildren && expanded && (
        <div>
          {node.children?.map((child) => (
            <ResultTreeNode key={child.id} node={child} level={level + 1} colors={colors} />
          ))}
        </div>
      )}
    </div>
  )
}

export function ResultsPanel({ results, isLoading }: ResultsPanelProps) {
  const { colors } = useTheme()
  const defaultResults: ResultNode[] = [
    {
      id: 'status',
      label: 'Status',
      status: 'pending',
      value: 'Awaiting Input',
    },
    {
      id: 'matched',
      label: 'Matched Category',
      status: 'info',
      value: '–',
    },
    {
      id: 'decision',
      label: 'Final Decision',
      status: 'info',
      value: 'no_match',
    },
    {
      id: 'confidence',
      label: 'Confidence Score',
      status: 'info',
      value: '0%',
    },
    {
      id: 'details',
      label: 'Rule Details',
      status: 'info',
      children: [
        {
          id: 'keyword',
          label: 'Keyword Matches',
          status: 'success',
          value: 0,
        },
        {
          id: 'regex',
          label: 'Regex Matches',
          status: 'success',
          value: 0,
        },
        {
          id: 'genai',
          label: 'GenAI Analysis',
          status: 'pending',
        },
      ],
    },
  ]

  const displayResults = results || defaultResults

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', backgroundColor: colors.panelBg }}>
      {/* Header */}
      <div
        style={{
          height: '40px',
          paddingLeft: '16px',
          paddingRight: '16px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          borderBottom: `1px solid ${colors.bgTertiary}`,
        }}
      >
        <h2 style={{ fontSize: '12px', fontWeight: 600, textTransform: 'uppercase', color: colors.textSecondary, letterSpacing: '0.05em' }}>
          RESULTS INSPECTOR
        </h2>
        {isLoading && <span style={{ fontSize: '12px', color: colors.warningOrange }}>Evaluating...</span>}
      </div>

      {/* Results Tree */}
      <div
        style={{
          flex: 1,
          overflowY: 'auto',
          padding: '8px',
          fontFamily: 'monospace',
          fontSize: '12px',
        }}
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
          {displayResults.map((result) => (
            <ResultTreeNode key={result.id} node={result} colors={{ bgTertiary: colors.bgTertiary, textSecondary: colors.textSecondary, textPrimary: colors.textPrimary }} />
          ))}
        </div>
      </div>

      {/* Footer */}
      <div
        style={{
          height: '40px',
          paddingLeft: '16px',
          paddingRight: '16px',
          display: 'flex',
          alignItems: 'center',
          borderTop: `1px solid ${colors.bgTertiary}`,
          fontSize: '12px',
          color: colors.textSecondary,
        }}
      >
        <span>Ready</span>
      </div>
    </div>
  )
}
