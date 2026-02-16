import { createSlice } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import type { RuleNode } from '../../components/queryBuilder/types'
import type { RuleTemplate } from '../../utils/ruleTemplates'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
}

interface RuleAssistantState {
  messages: Message[]
  currentRule: RuleNode | null
  isLoading: boolean
  error: string | null
  generatedRules: Record<string, RuleNode>
  templates: RuleTemplate[]
  templatesCached: boolean
}

const initialState: RuleAssistantState = {
  messages: [],
  currentRule: null,
  isLoading: false,
  error: null,
  generatedRules: {},
  templates: [],
  templatesCached: false,
}

export const ruleAssistantSlice = createSlice({
  name: 'ruleAssistant',
  initialState,
  reducers: {
    addMessage: (state, action: PayloadAction<Message>) => {
      state.messages.push(action.payload)
    },
    setCurrentRule: (state, action: PayloadAction<RuleNode | null>) => {
      state.currentRule = action.payload
    },
    setLoading: (state, action: PayloadAction<boolean>) => {
      state.isLoading = action.payload
    },
    setError: (state, action: PayloadAction<string | null>) => {
      state.error = action.payload
    },
    clearHistory: (state) => {
      state.messages = []
      state.currentRule = null
      state.error = null
    },
    setGeneratedRule: (
      state,
      action: PayloadAction<{ id: string; rule: RuleNode }>
    ) => {
      state.generatedRules[action.payload.id] = action.payload.rule
    },
    setTemplates: (state, action: PayloadAction<RuleTemplate[]>) => {
      state.templates = action.payload
      state.templatesCached = true
    },
  },
})

export const {
  addMessage,
  setCurrentRule,
  setLoading,
  setError,
  clearHistory,
  setGeneratedRule,
  setTemplates,
} = ruleAssistantSlice.actions
export default ruleAssistantSlice.reducer
