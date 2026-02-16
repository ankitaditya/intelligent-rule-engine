import type { HTMLAttributes } from 'react'

export interface VSCodeDividerProps extends HTMLAttributes<HTMLDivElement> {
  role?: string
}

export const VSCodeDivider: React.FC<VSCodeDividerProps> = ({
  role = 'separator',
  className = '',
  ...props
}) => {
  return (
    <div
      role={role}
      className={`vscode-divider ${className}`.trim()}
      style={{
        height: '1px',
        backgroundColor: 'var(--vscode-editorGroup-border)',
        margin: '8px 0',
      }}
      {...props}
    />
  )
}

VSCodeDivider.displayName = 'VSCodeDivider'
