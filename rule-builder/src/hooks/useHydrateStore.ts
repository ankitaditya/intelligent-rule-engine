/**
 * useHydrateStore Hook
 * Hydrates Redux store from localStorage on app initialization
 */

import { useEffect } from 'react'
import { useAppDispatch } from '../store/hooks'
import { restoreFromStorage } from '../store/slices'
import {
  loadCriteriaFromStorage,
  isCachedDataValid,
  setupStorageListener,
} from '../store/persistence/criteriaStoragePersistence'

/**
 * Hook to hydrate Redux store from localStorage
 * Should be called once on app startup (in root component)
 */
export function useHydrateStore(): boolean {
  const dispatch = useAppDispatch()

  useEffect(() => {
    // Load criteria from localStorage
    const storedCriteria = loadCriteriaFromStorage()

    if (storedCriteria) {
      // Check if cache is still valid
      const isValid = isCachedDataValid(storedCriteria.lastFetched, storedCriteria.cacheExpiry)

      if (isValid) {
        // Restore from localStorage
        dispatch(
          restoreFromStorage({
            tree: storedCriteria.tree,
            classes: storedCriteria.classes,
            selectedVersion: storedCriteria.selectedVersion,
            isLoaded: storedCriteria.isLoaded,
            lastFetched: storedCriteria.lastFetched,
            cacheExpiry: storedCriteria.cacheExpiry,
          })
        )
        console.info('Criteria hydrated from localStorage')
      } else {
        console.info('Criteria cache expired, will refresh from API')
      }
    }

    // Setup listener for cross-tab cache invalidation
    const unsubscribe = setupStorageListener(() => {
      console.info('Cache invalidated from another tab')
      // Could dispatch clearCache() here if needed
    })

    return unsubscribe
  }, [dispatch])

  return true
}
