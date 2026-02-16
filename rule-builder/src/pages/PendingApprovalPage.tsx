/**
 * Pending Approval Page
 * 
 * Full-screen message for users with pending approval status.
 */

import { AlertCircle, LogOut } from 'lucide-react'
import { useTheme } from '../hooks/useTheme'
import { useMsal, useAccount } from '@azure/msal-react'
import { GiElectric } from 'react-icons/gi'
import { clearTokens } from '../api/authClient'

export function PendingApprovalPage() {
  const { theme } = useTheme()
  const { instance, accounts } = useMsal()
  const account = useAccount(accounts[0] || {})

  const handleLogout = () => {
    // Clear all tokens and cache
    clearTokens()
    
    // Clear all localStorage
    localStorage.clear()
    
    // Clear all sessionStorage
    sessionStorage.clear()
    
    // Clear all IndexedDB (for MSAL cache)
    if (typeof indexedDB !== 'undefined') {
      indexedDB.databases?.().then((databases) => {
        databases.forEach((db) => {
          if (db.name) {
            indexedDB.deleteDatabase(db.name)
          }
        })
      }).catch(() => {
        // Ignore errors
      })
    }
    
    console.log('All cache and storage cleared')
    
    // Now logout from Entra ID
    instance.logoutRedirect()
  }

  return (
    <div className={`
      h-screen w-screen flex flex-col
      ${theme === 'dark' ? 'bg-gray-900' : 'bg-gray-50'}
    `}>
      {/* Header */}
      <header className={`
        h-10 flex items-center justify-between px-4 border-b flex-shrink-0
        ${theme === 'dark' 
          ? 'bg-gray-800 border-gray-700' 
          : 'bg-white border-gray-200'}
      `}>
        <div className="flex items-center gap-3 text-xs font-medium">
          <span className="font-bold text-red-500"><GiElectric size={16} /></span>
          <span className={theme === 'dark' ? 'text-gray-300' : 'text-gray-700'}>
            AP Intelligent Rule Engine
          </span>
        </div>

        {/* User Info and Logout */}
        {account && (
          <div className="flex items-center gap-2">
            <span
              className="px-3 py-1 text-xs rounded transition-colors"
              style={{
                backgroundColor: theme === 'dark' ? '#2d3748' : '#f7fafc',
                color: theme === 'dark' ? '#e2e8f0' : '#1a202c',
              }}
            >
              {account.name || account.username}
            </span>
            <button
              onClick={handleLogout}
              className="p-1 rounded transition-colors flex items-center gap-1"
              style={{
                color: theme === 'dark' ? '#a0aec0' : '#718096',
                backgroundColor: 'transparent',
              }}
              onMouseOver={(e) => {
                e.currentTarget.style.backgroundColor = theme === 'dark' ? '#2d3748' : '#edf2f7'
              }}
              onMouseOut={(e) => {
                e.currentTarget.style.backgroundColor = 'transparent'
              }}
              title="Logout"
            >
              <LogOut size={16} />
            </button>
          </div>
        )}
      </header>

      {/* Centered Message */}
      <div className="flex-1 flex items-center justify-center">
        <div className="max-w-md w-full mx-auto px-6">
          <div className={`
            flex flex-col items-center gap-4 p-8 rounded-lg
            ${theme === 'dark' 
              ? 'bg-gray-800 border border-gray-700' 
              : 'bg-white border border-gray-200'}
          `}>
            <AlertCircle 
              size={48} 
              className={theme === 'dark' ? 'text-amber-400' : 'text-amber-500'}
            />
            
            <h1 className={`
              text-xl font-bold text-center
              ${theme === 'dark' ? 'text-gray-100' : 'text-gray-900'}
            `}>
              Account Pending Approval
            </h1>
            
            <p className={`
              text-center leading-relaxed
              ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}
            `}>
              Your account is pending admin approval. You have limited access until approved. 
              <br />
              <br />
              Please contact your administrator if you need immediate access.
            </p>

            <div className={`
              mt-6 w-full p-4 rounded text-sm text-center
              ${theme === 'dark' 
                ? 'bg-gray-700 text-gray-300' 
                : 'bg-gray-100 text-gray-700'}
            `}>
              Status: <span className="font-semibold">Pending Approval</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
