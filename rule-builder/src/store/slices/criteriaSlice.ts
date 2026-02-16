import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import criteriaService from '../../services/criteriaService'
import type { CriteriaClass } from '../../services/criteriaService'
import {
  saveCriteriaToStorage,
  clearCriteriaStorage,
} from '../persistence/criteriaStoragePersistence'

export interface CriteriaVersion {
  id: string
  class_name: string
  version_id: string
  description?: string
}

export interface SelectedItem {
  className: string
  versionId: string
}

export interface CriteriaTree {
  classes: CriteriaClass[]
  total_classes: number
  timestamp: string
}

interface CriteriaState {
  tree: CriteriaTree | null
  classes: CriteriaClass[]
  selectedVersion: SelectedItem | null
  isLoaded: boolean
  isLoading: boolean
  error: string | null
  lastFetched: number | null
  cacheExpiry: number
}

const initialState: CriteriaState = {
  tree: null,
  classes: [],
  selectedVersion: null,
  isLoaded: false,
  isLoading: false,
  error: null,
  lastFetched: null,
  cacheExpiry: 30 * 60 * 1000, // 30 minutes
}

// Helper: Check if cache is still valid
function isCacheValid(lastFetched: number | null, cacheExpiry: number): boolean {
  if (!lastFetched) return false
  const now = Date.now()
  const age = now - lastFetched
  return age < cacheExpiry
}

