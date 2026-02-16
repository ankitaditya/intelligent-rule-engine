import type { ReactNode } from 'react'

interface EditorAreaProps {
  children: ReactNode
  title?: string
  fileName?: string
}

export function EditorArea({ children, title, fileName }: EditorAreaProps) {
  return (
    <div className="flex flex-col h-full bg-[#1e1e1e]">
      {/* Breadcrumb/File Info */}
      {(title || fileName) && (
        <div className="h-8 px-4 flex items-center border-b border-[#2a2a2a] text-xs text-[#8c8c8c]">
          {fileName && (
            <>
              <span className="text-[#d4d4d4]">{fileName}</span>
              {title && <span className="mx-2">›</span>}
            </>
          )}
          {title && <span>{title}</span>}
        </div>
      )}

      {/* Main Editor Content */}
      <div className="flex-1 overflow-auto">{children}</div>
    </div>
  )
}
