import { useLocation, useNavigate } from 'react-router-dom'
import { useState, useMemo } from 'react'
import {
  FileText,
  Settings,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  LogIn,
  LogOut,
  Users,
} from 'lucide-react'
import { useMsal, useAccount } from '@azure/msal-react'
import { loginRequest } from '../authConfig'
import { StatusBar } from './StatusBar'
// import { ExplorerPanel } from './panels/ExplorerPanel'
// import { ResultsPanel } from './panels/ResultsPanel'
// import { TerminalPanel } from './panels/TerminalPanel'
// import { TabBar } from './editor/TabBar'
import { GiElectric } from "react-icons/gi";
import { GrAnalytics } from "react-icons/gr";
import { IoDocumentsOutline } from "react-icons/io5";
import { useTheme } from '../hooks/useTheme'
import { isCurrentUserAdmin, isCurrentUserPending, isCurrentUserDeactivated } from '../utils/jwtUtils'
import { PendingApprovalPage } from '../pages/PendingApprovalPage'
import { DeactivatedUserPage } from '../pages/DeactivatedUserPage'
import { clearTokens } from '../api/authClient'

const activityItems = [
  { path: '/', label: 'Criteria Builder', icon: <FileText size={20} /> },
  // { path: '/builder', label: 'Criteria Builder', icon: <GiElectric size={20} /> },
  { path: '/datasets', label: 'Datasets', icon: <BarChart3 size={20} /> },
  { path: '/analytics', label: 'Analytics', icon: <GrAnalytics size={20} /> },
  { path: '/settings', label: 'Settings', icon: <Settings size={20} /> },
  { path: '/users', label: 'Users', icon: <Users size={20} /> },
  { path: '/docs', label: 'API Docs', icon: <IoDocumentsOutline size={20} /> },
]

// interface Tab {
//   id: string
//   label: string
//   icon?: React.ReactNode
// }

