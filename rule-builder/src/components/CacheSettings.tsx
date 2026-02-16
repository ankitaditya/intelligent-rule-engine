/**
 * CacheSettings Component
 * Display cache status and provide manual clear button
 */

import React, { useState, useEffect } from 'react'
import { Trash2, RefreshCw } from 'lucide-react'
import { useAppDispatch, useAppSelector } from '../store/hooks'
import { clearCache } from '../store/slices'
import type { RootState } from '../store/store'
import {
  getCriteriaStorageInfo,
  clearCriteriaStorage,
} from '../store/persistence/criteriaStoragePersistence'
import './cacheSettings.css'

export const CacheSettings: React.FC = () => {
  const dispatch = useAppDispatch()
  const { isLoaded, lastFetched, cacheExpiry } = useAppSelector((state: RootState) => state.criteria)
  const [storageInfo, setStorageInfo] = useState({ sizeBytes: 0, sizeKB: '0 KB' })
  const [cacheAge, setCacheAge] = useState<string>('')

  // Update cache age every second
  useEffect(() => {
    const updateAge = () => {
      if (!lastFetched) {
        setCacheAge('')
        return
      }

      const now = Date.now()
      const age = now - lastFetched
      const seconds = Math.floor(age / 1000)
      const minutes = Math.floor(seconds / 60)
      const hours = Math.floor(minutes / 60)

      if (hours > 0) {
        setCacheAge(`${hours}h ${minutes % 60}m ago`)
      } else if (minutes > 0) {
        setCacheAge(`${minutes}m ${seconds % 60}s ago`)
      } else {
        setCacheAge(`${seconds}s ago`)
      }
    }

    updateAge()
    const interval = setInterval(updateAge, 1000)
    return () => clearInterval(interval)
  }, [lastFetched])

  // Get storage info on mount and when cache changes
  useEffect(() => {
    const info = getCriteriaStorageInfo()
    setStorageInfo(info)
  }, [isLoaded, lastFetched])

  const handleClearCache = () => {
    if (
      window.confirm(
        'Are you sure you want to clear the criteria cache? You will need to wait for the API to refresh it.'
      )
    ) {
      dispatch(clearCache())
      clearCriteriaStorage()
      setStorageInfo({ sizeBytes: 0, sizeKB: '0 KB' })
    }
  }

  const formatExpiry = (ms: number) => {
    const minutes = Math.floor(ms / 60000)
    return `${minutes} minutes`
  }

  const isCacheValid =
    lastFetched && lastFetched + cacheExpiry > Date.now()

  return (
    <div className="cache-settings">
      <div className="cache-settings-card">
        <h3 className="cache-settings-title">
          <RefreshCw size={16} />
          Cache Status
        </h3>

        <div className="cache-settings-grid">
          {/* Cache Loaded */}
          <div className="cache-setting-item">
            <span className="label">Cache Loaded</span>
            <span className={`value ${isLoaded ? 'active' : 'inactive'}`}>
              {isLoaded ? '✓ Yes' : '✗ No'}
            </span>
          </div>

          {/* Cache Age */}
          {cacheAge && (
            <div className="cache-setting-item">
              <span className="label">Last Updated</span>
              <span className="value">{cacheAge}</span>
            </div>
          )}

          {/* Cache Valid */}
          <div className="cache-setting-item">
            <span className="label">Cache Valid</span>
            <span className={`value ${isCacheValid ? 'active' : 'inactive'}`}>
              {isCacheValid ? '✓ Yes' : '✗ Expired'}
            </span>
          </div>

          {/* Cache Duration */}
          <div className="cache-setting-item">
            <span className="label">Cache Duration</span>
            <span className="value">{formatExpiry(cacheExpiry)}</span>
          </div>

          {/* Storage Size */}
          <div className="cache-setting-item">
            <span className="label">Storage Used</span>
            <span className="value">{storageInfo.sizeKB}</span>
          </div>
        </div>

        {/* Clear Cache Button */}
        <button
          className="cache-clear-btn"
          onClick={handleClearCache}
          title="Clear cache and refresh from API"
        >
          <Trash2 size={16} />
          Clear Cache & Refresh
        </button>

        <p className="cache-settings-hint">
          💡 Clearing the cache will force a fresh API call on next load. Cached criteria
          persists across page refreshes for {formatExpiry(cacheExpiry)}.
        </p>
      </div>
    </div>
  )
}
