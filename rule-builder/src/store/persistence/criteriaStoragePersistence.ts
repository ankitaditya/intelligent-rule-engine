/**
 * Criteria Storage Persistence
 * Handles localStorage persistence for criteria cache
 */

import type { CriteriaTree, SelectedItem } from '../slices/criteriaSlice'

const STORAGE_KEY = 'app_criteria_cache'
const STORAGE_VERSION = 1

export interface StoredCriteriaState {
  version: number
  tree: CriteriaTree | null
  classes: any[]
  selectedVersion: SelectedItem | null
  isLoaded: boolean
  lastFetched: number | null
  cacheExpiry: number
  savedAt: number
}

/**
 * Save criteria state to localStorage
 */
export function saveCriteriaToStorage(state: {
  tree: CriteriaTree | null
  classes: any[]
  selectedVersion: SelectedItem | null
  isLoaded: boolean
  lastFetched: number | null
  cacheExpiry: number
}): void {
  try {
    const storedState: StoredCriteriaState = {
      version: STORAGE_VERSION,
      ...state,
      savedAt: Date.now(),
    }

    localStorage.setItem(STORAGE_KEY, JSON.stringify(storedState))
  } catch (error) {
    // Fail silently - localStorage might be full or disabled
    console.warn('Failed to save criteria to localStorage:', error)
  }
}

/**
 * Load criteria state from localStorage
 * Returns null if not found, corrupted, or expired
 */
export function loadCriteriaFromStorage(): StoredCriteriaState | null {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (!stored) return null

    const parsed: StoredCriteriaState = JSON.parse(stored)

    // Validate version
    if (parsed.version !== STORAGE_VERSION) {
      console.warn('Criteria storage version mismatch, clearing cache')
      clearCriteriaStorage()
      return null
    }

    // Check if data is corrupted (missing required fields)
    if (!parsed.hasOwnProperty('savedAt') || !parsed.hasOwnProperty('lastFetched')) {
      console.warn('Criteria storage corrupted, clearing cache')
      clearCriteriaStorage()
      return null
    }

    return parsed
  } catch (error) {
    console.warn('Failed to load criteria from localStorage:', error)
    return null
  }
}

/**
 * Check if cached data is still valid based on TTL
 */
export function isCachedDataValid(
  lastFetched: number | null,
  cacheExpiry: number
): boolean {
  if (!lastFetched) return false

  const now = Date.now()
  const age = now - lastFetched

  return age < cacheExpiry
}

/**
 * Clear criteria storage
 */
export function clearCriteriaStorage(): void {
  try {
    localStorage.removeItem(STORAGE_KEY)
  } catch (error) {
    console.warn('Failed to clear criteria from localStorage:', error)
  }
}

/**
 * Get storage size info (for debugging)
 */
export function getCriteriaStorageInfo(): { sizeBytes: number; sizeKB: string } {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (!stored) return { sizeBytes: 0, sizeKB: '0 KB' }

    const sizeBytes = new Blob([stored]).size
    const sizeKB = (sizeBytes / 1024).toFixed(2)

    return { sizeBytes, sizeKB: `${sizeKB} KB` }
  } catch (error) {
    console.warn('Failed to get criteria storage size:', error)
    return { sizeBytes: 0, sizeKB: '0 KB' }
  }
}

/**
 * Listen for storage changes from other tabs
 * Clears local cache if another tab modifies it
 */
export function setupStorageListener(onInvalidate: () => void): () => void {
  const handleStorageChange = (event: StorageEvent) => {
    if (event.key === STORAGE_KEY) {
      // If another tab cleared the cache, invalidate locally
      if (event.newValue === null) {
        console.info('Criteria cache invalidated from another tab')
        onInvalidate()
      } else {
        // Another tab modified the cache
        // For now, just log it (could implement full sync if needed)
        console.info('Criteria cache updated from another tab')
      }
    }
  }

  window.addEventListener('storage', handleStorageChange)

  // Return cleanup function
  return () => {
    window.removeEventListener('storage', handleStorageChange)
  }
}
