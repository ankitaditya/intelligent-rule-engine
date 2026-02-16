import { useThemeContext } from '../context/ThemeContext'

/**
 * Hook to access theme colors and toggle functionality
 * Must be used within ThemeProvider
 * 
 * Usage:
 *   const { colors, theme, toggleTheme } = useTheme()
 *   <div style={{ backgroundColor: colors.bgPrimary }}>
 */
export const useTheme = () => {
  return useThemeContext()
}

// Export context directly for advanced usage
export { ThemeContext, ThemeProvider, useThemeContext } from '../context/ThemeContext'
export { getTheme, darkTheme, lightTheme, type ThemeType, type Theme } from '../utils/themes'
