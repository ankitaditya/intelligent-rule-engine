/**
 * Admin Users Management Page
 *
 * VS Code themed user management interface with approve/reject/deactivate/reactivate actions.
 */

import { useState, useEffect, useMemo } from 'react'
import { useTheme } from '../hooks/useTheme'
import {
  Users, UserCheck, UserX, Loader, AlertCircle, RefreshCw,
  CheckCircle2, Clock, UserMinus, Search,
  Trash2, RotateCw,
} from 'lucide-react'
import { UserService, type User, type UserStatus } from '../services/userService'
import { isCurrentUserAdmin } from '../utils/jwtUtils'

type TabType = 'pending' | 'approved' | 'inactive'

interface TabConfig {
  id: TabType
  label: string
  icon: React.ReactNode
  statuses: UserStatus[]
}

const TABS: TabConfig[] = [
  { id: 'pending', label: 'Pending', icon: <Clock size={16} />, statuses: ['pending'] },
  { id: 'approved', label: 'Approved', icon: <CheckCircle2 size={16} />, statuses: ['approved'] },
  { id: 'inactive', label: 'Inactive', icon: <UserMinus size={16} />, statuses: ['rejected', 'deactivated'] },
]

export function AdminUsersPage() {
  const { theme } = useTheme()
  const [activeTab, setActiveTab] = useState<TabType>('pending')
  const [searchQuery, setSearchQuery] = useState('')
  const [isAdmin, setIsAdmin] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [actionInProgress, setActionInProgress] = useState<Record<string, boolean>>({})

  const isDark = theme === 'dark'
  const bgPrimary = isDark ? '#1e1e1e' : '#ffffff'
  const bgSecondary = isDark ? '#252526' : '#f3f3f3'
  const bgTertiary = isDark ? '#2d2d30' : '#ececec'
  const textPrimary = isDark ? '#cccccc' : '#333333'
  const textSecondary = isDark ? '#858585' : '#666666'
  const borderColor = isDark ? '#3e3e42' : '#e0e0e0'

  useEffect(() => {
    const admin = isCurrentUserAdmin()
    setIsAdmin(admin)
    if (admin) {
      loadUsers()
    } else {
      setLoading(false)
    }
  }, [])

  const loadUsers = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await UserService.listUsers()
      setUsers(response.users || [])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load users')
    } finally {
      setLoading(false)
    }
  }

  const filteredUsers = useMemo(() => {
    const tabConfig = TABS.find(t => t.id === activeTab)
    if (!tabConfig) return []

    return users.filter(user => {
      const statusMatch = tabConfig.statuses.includes(user.status as UserStatus)
      const searchMatch = searchQuery === '' || 
        user.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
        (user.display_name || '').toLowerCase().includes(searchQuery.toLowerCase())
      return statusMatch && searchMatch
    })
  }, [users, activeTab, searchQuery])

  const handleApprove = async (userId: string) => {
    setActionInProgress(prev => ({ ...prev, [userId]: true }))
    try {
      await UserService.approveUser(userId)
      await loadUsers()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to approve user')
    } finally {
      setActionInProgress(prev => ({ ...prev, [userId]: false }))
    }
  }

  const handleReject = async (userId: string) => {
    setActionInProgress(prev => ({ ...prev, [userId]: true }))
    try {
      await UserService.rejectUser(userId)
      await loadUsers()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reject user')
    } finally {
      setActionInProgress(prev => ({ ...prev, [userId]: false }))
    }
  }

  const handleDeactivate = async (userId: string) => {
    setActionInProgress(prev => ({ ...prev, [userId]: true }))
    try {
      await UserService.deactivateUser(userId)
      await loadUsers()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to deactivate user')
    } finally {
      setActionInProgress(prev => ({ ...prev, [userId]: false }))
    }
  }

  // For reactivation, we need to approve the deactivated user
  const handleReactivate = async (userId: string) => {
    setActionInProgress(prev => ({ ...prev, [userId]: true }))
    try {
      await UserService.approveUser(userId)
      await loadUsers()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reactivate user')
    } finally {
      setActionInProgress(prev => ({ ...prev, [userId]: false }))
    }
  }

  if (!isAdmin) {
    return (
      <div className="h-full flex items-center justify-center" style={{ backgroundColor: bgPrimary }}>
        <div className="text-center" style={{ color: textSecondary }}>
          <ShieldIcon width={48} height={48} className="mx-auto mb-3 opacity-50" />
          <p>You don't have permission to access this page.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex flex-col" style={{ backgroundColor: bgPrimary, color: textPrimary }}>
      {/* Header */}
      <div
        className="px-6 py-4 border-b flex items-center justify-between flex-shrink-0"
        style={{ borderColor, backgroundColor: bgSecondary }}
      >
        <div className="flex items-center gap-3">
          <Users size={20} style={{ color: '#007acc' }} />
          <h1 className="text-lg font-semibold">User Management</h1>
        </div>
        <button
          onClick={loadUsers}
          disabled={loading}
          className="p-1 rounded transition-colors"
          style={{
            backgroundColor: bgTertiary,
            color: textSecondary,
            opacity: loading ? 0.5 : 1,
          }}
          title="Refresh"
        >
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      {/* Search Bar */}
      <div className="px-6 py-3 border-b" style={{ borderColor, backgroundColor: bgSecondary }}>
        <div className="relative">
          <Search size={16} className="absolute left-3 top-2.5" style={{ color: textSecondary }} />
          <input
            type="text"
            placeholder="Search users..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-8 pr-4 py-1.5 rounded text-sm border"
            style={{
              backgroundColor: bgPrimary,
              borderColor,
              color: textPrimary,
            }}
          />
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b" style={{ borderColor, backgroundColor: bgSecondary }}>
        {TABS.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className="px-4 py-3 flex items-center gap-2 text-sm border-b-2 transition-colors -mb-px"
            style={{
              borderColor: activeTab === tab.id ? '#007acc' : 'transparent',
              color: activeTab === tab.id ? '#007acc' : textSecondary,
              backgroundColor: activeTab === tab.id ? bgPrimary : 'transparent',
            }}
          >
            {tab.icon}
            {tab.label}
            <span
              className="ml-auto px-2 py-0.5 rounded text-xs font-medium"
              style={{
                backgroundColor: bgTertiary,
                color: textSecondary,
              }}
            >
              {users.filter(u => tab.statuses.includes(u.status as UserStatus)).length}
            </span>
          </button>
        ))}
      </div>

      {/* Error Message */}
      {error && (
        <div
          className="mx-6 mt-4 p-3 rounded flex items-start gap-3 text-sm"
          style={{
            backgroundColor: '#4d2c2c',
            color: '#f48771',
            borderLeft: '3px solid #f48771',
          }}
        >
          <AlertCircle size={16} className="flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-medium">Error</p>
            <p className="text-xs opacity-90">{error}</p>
          </div>
        </div>
      )}

      {/* Content */}
      <div className="flex-1 overflow-auto">
        {loading ? (
          <div className="flex items-center justify-center h-full">
            <div className="flex flex-col items-center gap-3">
              <Loader size={24} style={{ color: textSecondary }} className="animate-spin" />
              <p style={{ color: textSecondary }}>Loading users...</p>
            </div>
          </div>
        ) : filteredUsers.length === 0 ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <Users size={32} className="mx-auto mb-3" style={{ color: textSecondary, opacity: 0.5 }} />
              <p style={{ color: textSecondary }}>
                {searchQuery ? 'No users match your search.' : 'No users in this category.'}
              </p>
            </div>
          </div>
        ) : (
          <div className="divide-y" style={{ borderColor }}>
            {filteredUsers.map(user => (
              <UserRow
                key={user.id}
                user={user}
                activeTab={activeTab}
                isLoading={actionInProgress[user.id] || false}
                onApprove={() => handleApprove(user.id)}
                onReject={() => handleReject(user.id)}
                onDeactivate={() => handleDeactivate(user.id)}
                onReactivate={() => handleReactivate(user.id)}
                bgPrimary={bgPrimary}
                bgTertiary={bgTertiary}
                textPrimary={textPrimary}
                textSecondary={textSecondary}
                borderColor={borderColor}
                isDark={isDark}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

interface UserRowProps {
  user: User
  activeTab: TabType
  isLoading: boolean
  onApprove: () => void
  onReject: () => void
  onDeactivate: () => void
  onReactivate: () => void
  bgPrimary: string
  bgTertiary: string
  textPrimary: string
  textSecondary: string
  borderColor: string
  isDark: boolean
}

function UserRow({
  user,
  activeTab,
  isLoading,
  onApprove,
  onReject,
  onDeactivate,
  onReactivate,
  bgPrimary,
  bgTertiary,
  textSecondary,
}: UserRowProps) {
  const [showActions, setShowActions] = useState(false)

  const getStatusBadgeColor = (status: UserStatus) => {
    switch (status) {
      case 'pending':
        return { bg: '#4d3d1a', text: '#dcdcaa' }
      case 'approved':
        return { bg: '#1d3d1d', text: '#4ec9b0' }
      case 'rejected':
        return { bg: '#3d1d1d', text: '#f48771' }
      case 'deactivated':
        return { bg: '#3d2d1d', text: '#ce9178' }
      default:
        return { bg: bgTertiary, text: textSecondary }
    }
  }

  const statusColor = getStatusBadgeColor(user.status as UserStatus)

  return (
    <div
      className="px-6 py-4 hover:bg-opacity-50 transition-colors group relative"
      style={{ backgroundColor: bgPrimary }}
      onMouseEnter={() => setShowActions(true)}
      onMouseLeave={() => setShowActions(false)}
    >
      <div className="flex items-center justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3 mb-2">
            <div
              className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-semibold"
              style={{
                backgroundColor: '#007acc',
                color: 'white',
              }}
            >
              {user.display_name?.charAt(0).toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-medium truncate">{user.display_name || user.email}</p>
              <p className="text-xs truncate" style={{ color: textSecondary }}>
                {user.email}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span
              className="px-2 py-1 rounded"
              style={{
                backgroundColor: statusColor.bg,
                color: statusColor.text,
              }}
            >
              {user.status}
            </span>
            {user.is_admin && (
              <span
                className="px-2 py-1 rounded"
                style={{
                  backgroundColor: '#2d2d30',
                  color: '#dcdcaa',
              }}
              >
                Admin
              </span>
            )}
          </div>
        </div>

        {/* Actions */}
        {(showActions || isLoading) && (
          <div className="flex items-center gap-1">
            {isLoading && (
              <Loader size={16} className="animate-spin" style={{ color: textSecondary }} />
            )}
            {!isLoading && activeTab === 'pending' && (
              <>
                <ActionButton
                  icon={<UserCheck size={16} />}
                  tooltip="Approve"
                  onClick={onApprove}
                  color="#4ec9b0"
                  bgTertiary={bgTertiary}
                />
                <ActionButton
                  icon={<UserX size={16} />}
                  tooltip="Reject"
                  onClick={onReject}
                  color="#f48771"
                  bgTertiary={bgTertiary}
                />
              </>
            )}
            {!isLoading && activeTab === 'approved' && (
              <ActionButton
                icon={<Trash2 size={16} />}
                tooltip="Deactivate"
                onClick={onDeactivate}
                color="#f48771"
                bgTertiary={bgTertiary}
              />
            )}
            {!isLoading && activeTab === 'inactive' && user.status === 'deactivated' && (
              <ActionButton
                icon={<RotateCw size={16} />}
                tooltip="Reactivate"
                onClick={onReactivate}
                color="#4ec9b0"
                bgTertiary={bgTertiary}
              />
            )}
          </div>
        )}
      </div>
    </div>
  )
}

interface ActionButtonProps {
  icon: React.ReactNode
  tooltip: string
  onClick: () => void
  color: string
  bgTertiary: string
}

function ActionButton({ icon, tooltip, onClick, color, bgTertiary }: ActionButtonProps) {
  const [hovered, setHovered] = useState(false)

  return (
    <button
      onClick={onClick}
      title={tooltip}
      className="p-2 rounded transition-colors"
      style={{
        backgroundColor: hovered ? bgTertiary : 'transparent',
        color: color,
      }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      {icon}
    </button>
  )
}

function ShieldIcon(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      {...props}
    >
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
    </svg>
  )
}
