import { forwardRef } from 'react'
import type { ButtonHTMLAttributes } from 'react'

export interface VSCodeButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement> {
  appearance?: 'primary' | 'secondary' | 'icon'
  disabled?: boolean
  ariaLabel?: string
}

export const VSCodeButton = forwardRef<HTMLButtonElement, VSCodeButtonProps>(
  (
    {
      appearance = 'secondary',
      disabled = false,
      children,
      className = '',
      ariaLabel,
      ...props
    },
    ref
  ) => {
    // Using native HTML button styled with VSCode variables
    // This ensures compatibility with all browsers
    return (
      <button
        ref={ref}
        disabled={disabled}
        aria-label={ariaLabel}
        className={`vscode-button vscode-button-${appearance} ${className}`.trim()}
        style={{
          backgroundColor:
            appearance === 'primary'
              ? 'var(--vscode-button-background)'
              : 'var(--vscode-button-secondaryBackground, transparent)',
          color:
            appearance === 'primary'
              ? 'var(--vscode-button-foreground)'
              : 'var(--vscode-button-secondaryForeground)',
          border: `1px solid var(--vscode-button-border, transparent)`,
          borderRadius: '2px',
          padding: '4px 12px',
          minHeight: '26px',
          fontSize: '13px',
          fontFamily: 'var(--vscode-font-family, inherit)',
          cursor: disabled ? 'not-allowed' : 'pointer',
          opacity: disabled ? 0.6 : 1,
          transition: 'all 150ms ease-in-out',
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '4px',
          whiteSpace: 'nowrap',
        }}
        onMouseEnter={(e) => {
          const el = e.currentTarget as HTMLButtonElement
          if (!disabled) {
            el.style.backgroundColor =
              appearance === 'primary'
                ? 'var(--vscode-button-hoverBackground)'
                : 'var(--vscode-button-secondaryHoverBackground, transparent)'
          }
        }}
        onMouseLeave={(e) => {
          const el = e.currentTarget as HTMLButtonElement
          el.style.backgroundColor =
            appearance === 'primary'
              ? 'var(--vscode-button-background)'
              : 'var(--vscode-button-secondaryBackground, transparent)'
        }}
        {...props}
      >
        {children}
      </button>
    )
  }
)

VSCodeButton.displayName = 'VSCodeButton'