export function MainLayout({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  const navigate = useNavigate()
  const { colors } = useTheme()
  const [leftOpen, setLeftOpen] = useState(true)
  const [rightOpen, setRightOpen] = useState(true)
  // const [bottomOpen] = useState(true)
  // const [activeTab, setActiveTab] = useState('evaluator-main')
  const { instance, accounts } = useMsal()
  const account = useAccount(accounts[0] || {})

  // Check if user is pending approval
  const isPending = isCurrentUserPending()
  if (isPending) {
    return <PendingApprovalPage />
  }

  // Check if user is deactivated
  const isDeactivated = isCurrentUserDeactivated()
  if (isDeactivated) {
    return <DeactivatedUserPage />
  }

  const isRuleEvaluator = location.pathname === '/'

  // Filter activity items based on admin status
  const filteredActivityItems = useMemo(() => {
    const isAdmin = isCurrentUserAdmin()
    return activityItems.filter(item => {
      // Only show Users menu to admins
      if (item.path === '/users' && !isAdmin) {
        return false
      }
      return true
    })
  }, [])

  // const tabs: Tab[] = [
  //   { id: 'evaluator-main', label: 'Rule Evaluator', icon: <FileText size={12} /> },
  //   { id: 'settings', label: 'Settings', icon: <Settings size={12} /> },
  // ]

  // const handleCloseTab = (id: string) => {
  //   if (id === activeTab && tabs.length > 1) {
  //     const nextTab = tabs.find((t) => t.id !== id)
  //     if (nextTab) setActiveTab(nextTab.id)
  //   }
  // }

  return (
    <div
      className="h-screen w-screen flex flex-col text-[#cccccc] font-sans overflow-hidden transition-colors"
      style={{ backgroundColor: colors.bgPrimary, color: colors.textPrimary }}
    >
      {/* ───────────────── Title Bar ───────────────── */}
      <header
        className="h-10 flex items-center justify-between px-4 border-b flex-shrink-0 transition-colors"
        style={{
          borderColor: colors.border,
          backgroundColor: colors.bgSecondary,
        }}
      >
        <div className="flex items-center gap-3 text-xs font-medium">
          <span style={{ color: colors.brandRed }} className="font-bold"><GiElectric /></span>
          <span style={{ color: colors.textPrimary }}>AP Intelligent Rule Engine</span>
          <span style={{ color: colors.textTertiary }}>•</span>
          <span style={{ color: colors.textSecondary }} className="text-xs">Rule Builder</span>
        </div>

        <div className="flex items-center gap-2">
          {account ? (
            <>
              <span
                className="px-3 py-1 text-xs rounded transition-colors"
                style={{
                  backgroundColor: colors.bgTertiary,
                  color: colors.textPrimary,
                }}
              >
                {account.name || account.username}
              </span>
              <button
                onClick={() => {
                  clearTokens()
                  localStorage.clear()
                  sessionStorage.clear()
                  if (typeof indexedDB !== 'undefined') {
                    indexedDB.databases?.().then((databases) => {
                      databases.forEach((db) => {
                        if (db.name) {
                          indexedDB.deleteDatabase(db.name)
                        }
                      })
                    }).catch(() => {})
                  }
                  instance.logoutRedirect()
                }}
                className="p-1 rounded transition-colors flex items-center gap-1"
                style={{
                  color: colors.textSecondary,
                  backgroundColor: 'transparent',
                }}
                onMouseOver={(e) => {
                  e.currentTarget.style.backgroundColor = colors.bgTertiary
                  e.currentTarget.style.color = colors.textPrimary
                }}
                onMouseOut={(e) => {
                  e.currentTarget.style.backgroundColor = 'transparent'
                  e.currentTarget.style.color = colors.textSecondary
                }}
                title="Sign Out"
              >
                <LogOut size={16} />
              </button>
            </>
          ) : (
            <button
              onClick={() => instance.loginRedirect(loginRequest)}
              className="p-1 rounded transition-colors flex items-center gap-1"
              style={{
                color: colors.textSecondary,
                backgroundColor: 'transparent',
              }}
              onMouseOver={(e) => {
                e.currentTarget.style.backgroundColor = colors.bgTertiary
                e.currentTarget.style.color = colors.textPrimary
              }}
              onMouseOut={(e) => {
                e.currentTarget.style.backgroundColor = 'transparent'
                e.currentTarget.style.color = colors.textSecondary
              }}
              title="Sign In"
            >
              <LogIn size={16} />
            </button>
          )}
        </div>
      </header>

      {/* ───────────────── Main IDE Area ───────────────── */}
      <div className="flex flex-1 overflow-hidden">
        {/* Activity Bar (Left Vertical Navigation) */}
        <aside
          className="w-12 border-r flex flex-col items-center py-3 flex-shrink-0 gap-2 transition-colors"
          style={{
            borderColor: colors.border,
            backgroundColor: colors.bgPrimary,
          }}
        >
          {filteredActivityItems.map((item) => {
            const active = location.pathname === item.path

            return (
              <button
                key={item.path}
                onClick={() => navigate(item.path)}
                title={item.label}
                className={`w-10 h-10 flex items-center justify-center rounded transition-all duration-200`}
                style={{
                  backgroundColor: active ? colors.brandRed : 'transparent',
                  color: active ? 'white' : colors.textSecondary,
                }}
                onMouseOver={(e) => {
                  if (!active) {
                    e.currentTarget.style.backgroundColor = colors.bgTertiary
                    e.currentTarget.style.color = colors.textPrimary
                  }
                }}
                onMouseOut={(e) => {
                  if (!active) {
                    e.currentTarget.style.backgroundColor = 'transparent'
                    e.currentTarget.style.color = colors.textSecondary
                  }
                }}
              >
                {item.icon}
              </button>
            )
          })}

          <div className="flex-1" />

          {/* Bottom Toggles */}
          <div className="flex flex-col gap-2">
            <button
              onClick={() => setLeftOpen(!leftOpen)}
              title={leftOpen ? 'Hide sidebar' : 'Show sidebar'}
              className="w-10 h-10 flex items-center justify-center rounded transition-colors"
              style={{
                color: colors.textSecondary,
                backgroundColor: 'transparent',
              }}
              onMouseOver={(e) => {
                e.currentTarget.style.backgroundColor = colors.bgTertiary
                e.currentTarget.style.color = colors.textPrimary
              }}
              onMouseOut={(e) => {
                e.currentTarget.style.backgroundColor = 'transparent'
                e.currentTarget.style.color = colors.textSecondary
              }}
            >
              {leftOpen ? <ChevronLeft size={16} /> : <ChevronRight size={16} />}
            </button>
            <button
              onClick={() => setRightOpen(!rightOpen)}
              title={rightOpen ? 'Hide inspector' : 'Show inspector'}
              className="w-10 h-10 flex items-center justify-center rounded transition-colors"
              style={{
                color: colors.textSecondary,
                backgroundColor: 'transparent',
              }}
              onMouseOver={(e) => {
                e.currentTarget.style.backgroundColor = colors.bgTertiary
                e.currentTarget.style.color = colors.textPrimary
              }}
              onMouseOut={(e) => {
                e.currentTarget.style.backgroundColor = 'transparent'
                e.currentTarget.style.color = colors.textSecondary
              }}
            >
              {rightOpen ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
            </button>
          </div>
        </aside>

        {/* Main Content Area */}
        <div className="flex flex-1 overflow-hidden">
          {/* Left Sidebar - Explorer */}
          {leftOpen && isRuleEvaluator && false && (
            <div
              className="w-64 flex flex-col overflow-hidden border-r flex-shrink-0 transition-colors"
              style={{
                borderColor: colors.border,
                backgroundColor: colors.panelBg,
              }}
            >
              {/* <ExplorerPanel /> */}
            </div>
          )}

          {/* Center - Editor */}
          <div className="flex-1 flex flex-col overflow-hidden">
            {/* Tab Bar */}
            {/* {isRuleEvaluator && (
              <TabBar
                tabs={tabs}
                activeTabId={activeTab}
                onSelectTab={setActiveTab}
                onCloseTab={handleCloseTab}
              />
            )} */}

            {/* Editor Content */}
            <div
              className="flex-1 overflow-auto transition-colors"
              style={{ backgroundColor: colors.bgPrimary }}
            >
              {children}
            </div>

            {/* Bottom Terminal/Output Panel */}
            {/* {bottomOpen && isRuleEvaluator && (
              <div
                className="h-48 border-t flex-shrink-0 overflow-hidden transition-colors"
                style={{
                  borderColor: colors.border,
                  backgroundColor: colors.panelBg,
                }}
              >
                <TerminalPanel />
              </div>
            )} */}
          </div>

          {/* Right Sidebar - Results Inspector */}
          {/* {rightOpen && isRuleEvaluator && (
            <div
              className="w-72 flex flex-col overflow-hidden border-l flex-shrink-0 transition-colors"
              style={{
                borderColor: colors.border,
                backgroundColor: colors.panelBg,
              }}
            >
              <ResultsPanel />
            </div>
          )} */}
        </div>
      </div>

      {/* ───────────────── Status Bar ───────────────── */}
      <StatusBar />
    </div>
  )
}

export default MainLayout
