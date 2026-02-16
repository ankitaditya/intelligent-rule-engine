import { createSlice } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'

export type ActiveTab = 'json' | 'visual' | 'ai'
export type Theme = 'light' | 'dark' | 'auto'

interface UIState {
  activeTab: ActiveTab
  theme: Theme
  sidebarOpen: boolean
}

const initialState: UIState = {
  activeTab: 'json',
  theme: 'auto',
  sidebarOpen: true,
}

export const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    setActiveTab: (state, action: PayloadAction<ActiveTab>) => {
      state.activeTab = action.payload
    },
    setTheme: (state, action: PayloadAction<Theme>) => {
      state.theme = action.payload
    },
    setSidebarOpen: (state, action: PayloadAction<boolean>) => {
      state.sidebarOpen = action.payload
    },
  },
})

export const { setActiveTab, setTheme, setSidebarOpen } = uiSlice.actions
export default uiSlice.reducer
