import React, { createContext, useState, useEffect, useCallback } from 'react'
import { type ThemeType, type Theme, getTheme } from '../utils/themes'

interface ThemeContextType {
  theme: ThemeType
  colors: Theme['colors']
  toggleTheme: () => void
  setTheme: (theme: ThemeType) => void
}

export const ThemeContext = createContext<ThemeContextType | undefined>(undefined)

interface ThemeProviderProps {
  children: React.ReactNode
}

const THEME_STORAGE_KEY = 'rule-builder-theme'

// Detect system theme preference
const getSystemTheme = (): ThemeType => {
  if (typeof window !== 'undefined' && window.matchMedia) {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  }
  return 'dark'
}

// Get initial theme from storage or system preference
const getInitialTheme = (): ThemeType => {
  if (typeof window !== 'undefined') {
    const stored = localStorage.getItem(THEME_STORAGE_KEY)
    if (stored === 'dark' || stored === 'light') {
      return stored as ThemeType
    }
  }
  return getSystemTheme()
}

export function ThemeProvider({ children }: ThemeProviderProps) {
  const [theme, setThemeState] = useState<ThemeType>('dark')
  const [isLoaded, setIsLoaded] = useState(false)

  // Initialize theme on mount
  useEffect(() => {
    const initialTheme = getInitialTheme()
    setThemeState(initialTheme)
    applyTheme(initialTheme)
    setIsLoaded(true)
  }, [])

  // Listen for system theme changes
  useEffect(() => {
    if (!isLoaded) return

    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)')
    const handleChange = (e: MediaQueryListEvent) => {
      const storedTheme = localStorage.getItem(THEME_STORAGE_KEY)
      // Only auto-switch if user hasn't explicitly set a theme
      if (!storedTheme) {
        const newTheme = e.matches ? 'dark' : 'light'
        setThemeState(newTheme)
        applyTheme(newTheme)
      }
    }

    mediaQuery.addEventListener('change', handleChange)
    return () => mediaQuery.removeEventListener('change', handleChange)
  }, [isLoaded])

  const applyTheme = useCallback((newTheme: ThemeType) => {
    // Apply theme to document for CSS variable system
    getTheme(newTheme)
    document.documentElement.setAttribute('data-theme', newTheme)
  }, [])

  const toggleTheme = useCallback(() => {
    const newTheme = theme === 'dark' ? 'light' : 'dark'
    setThemeState(newTheme)
    applyTheme(newTheme)
    localStorage.setItem(THEME_STORAGE_KEY, newTheme)
  }, [theme, applyTheme])

  const setTheme = useCallback((newTheme: ThemeType) => {
    setThemeState(newTheme)
    applyTheme(newTheme)
    localStorage.setItem(THEME_STORAGE_KEY, newTheme)
  }, [applyTheme])

  const currentThemeObj = getTheme(theme)
  const value: ThemeContextType = {
    theme,
    colors: currentThemeObj.colors,
    toggleTheme,
    setTheme,
  }

  return (
    <ThemeContext.Provider value={value}>
      {children}
    </ThemeContext.Provider>
  )
}

export const useThemeContext = (): ThemeContextType => {
  const context = React.useContext(ThemeContext)
  if (!context) {
    throw new Error('useThemeContext must be used within ThemeProvider')
  }
  return context
}
