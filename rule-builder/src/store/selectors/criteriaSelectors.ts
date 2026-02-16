import type { RootState } from '../store'

// Select entire criteria state
export const selectCriteriaState = (state: RootState) => state.criteria

// Select criteria tree
export const selectCriteriaTree = (state: RootState) => state.criteria.tree

// Select flat classes array
export const selectCriteriaClasses = (state: RootState) => state.criteria.classes

// Select loading state
export const selectCriteriaIsLoading = (state: RootState) => state.criteria.isLoading

// Select loaded state
export const selectCriteriaIsLoaded = (state: RootState) => state.criteria.isLoaded

// Select error
export const selectCriteriaError = (state: RootState) => state.criteria.error

// Select selected version
export const selectSelectedVersion = (state: RootState) => state.criteria.selectedVersion

// Select last fetched timestamp
export const selectCriteriaLastFetched = (state: RootState) => state.criteria.lastFetched

// Select cache expiry duration
export const selectCriteriaCacheExpiry = (state: RootState) => state.criteria.cacheExpiry

// Check if cache is valid
export const selectIsCacheValid = (state: RootState): boolean => {
  const { lastFetched, cacheExpiry } = state.criteria
  if (!lastFetched) return false
  const now = Date.now()
  const age = now - lastFetched
  return age < cacheExpiry
}
