import { createSlice } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import type { QueryGroup } from '../../components/queryBuilder/types'

interface RuleBuilderState {
  queryGroup: QueryGroup | null
  errors: string[]
  successMessage: string | null
  isSaved: boolean
  savedAt: Date | null
}

const initialState: RuleBuilderState = {
  queryGroup: null,
  errors: [],
  successMessage: null,
  isSaved: false,
  savedAt: null,
}

export const ruleBuilderSlice = createSlice({
  name: 'ruleBuilder',
  initialState,
  reducers: {
    setQueryGroup: (state, action: PayloadAction<QueryGroup | null>) => {
      state.queryGroup = action.payload
    },
    addError: (state, action: PayloadAction<string>) => {
      state.errors.push(action.payload)
    },
    clearErrors: (state) => {
      state.errors = []
    },
    setSaved: (state, action: PayloadAction<boolean>) => {
      state.isSaved = action.payload
      if (action.payload) {
        state.savedAt = new Date()
      }
    },
    setSuccessMessage: (state, action: PayloadAction<string | null>) => {
      state.successMessage = action.payload
    },
  },
})

export const {
  setQueryGroup,
  addError,
  clearErrors,
  setSaved,
  setSuccessMessage,
} = ruleBuilderSlice.actions
export default ruleBuilderSlice.reducer
