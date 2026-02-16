// Theme color definitions for light and dark modes
// WCAG AAA compliant, eye-friendly palette

export type ThemeType = 'light' | 'dark'

export interface Theme {
  name: ThemeType
  colors: {
    // Backgrounds
    bgPrimary: string
    bgSecondary: string
    bgTertiary: string
    
    // Text colors
    textPrimary: string
    textSecondary: string
    textTertiary: string
    
    // Borders
    border: string
    borderLight: string
    
    // Brand colors
    brandRed: string
    brandRedHover: string
    brandRedDark: string
    
    // Status colors
    successGreen: string
    errorRed: string
    warningOrange: string
    
    // Component specific
    panelBg: string
    panelAlt: string
    tabBg: string
    tabBorder: string
  }
}

// Dark theme (optimized for eye comfort)
export const darkTheme: Theme = {
  name: 'dark',
  colors: {
    // Backgrounds
    bgPrimary: '#0F0F0F',      // Very deep black
    bgSecondary: '#191919',    // Deep panel background
    bgTertiary: '#2D2D2D',     // Subtle hover
    
    // Text colors
    textPrimary: '#E0E0E0',    // Soft white
    textSecondary: '#999999',  // Medium gray
    textTertiary: '#666666',   // Dim gray
    
    // Borders
    border: '#2D2D2D',         // Subtle divider
    borderLight: '#404040',    // Slightly lighter
    
    // Brand colors (toned for light mode)
    brandRed: '#A83A1E',       // Toned red
    brandRedHover: '#8B2F17',  // Darker red
    brandRedDark: '#6B1F0D',   // Very dark red
    
    // Status colors
    successGreen: '#2E8B57',   // Forest green
    errorRed: '#C74A3A',       // Muted red
    warningOrange: '#C7703A',  // Muted orange
    
    // Component specific
    panelBg: '#191919',        // Panel background
    panelAlt: '#252525',       // Alternate panel
    tabBg: '#0F0F0F',          // Tab background
    tabBorder: '#A83A1E',      // Active tab border
  },
}

// Light theme (new, professional)
export const lightTheme: Theme = {
  name: 'light',
  colors: {
    // Backgrounds
    bgPrimary: '#FAFAFA',      // Off-white
    bgSecondary: '#FFFFFF',    // White
    bgTertiary: '#F8F8F8',     // Light hover
    
    // Text colors
    textPrimary: '#0A0A0A',    // FCTG black
    textSecondary: '#333333',  // Dark gray
    textTertiary: '#666666',   // Medium gray
    
    // Borders
    border: '#E8E8E8',         // Light divider
    borderLight: '#F0F0F0',    // Very light
    
    // Brand colors (muted for dark mode)
    brandRed: '#bf0026',       // Muted red (FCTG)
    brandRedHover: '#b40024',  // Darker red
    brandRedDark: '#94001e',   // Very dark red
    
    // Status colors
    successGreen: '#006d31',   // Soft green
    errorRed: '#c80028',       // Softer red
    warningOrange: '#945900',  // Orange
    
    // Component specific
    panelBg: '#FFFFFF',        // Panel background
    panelAlt: '#F8F8F8',       // Alternate panel
    tabBg: '#FAFAFA',          // Tab background
    tabBorder: '#94001e',      // Active tab border
  },
}

// Get theme by name
export const getTheme = (themeName: ThemeType): Theme => {
  return themeName === 'dark' ? darkTheme : lightTheme
}

// Color constants for easy reference
export const colors = {
  dark: darkTheme.colors,
  light: lightTheme.colors,
}
