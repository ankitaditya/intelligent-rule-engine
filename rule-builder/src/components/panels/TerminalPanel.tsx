import { X, Copy, Download } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { VscOutput } from "react-icons/vsc"
import { useTheme } from '../../hooks/useTheme'


interface LogEntry {
  id: string
  timestamp: string
  level: 'info' | 'success' | 'error' | 'warning'
  message: string
}

interface TerminalPanelProps {
  logs?: LogEntry[]
  onClear?: () => void
}

const getLevelColor = (level: string, colors: any) => {
  switch (level) {
    case 'success':
      return colors.successGreen
    case 'error':
      return colors.errorRed
    case 'warning':
      return colors.warningOrange
    default:
      return colors.textSecondary
  }
}

const getLevelPrefix = (level: string) => {
  switch (level) {
    case 'success':
      return '✓'
    case 'error':
      return '✕'
    case 'warning':
      return '⚠'
    default:
      return 'ℹ'
  }
}

export function TerminalPanel({ logs = [], onClear }: TerminalPanelProps) {
  const { colors } = useTheme()
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [logs])

  const defaultLogs: LogEntry[] = [
    {
      id: '1',
      timestamp: '14:32:11',
      level: 'info',
      message: 'Rule engine initialized',
    },
    {
      id: '2',
      timestamp: '14:32:12',
      level: 'success',
      message: 'Loaded 4 rule categories',
    },
    {
      id: '3',
      timestamp: '14:32:13',
      level: 'info',
      message: 'Evaluator ready',
    },
  ]

  const displayLogs = logs.length > 0 ? logs : defaultLogs

  return (
    <div className="flex flex-col h-full" style={{ backgroundColor: colors.panelBg }}>
      {/* Header */}
      <div className="h-10 px-4 flex items-center justify-between" style={{ borderBottom: `1px solid ${colors.bgTertiary}` }}>
        <VscOutput 
          className='p-1 rounded transition-colors text-xl' 
          style={{ color: colors.textSecondary, cursor: 'pointer' }}
          onMouseOver={(e) => (e.currentTarget.style.backgroundColor = colors.bgTertiary)}
          onMouseOut={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
        />
        <h2 className="text-xs font-semibold uppercase tracking-wider" style={{ color: colors.textSecondary }}>
          OUTPUT
        </h2>
        <div className="flex items-center gap-1">
          <button
            className="p-1 rounded transition-colors text-xl"
            style={{ color: colors.textSecondary }}
            title="Copy logs"
            onMouseOver={(e) => (e.currentTarget.style.backgroundColor = colors.bgTertiary)}
            onMouseOut={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
          >
            <Copy size={12} />
          </button>
          <button
            className="p-1 rounded transition-colors text-xl"
            style={{ color: colors.textSecondary }}
            title="Download logs"
            onMouseOver={(e) => (e.currentTarget.style.backgroundColor = colors.bgTertiary)}
            onMouseOut={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
          >
            <Download size={12} />
          </button>
          <button
            className="p-1 rounded transition-colors text-xl"
            style={{ color: colors.textSecondary }}
            title="Clear terminal"
            onClick={onClear}
            onMouseOver={(e) => (e.currentTarget.style.backgroundColor = colors.bgTertiary)}
            onMouseOut={(e) => (e.currentTarget.style.backgroundColor = 'transparent')}
          >
            <X size={12} />
          </button>
        </div>
      </div>

      {/* Terminal Content */}
      <div
        ref={scrollRef}
        className="flex-1 overflow-auto p-4 font-mono text-xs leading-relaxed"
        style={{ backgroundColor: colors.bgSecondary }}
      >
        <div className="space-y-1">
          {displayLogs.map((log) => (
            <div
              key={log.id}
              className="flex gap-2"
              style={{ color: getLevelColor(log.level, colors) }}
            >
              <span className="flex-shrink-0" style={{ color: colors.textSecondary }}>{log.timestamp}</span>
              <span className="flex-shrink-0">{getLevelPrefix(log.level)}</span>
              <span className="flex-1">{log.message}</span>
            </div>
          ))}
        </div>
        <div className="mt-2" style={{ color: colors.textSecondary }}>Ready</div>
      </div>

      {/* Footer */}
      <div className="h-8 px-4 flex items-center text-xs" style={{ borderTop: `1px solid ${colors.bgTertiary}`, color: colors.textSecondary }}>
        <span>{displayLogs.length} log entries</span>
      </div>
    </div>
  )
}
