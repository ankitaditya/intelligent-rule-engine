/**
 * ApiKeySettings Component
 * Manage API keys for authentication - generate, display, delete, and copy
 * Now uses backend API for key management
 */

import React, { useState, useEffect } from 'react'
import { Copy, Trash2, Plus, Eye, EyeOff, AlertCircle, Check, Loader } from 'lucide-react'
import { useTheme } from '../hooks/useTheme'
import { ApiKeyService } from '../services/apiKeyService'
import './apiKeySettings.css'

interface ApiKey {
  id: string
  name: string
  key?: string // Only set for newly created keys
  created: string
  expires_at?: string | null
  lastUsed?: string | null
  hidden?: boolean
}

export const ApiKeySettings: React.FC = () => {
  const { colors } = useTheme()
  const [apiKeys, setApiKeys] = useState<ApiKey[]>([])
  const [newKeyName, setNewKeyName] = useState('')
  const [expiresInDays, setExpiresInDays] = useState<number | null>(null)
  const [showNewKey, setShowNewKey] = useState<string | null>(null)
  const [copied, setCopied] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Load API keys from backend on mount
  useEffect(() => {
    loadApiKeys()
  }, [])

  const loadApiKeys = async () => {
    try {
      setLoading(true)
      setError(null)
      const keys = await ApiKeyService.listApiKeys()
      setApiKeys(keys.map(k => ({
        id: k.id,
        name: k.name,
        created: k.created_at,
        expires_at: k.expires_at,
        lastUsed: k.last_used,
        hidden: true // Always hide existing keys
      })))
    } catch (err) {
      console.error('Failed to load API keys:', err)
      setError('Failed to load API keys. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateKey = async () => {
    if (!newKeyName.trim()) {
      setError('Please enter a name for the API key')
      return
    }

    try {
      setLoading(true)
      setError(null)
      const response = await ApiKeyService.createApiKey(newKeyName, expiresInDays)
      
      // Create display object with the new key
      const newKey: ApiKey = {
        id: response.id,
        name: response.name,
        key: response.key, // Store the plain key temporarily
        created: response.created_at,
        expires_at: undefined, // Will be set by server
        hidden: false
      }

      setApiKeys([newKey, ...apiKeys])
      setShowNewKey(response.id)
      setNewKeyName('')
      setExpiresInDays(null)
    } catch (err) {
      console.error('Failed to create API key:', err)
      setError('Failed to create API key. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleDeleteKey = async (id: string) => {
    if (deletingId === id) {
      // Confirm delete
      try {
        setLoading(true)
        setError(null)
        await ApiKeyService.deleteApiKey(id)
        setApiKeys(apiKeys.filter(k => k.id !== id))
        setDeletingId(null)
        setShowNewKey(null)
      } catch (err) {
        console.error('Failed to delete API key:', err)
        setError('Failed to delete API key. Please try again.')
      } finally {
        setLoading(false)
      }
    } else {
      // First click - show confirmation
      setDeletingId(id)
    }
  }

  const handleCopyKey = (key: string, keyId: string) => {
    navigator.clipboard.writeText(key).then(() => {
      setCopied(keyId)
      setTimeout(() => setCopied(null), 2000)
    })
  }

  const toggleKeyVisibility = (id: string) => {
    setApiKeys(apiKeys.map(k => 
      k.id === id ? { ...k, hidden: !k.hidden } : k
    ))
  }

  const maskKey = (key: string): string => {
    if (key.length <= 8) return key
    return key.substring(0, 8) + '•'.repeat(key.length - 16) + key.substring(key.length - 8)
  }

  const formatDate = (dateString: string): string => {
    const date = new Date(dateString)
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }

  const getExpiryStatus = (expiresAt?: string | null): { daysRemaining: number | null; status: 'expired' | 'expiring-soon' | 'valid' | 'perpetual' } => {
    if (!expiresAt) return { daysRemaining: null, status: 'perpetual' }
    
    const now = new Date()
    const expiryDate = new Date(expiresAt)
    const daysRemaining = Math.ceil((expiryDate.getTime() - now.getTime()) / (1000 * 60 * 60 * 24))
    
    if (daysRemaining < 0) return { daysRemaining, status: 'expired' }
    if (daysRemaining <= 7) return { daysRemaining, status: 'expiring-soon' }
    return { daysRemaining, status: 'valid' }
  }

  const getExpiryBadgeColor = (status: 'expired' | 'expiring-soon' | 'valid' | 'perpetual'): string => {
    switch (status) {
      case 'expired': return 'rgba(239, 68, 68, 0.1)' // Red
      case 'expiring-soon': return 'rgba(245, 158, 11, 0.1)' // Amber
      case 'valid': return 'rgba(34, 197, 94, 0.1)' // Green
      case 'perpetual': return 'rgba(59, 130, 246, 0.1)' // Blue
    }
  }

  const getExpiryBadgeTextColor = (status: 'expired' | 'expiring-soon' | 'valid' | 'perpetual'): string => {
    switch (status) {
      case 'expired': return '#fca5a5'
      case 'expiring-soon': return '#fbbf24'
      case 'valid': return '#86efac'
      case 'perpetual': return '#93c5fd'
    }
  }

  return (
    <div className="api-key-settings">
      <div className="api-key-card">
        <h3 className="api-key-title">
          <Plus size={16} />
          API Keys
        </h3>

        {/* Create New Key Section */}
        <div className="api-key-create-section">
          <p className="api-key-description">
            Create API keys to authenticate requests to the rule engine API endpoints. Keys are stored securely on the server.
          </p>

          {error && (
            <div className="api-key-warning" style={{ backgroundColor: 'rgba(239, 68, 68, 0.1)' }}>
              <AlertCircle size={14} style={{ color: '#ef4444' }} />
              <p style={{ color: '#fca5a5' }}>
                {error}
              </p>
            </div>
          )}

          <div className="api-key-input-group">
            <input
              type="text"
              value={newKeyName}
              onChange={(e) => setNewKeyName(e.target.value)}
              placeholder="Key name (e.g., Development, Production)"
              className="api-key-input"
              onKeyPress={(e) => e.key === 'Enter' && !loading && handleCreateKey()}
              disabled={loading}
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
                borderColor: colors.border,
                opacity: loading ? 0.6 : 1,
                flex: 1
              }}
            />
            <select
              value={expiresInDays ?? ''}
              onChange={(e) => setExpiresInDays(e.target.value ? parseInt(e.target.value) : null)}
              disabled={loading}
              style={{
                backgroundColor: colors.bgSecondary,
                color: colors.textPrimary,
                borderColor: colors.border,
                padding: '0.5rem 0.75rem',
                borderRadius: '0.375rem',
                border: `1px solid ${colors.border}`,
                fontSize: '0.875rem',
                cursor: loading ? 'not-allowed' : 'pointer',
                opacity: loading ? 0.6 : 1
              }}
            >
              <option value="">Never expires</option>
              <option value="1">1 day</option>
              <option value="7">7 days</option>
              <option value="30">30 days</option>
              <option value="90">90 days</option>
              <option value="365">1 year</option>
            </select>
            <button
              onClick={handleCreateKey}
              disabled={loading}
              className="api-key-create-btn"
              style={{
                backgroundColor: colors.brandRed,
                color: 'white',
                opacity: loading ? 0.6 : 1,
                cursor: loading ? 'not-allowed' : 'pointer'
              }}
              onMouseOver={(e) => {
                if (!loading) e.currentTarget.style.opacity = '0.9'
              }}
              onMouseOut={(e) => {
                if (!loading) e.currentTarget.style.opacity = '1'
              }}
            >
              {loading ? <Loader size={16} className="animate-spin" /> : <Plus size={16} />}
              {loading ? 'Creating...' : 'Create Key'}
            </button>
          </div>

          {/* Security Warning */}
          <div className="api-key-warning" style={{ backgroundColor: 'rgba(34, 197, 94, 0.1)' }}>
            <Check size={14} style={{ color: '#22c55e' }} />
            <p style={{ color: '#86efac' }}>
              ✓ API keys are stored securely on the server and synchronized across your devices
            </p>
          </div>
        </div>

        {/* Existing Keys List */}
        {apiKeys.length > 0 && (
          <div className="api-key-list">
            <h4 className="api-key-list-title" style={{ color: colors.textSecondary }}>
              Active Keys ({apiKeys.length})
            </h4>

            {apiKeys.map((apiKey) => (
              <div
                key={apiKey.id}
                className="api-key-item"
                style={{
                  backgroundColor: colors.bgSecondary,
                  borderColor: colors.border
                }}
              >
                {/* Key Header */}
                <div className="api-key-item-header">
                  <div className="api-key-item-name">
                    <span style={{ color: colors.textPrimary }} className="font-mono text-sm">
                      {apiKey.name}
                    </span>
                    <span style={{ color: colors.textSecondary }} className="text-xs">
                      Created {formatDate(apiKey.created)}
                      {apiKey.lastUsed && ` • Last used ${formatDate(apiKey.lastUsed)}`}
                    </span>
                    
                    {/* Expiry Status Badge */}
                    {(() => {
                      const { daysRemaining, status } = getExpiryStatus(apiKey.expires_at)
                      if (status === 'perpetual') {
                        return (
                          <div style={{ marginTop: '0.25rem', padding: '0.25rem 0.5rem', backgroundColor: getExpiryBadgeColor(status), borderRadius: '0.25rem', fontSize: '0.75rem', color: getExpiryBadgeTextColor(status) }}>
                            ∞ Never expires
                          </div>
                        )
                      }
                      if (status === 'expired') {
                        return (
                          <div style={{ marginTop: '0.25rem', padding: '0.25rem 0.5rem', backgroundColor: getExpiryBadgeColor(status), borderRadius: '0.25rem', fontSize: '0.75rem', color: getExpiryBadgeTextColor(status) }}>
                            ⚠ Expired
                          </div>
                        )
                      }
                      return (
                        <div style={{ marginTop: '0.25rem', padding: '0.25rem 0.5rem', backgroundColor: getExpiryBadgeColor(status), borderRadius: '0.25rem', fontSize: '0.75rem', color: getExpiryBadgeTextColor(status) }}>
                          {status === 'expiring-soon' ? '⏱' : '✓'} Expires in {daysRemaining} day{daysRemaining !== 1 ? 's' : ''} ({formatDate(apiKey.expires_at!)})
                        </div>
                      )
                    })()}
                  </div>

                  {/* Action Buttons */}
                  <div className="api-key-item-actions">
                    {apiKey.key && (
                      <button
                        onClick={() => toggleKeyVisibility(apiKey.id)}
                        className="api-key-action-btn"
                        title={apiKey.hidden ? 'Show key' : 'Hide key'}
                        style={{ color: colors.textSecondary }}
                      >
                        {apiKey.hidden ? <Eye size={16} /> : <EyeOff size={16} />}
                      </button>
                    )}

                    {apiKey.key && (
                      <button
                        onClick={() => handleCopyKey(apiKey.key!, apiKey.id)}
                        className="api-key-action-btn"
                        title="Copy key"
                        style={{
                          color: copied === apiKey.id ? '#22c55e' : colors.textSecondary
                        }}
                      >
                        {copied === apiKey.id ? <Check size={16} /> : <Copy size={16} />}
                      </button>
                    )}

                    <button
                      onClick={() => handleDeleteKey(apiKey.id)}
                      disabled={loading}
                      className="api-key-action-btn api-key-delete-btn"
                      title={deletingId === apiKey.id ? 'Confirm delete' : 'Delete key'}
                      style={{
                        color: deletingId === apiKey.id ? '#ef4444' : colors.textSecondary,
                        opacity: loading ? 0.6 : 1,
                        cursor: loading ? 'not-allowed' : 'pointer'
                      }}
                    >
                      {loading ? <Loader size={16} className="animate-spin" /> : <Trash2 size={16} />}
                    </button>
                  </div>
                </div>

                {/* Key Display - only show for newly created keys */}
                {apiKey.key && (
                  <div className="api-key-item-display">
                    <code
                      style={{
                        backgroundColor: colors.bgPrimary,
                        color: colors.textPrimary,
                        borderColor: colors.border
                      }}
                      className="api-key-display-code"
                    >
                      {apiKey.hidden ? maskKey(apiKey.key) : apiKey.key}
                    </code>
                  </div>
                )}

                {/* Delete Confirmation */}
                {deletingId === apiKey.id && (
                  <div className="api-key-delete-warning" style={{ backgroundColor: 'rgba(239, 68, 68, 0.1)' }}>
                    <AlertCircle size={14} style={{ color: '#ef4444' }} />
                    <p style={{ color: '#fca5a5' }}>
                      Click delete again to confirm. This cannot be undone.
                    </p>
                  </div>
                )}

                {/* Show new key message */}
                {showNewKey === apiKey.id && apiKey.key && (
                  <div className="api-key-new-message" style={{ backgroundColor: 'rgba(34, 197, 94, 0.1)' }}>
                    <Check size={14} style={{ color: '#22c55e' }} />
                    <p style={{ color: '#86efac' }}>
                      New key created! Copy it now - it won't be displayed again.
                    </p>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Empty State */}
        {apiKeys.length === 0 && (
          <div className="api-key-empty" style={{ color: colors.textSecondary }}>
            <p>No API keys yet. Create one to get started!</p>
          </div>
        )}

        {/* Usage Example Section */}
        <div className="api-key-usage">
          <h4 className="api-key-usage-title" style={{ color: colors.textSecondary }}>
            📖 Usage Example
          </h4>

          <p style={{ color: colors.textSecondary, fontSize: '0.875rem', marginBottom: '0.75rem' }}>
            Use your API key in the Authorization header:
          </p>

          <code
            className="api-key-usage-code"
            style={{
              backgroundColor: colors.bgPrimary,
              color: colors.textPrimary,
              borderColor: colors.border
            }}
          >
            curl -X POST http://localhost:8001/api/v1/criteria/rename \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d {'{'}
    "new_class_name": "new.category"
  {'}'}
          </code>

          <button
            onClick={() => {
              const example = `curl -X POST http://localhost:8001/api/v1/criteria/rename \\\n  -H "Authorization: Bearer YOUR_API_KEY" \\\n  -H "Content-Type: application/json" \\\n  -d '{"new_class_name": "new.category"}'`
              navigator.clipboard.writeText(example)
              alert('Example copied to clipboard!')
            }}
            className="api-key-copy-example-btn"
            style={{
              backgroundColor: colors.bgSecondary,
              color: colors.textPrimary,
              borderColor: colors.border
            }}
          >
            <Copy size={14} />
            Copy Example
          </button>
        </div>
      </div>
    </div>
  )
}
