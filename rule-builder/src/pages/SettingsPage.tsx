/**
 * SettingsPage Component
 * Main settings page combining cache settings and API key management
 */

import React, { useState } from 'react'
import { Settings as SettingsIcon, RotateCcw, Key } from 'lucide-react'
import { useTheme } from '../hooks/useTheme'
import { CacheSettings } from '../components/CacheSettings'
import { ApiKeySettings } from '../components/ApiKeySettings'

type SettingsTab = 'cache' | 'api-keys'

export function SettingsPage() {
  const { colors } = useTheme()
  const [activeTab, setActiveTab] = useState<SettingsTab>('cache')

  const tabs: Array<{ id: SettingsTab; label: string; icon: React.ReactNode }> = [
    { id: 'cache', label: 'Cache Management', icon: <RotateCcw size={16} /> },
    { id: 'api-keys', label: 'API Keys', icon: <Key size={16} /> },
  ]

  return (
    <div
      className="h-full w-full flex flex-col overflow-hidden"
      style={{ backgroundColor: colors.bgPrimary }}
    >
      {/* Header */}
      <div
        className="flex-shrink-0 border-b px-6 py-4"
        style={{
          borderColor: colors.border,
          backgroundColor: colors.bgSecondary,
        }}
      >
        <div className="flex items-center gap-3 mb-4">
          <SettingsIcon size={24} style={{ color: colors.brandRed }} />
          <div>
            <h1 className="text-2xl font-bold" style={{ color: colors.textPrimary }}>
              Settings
            </h1>
            <p className="text-sm" style={{ color: colors.textSecondary }}>
              Manage application settings, cache, and API credentials
            </p>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-2" style={{ borderBottomColor: colors.border }}>
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className="flex items-center gap-2 px-4 py-2 rounded-t text-sm font-medium transition-all"
              style={{
                backgroundColor: activeTab === tab.id ? colors.bgPrimary : 'transparent',
                color: activeTab === tab.id ? colors.textPrimary : colors.textSecondary,
                borderBottom: activeTab === tab.id ? `2px solid ${colors.brandRed}` : '1px solid transparent',
                marginBottom: activeTab === tab.id ? '-1px' : '0',
              }}
              onMouseOver={(e) => {
                if (activeTab !== tab.id) {
                  e.currentTarget.style.backgroundColor = colors.bgTertiary
                }
              }}
              onMouseOut={(e) => {
                if (activeTab !== tab.id) {
                  e.currentTarget.style.backgroundColor = 'transparent'
                }
              }}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Content */}
      <div
        className="flex-1 overflow-auto"
        style={{
          backgroundColor: colors.bgPrimary,
        }}
      >
        {/* Cache Settings Tab */}
        {activeTab === 'cache' && (
          <div className="animate-fadeIn">
            <CacheSettings />
          </div>
        )}

        {/* API Keys Tab */}
        {activeTab === 'api-keys' && (
          <div className="animate-fadeIn">
            <ApiKeySettings />
          </div>
        )}
      </div>

      {/* Footer Info */}
      <div
        className="flex-shrink-0 border-t px-6 py-3 text-xs"
        style={{
          borderColor: colors.border,
          backgroundColor: colors.bgSecondary,
          color: colors.textSecondary,
        }}
      >
        <p>
          💡 <strong>Tip:</strong> Settings are stored locally in your browser. Changes sync in real-time.
        </p>
      </div>
    </div>
  )
}

export default SettingsPage
