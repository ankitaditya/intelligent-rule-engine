import { forwardRef } from 'react'
import type { InputHTMLAttributes } from 'react'

export interface VSCodeTextFieldProps
  extends InputHTMLAttributes<HTMLInputElement> {
  ariaLabel?: string
  placeholder?: string
}

export const VSCodeTextField = forwardRef<
  HTMLInputElement,
  VSCodeTextFieldProps
>(({ placeholder, ariaLabel, className = '', ...props }, ref) => {
  return (
    <input
      ref={ref}
      placeholder={placeholder}
      aria-label={ariaLabel}
      className={`vscode-textfield ${className}`.trim()}
      style={{
        backgroundColor: 'var(--vscode-input-background)',
        color: 'var(--vscode-input-foreground)',
        border: `1px solid var(--vscode-input-border, var(--vscode-editorGroup-border))`,
        borderRadius: '2px',
        padding: '4px 8px',
        fontSize: '13px',
        fontFamily: 'var(--vscode-font-family, inherit)',
        height: '26px',
      }}
      {...props}
    />
  )
})

VSCodeTextField.displayName = 'VSCodeTextField'
