import { X } from 'lucide-react'
import { cn } from '../../lib/utils'
import { useTheme } from '../../hooks/useTheme'

interface Tab {
  id: string
  label: string
  icon?: React.ReactNode
  isDirty?: boolean
}

interface TabBarProps {
  tabs: Tab[]
  activeTabId: string
  onSelectTab: (id: string) => void
  onCloseTab: (id: string) => void
}

export function TabBar({ tabs, activeTabId, onSelectTab, onCloseTab }: TabBarProps) {
  const { colors } = useTheme()

  return (
    <div
      className="flex items-center h-10 border-b overflow-x-auto transition-colors"
      style={{
        backgroundColor: colors.tabBg,
        borderColor: colors.border,
      }}
    >
      {tabs.map((tab) => {
        const isActive = tab.id === activeTabId

        return (
          <button
            key={tab.id}
            onClick={() => onSelectTab(tab.id)}
            className={cn(
              'flex items-center gap-2 px-4 h-full text-xs transition-colors border-b-2 flex-shrink-0'
            )}
            style={{
              backgroundColor: isActive ? colors.tabBg : colors.bgSecondary,
              borderBottomColor: isActive ? colors.brandRed : 'transparent',
              color: isActive ? colors.textPrimary : colors.textSecondary,
            }}
            onMouseOver={(e) => {
              if (!isActive) {
                e.currentTarget.style.backgroundColor = colors.bgTertiary
                e.currentTarget.style.color = colors.textPrimary
              }
            }}
            onMouseOut={(e) => {
              if (!isActive) {
                e.currentTarget.style.backgroundColor = colors.bgSecondary
                e.currentTarget.style.color = colors.textSecondary
              }
            }}
          >
            {tab.icon && <span className="flex-shrink-0">{tab.icon}</span>}
            <span className="truncate max-w-xs">
              {tab.label}
              {tab.isDirty && <span style={{ color: colors.errorRed }}>●</span>}
            </span>
            <button
              onClick={(e) => {
                e.stopPropagation()
                onCloseTab(tab.id)
              }}
              className="ml-1 p-0.5 rounded opacity-0 group-hover:opacity-100 transition-opacity"
              style={{
                backgroundColor: 'transparent',
              }}
              onMouseOver={(e) => {
                e.currentTarget.style.backgroundColor = colors.bgTertiary
              }}
              onMouseOut={(e) => {
                e.currentTarget.style.backgroundColor = 'transparent'
              }}
            >
              <X size={12} />
            </button>
          </button>
        )
      })}

      {/* Empty space */}
      <div className="flex-1" />
    </div>
  )
}
