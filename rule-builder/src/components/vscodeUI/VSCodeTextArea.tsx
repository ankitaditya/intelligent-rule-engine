import { forwardRef } from 'react'
import type { TextareaHTMLAttributes } from 'react'

export interface VSCodeTextAreaProps
  extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  ariaLabel?: string
  placeholder?: string
}

export const VSCodeTextArea = forwardRef<
  HTMLTextAreaElement,
  VSCodeTextAreaProps
>(({ placeholder, ariaLabel, className = '', ...props }, ref) => {
  return (
    <textarea
      ref={ref}
      placeholder={placeholder}
      aria-label={ariaLabel}
      className={`vscode-textarea ${className}`.trim()}
      style={{
        backgroundColor: 'var(--vscode-input-background)',
        color: 'var(--vscode-input-foreground)',
        border: `1px solid var(--vscode-input-border, var(--vscode-editorGroup-border))`,
        borderRadius: '2px',
        padding: '8px',
        fontSize: '13px',
        fontFamily: "var(--vscode-editor-font-family, 'Monaco', 'Menlo', monospace)",
        resize: 'vertical',
        minHeight: '100px',
      }}
      {...props}
    />
  )
})

VSCodeTextArea.displayName = 'VSCodeTextArea'