// Async thunk for fetching criteria tree with caching
export const fetchCriteriaTree = createAsyncThunk(
  'criteria/fetchTree',
  async (
    options: { forceRefresh?: boolean } = { forceRefresh: false },
    { getState, rejectWithValue }
  ) => {
    const state = getState() as any
    const { criteria } = state

    // Check cache validity (unless forced)
    if (
      !options.forceRefresh &&
      criteria.isLoaded &&
      isCacheValid(criteria.lastFetched, criteria.cacheExpiry)
    ) {
      // Return cached data with flag
      return {
        fromCache: true,
        data: criteria.tree || { classes: [], total_classes: 0, timestamp: '' }
      }
    }

    try {
      const tree = await criteriaService.fetchCriteriaTree()
      return {
        fromCache: false,
        data: tree
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to fetch criteria'
      return rejectWithValue(message)
    }
  }
)

export const criteriaSlice = createSlice({
  name: 'criteria',
  initialState,
  reducers: {
    setCriteriaTree: (state, action: PayloadAction<CriteriaTree>) => {
      state.tree = action.payload
      state.classes = action.payload.classes
      state.isLoaded = true
      state.lastFetched = Date.now()
      // Persist to localStorage
      saveCriteriaToStorage({
        tree: state.tree,
        classes: state.classes,
        selectedVersion: state.selectedVersion,
        isLoaded: state.isLoaded,
        lastFetched: state.lastFetched,
        cacheExpiry: state.cacheExpiry,
      })
    },
    setSelectedVersion: (state, action: PayloadAction<SelectedItem | null>) => {
      state.selectedVersion = action.payload
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload
    },
    clearCache: (state) => {
      state.tree = null
      state.classes = []
      state.isLoaded = false
      state.lastFetched = null
      state.error = null
      // Clear from localStorage
      clearCriteriaStorage()
    },
    resetCriteria: (state) => {
      Object.assign(state, initialState)
      // Clear from localStorage
      clearCriteriaStorage()
    },
    // Optimistic update: remove a class from the tree
    removeClass: (state, action: PayloadAction<string>) => {
      const className = action.payload
      state.classes = state.classes.filter(c => c.class_name !== className)
      if (state.tree) {
        state.tree.classes = state.classes
        state.tree.total_classes = state.classes.length
      }
      if (state.selectedVersion?.className === className) {
        state.selectedVersion = null
      }
      saveCriteriaToStorage({
        tree: state.tree, classes: state.classes,
        selectedVersion: state.selectedVersion,
        isLoaded: state.isLoaded, lastFetched: state.lastFetched,
        cacheExpiry: state.cacheExpiry,
      })
    },
    // Optimistic update: remove a version from a class
    removeVersion: (state, action: PayloadAction<{ className: string; versionId: string }>) => {
      const { className, versionId } = action.payload
      const cls = state.classes.find(c => c.class_name === className)
      if (cls) {
        cls.versions = cls.versions.filter((v: any) => v.version_id !== versionId)
        if (cls.versions.length === 0) {
          state.classes = state.classes.filter(c => c.class_name !== className)
        }
      }
      if (state.tree) {
        state.tree.classes = state.classes
        state.tree.total_classes = state.classes.length
      }
      if (state.selectedVersion?.className === className && state.selectedVersion?.versionId === versionId) {
        state.selectedVersion = null
      }
      saveCriteriaToStorage({
        tree: state.tree, classes: state.classes,
        selectedVersion: state.selectedVersion,
        isLoaded: state.isLoaded, lastFetched: state.lastFetched,
        cacheExpiry: state.cacheExpiry,
      })
    },
    // Optimistic update: rename a class
    renameClass: (state, action: PayloadAction<{ oldName: string; newName: string }>) => {
      const { oldName, newName } = action.payload
      const cls = state.classes.find(c => c.class_name === oldName)
      if (cls) {
        cls.class_name = newName
      }
      if (state.tree) {
        state.tree.classes = state.classes
      }
      if (state.selectedVersion?.className === oldName) {
        state.selectedVersion = { ...state.selectedVersion, className: newName }
      }
      saveCriteriaToStorage({
        tree: state.tree, classes: state.classes,
        selectedVersion: state.selectedVersion,
        isLoaded: state.isLoaded, lastFetched: state.lastFetched,
        cacheExpiry: state.cacheExpiry,
      })
    },
    // Optimistic update: activate a version
    activateVersion: (state, action: PayloadAction<{ className: string; versionId: string }>) => {
      const { className, versionId } = action.payload
      const cls = state.classes.find(c => c.class_name === className)
      if (cls) {
        for (const v of cls.versions as any[]) {
          if (v.version_id === versionId) {
            v.status = 'Active'
            v.active = true
          } else if (v.status === 'Active') {
            v.status = 'Inactive'
            v.active = false
          }
        }
      }
      if (state.tree) {
        state.tree.classes = state.classes
      }
      saveCriteriaToStorage({
        tree: state.tree, classes: state.classes,
        selectedVersion: state.selectedVersion,
        isLoaded: state.isLoaded, lastFetched: state.lastFetched,
        cacheExpiry: state.cacheExpiry,
      })
    },
    restoreFromStorage: (
      state,
      action: PayloadAction<{
        tree: CriteriaTree | null
        classes: CriteriaClass[]
        selectedVersion: SelectedItem | null
        isLoaded: boolean
        lastFetched: number | null
        cacheExpiry: number
      }>
    ) => {
      state.tree = action.payload.tree
      state.classes = action.payload.classes
      state.selectedVersion = action.payload.selectedVersion
      state.isLoaded = action.payload.isLoaded
      state.lastFetched = action.payload.lastFetched
      state.cacheExpiry = action.payload.cacheExpiry
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchCriteriaTree.pending, (state) => {
        state.isLoading = true
        state.error = null
      })
      .addCase(fetchCriteriaTree.fulfilled, (state, action) => {
        state.isLoading = false
        state.tree = action.payload.data
        state.classes = action.payload.data.classes
        state.isLoaded = true
        state.lastFetched = Date.now()
        state.error = null
        // Persist to localStorage
        saveCriteriaToStorage({
          tree: state.tree,
          classes: state.classes,
          selectedVersion: state.selectedVersion,
          isLoaded: state.isLoaded,
          lastFetched: state.lastFetched,
          cacheExpiry: state.cacheExpiry,
        })
      })
      .addCase(fetchCriteriaTree.rejected, (state, action) => {
        state.isLoading = false
        state.error = action.payload as string | null
      })
  },
})

export const {
  setCriteriaTree,
  setSelectedVersion,
  setError,
  clearCache,
  resetCriteria,
  restoreFromStorage,
  removeClass,
  removeVersion,
  renameClass,
  activateVersion: activateVersionAction,
} = criteriaSlice.actions

export default criteriaSlice.reducer
