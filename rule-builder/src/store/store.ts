import { configureStore } from '@reduxjs/toolkit'
import uiReducer from './slices/uiSlice'
import ruleBuilderReducer from './slices/ruleBuilderSlice'
import ruleAssistantReducer from './slices/ruleAssistantSlice'
import criteriaReducer from './slices/criteriaSlice'

export const store = configureStore({
  reducer: {
    ui: uiReducer,
    ruleBuilder: ruleBuilderReducer,
    ruleAssistant: ruleAssistantReducer,
    criteria: criteriaReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: [],
        ignoredPaths: [
          'ruleAssistant.messages',
          'ruleBuilder.savedAt',
          'criteria.lastFetched',
        ],
      },
    }),
})

export type RootState = ReturnType<typeof store.getState>
export type AppDispatch = typeof store.dispatch
