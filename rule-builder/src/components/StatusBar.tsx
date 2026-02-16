import { GiElectric } from "react-icons/gi";
import { FaPlugCircleBolt } from "react-icons/fa6";
import { Sun, Moon } from 'lucide-react'
import { useTheme } from '../hooks/useTheme'

interface StatusItem {
  icon?: any
  text: string
  onClick?: () => void
  className?: string
}

interface StatusBarProps {
  leftItems?: StatusItem[]
  rightItems?: StatusItem[]
}

export function StatusBar({ leftItems = [], rightItems = [] }: StatusBarProps) {
  const { theme, toggleTheme, colors } = useTheme()
  
  const defaultLeftItems: StatusItem[] = [
    { icon: <GiElectric />, text: 'Rule Engine Ready' },
    { icon: <FaPlugCircleBolt />, text: '4 Categories Loaded' },
  ]

  const defaultRightItems: StatusItem[] = [
    { text: 'UTF-8 (Project Default)' },
    { text: 'Line 1, Col 1' },
    { text: 'Spaces: 2' },
    {
      icon: theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />,
      text: theme === 'dark' ? 'Light' : 'Dark',
      onClick: toggleTheme,
    },
  ]

  const displayLeftItems = leftItems.length > 0 ? leftItems : defaultLeftItems
  const displayRightItems = rightItems.length > 0 ? rightItems : defaultRightItems

  return (
    <div
      className="h-6 text-white flex items-center justify-between px-4 text-xs flex-shrink-0 transition-colors"
      style={{ backgroundColor: colors.brandRed }}
    >
      {/* Left Items */}
      <div className="flex items-center gap-4">
        {displayLeftItems.map((item, idx) => (
          <button
            key={idx}
            onClick={item.onClick}
            className={`flex items-center gap-1 hover:opacity-80 transition-opacity cursor-pointer ${
              item.className || ''
            }`}
          >
            {item.icon && <span>{item.icon}</span>}
            <span>{item.text}</span>
          </button>
        ))}
      </div>

      {/* Right Items */}
      <div className="flex items-center gap-4">
        {displayRightItems.map((item, idx) => (
          <button
            key={idx}
            onClick={item.onClick}
            className={`hover:opacity-80 transition-opacity cursor-pointer flex items-center gap-1 ${item.className || ''}`}
          >
            {item.icon && <span>{item.icon}</span>}
            <span>{item.text}</span>
          </button>
        ))}
      </div>
    </div>
  )
}
