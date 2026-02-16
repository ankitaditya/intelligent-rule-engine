import Editor, { type OnMount, loader } from '@monaco-editor/react'
import { useTheme } from '../../hooks/useTheme'

// Configure loader to use the local monaco-editor package
import * as monaco from 'monaco-editor'

// Register only JSON and plaintext workers to reduce bundle size
import editorWorker from 'monaco-editor/esm/vs/editor/editor.worker?worker'
import jsonWorker from 'monaco-editor/esm/vs/language/json/json.worker?worker'

self.MonacoEnvironment = {
  getWorker(_: unknown, label: string) {
    if (label === 'json') return new jsonWorker()
    return new editorWorker()
  },
}

loader.config({ monaco })

interface MonacoEditorProps {
  value: string
  onChange?: (value: string) => void
  language?: string
  height?: string | number
  readOnly?: boolean
  minimap?: boolean
  lineNumbers?: boolean
  wordWrap?: boolean
  className?: string
}

export function MonacoEditor({
  value,
  onChange,
  language = 'plaintext',
  height = '200px',
  readOnly = false,
  minimap = false,
  lineNumbers = true,
  wordWrap = true,
  className = '',
}: MonacoEditorProps) {
  const { colors } = useTheme()

  const isDark = colors.bgPrimary.startsWith('#1') || colors.bgPrimary.startsWith('#0')
  const theme = isDark ? 'vs-dark' : 'light'

  const handleMount: OnMount = (editor) => {
    editor.updateOptions({
      fontSize: 12,
      fontFamily: "'JetBrains Mono', 'Fira Code', 'Consolas', monospace",
      scrollBeyondLastLine: false,
      automaticLayout: true,
      tabSize: 2,
    })
  }

  return (
    <div
      className={`monaco-editor-wrapper ${className}`}
      style={{
        border: `1px solid ${colors.border}`,
        borderRadius: '6px',
        overflow: 'hidden',
        height: height,
      }}
    >
      <Editor
        height={height}
        language={language}
        theme={theme}
        value={value}
        onChange={(val) => onChange?.(val || '')}
        onMount={handleMount}
        loading={
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            height: '100%',
            color: colors.textSecondary,
            fontSize: '12px',
            fontFamily: 'monospace',
          }}>
            Loading editor…
          </div>
        }
        options={{
          readOnly,
          automaticLayout: true,
          minimap: { enabled: minimap },
          lineNumbers: lineNumbers ? 'on' : 'off',
          wordWrap: wordWrap ? 'on' : 'off',
          fontSize: 12,
          fontFamily: "'JetBrains Mono', 'Fira Code', 'Consolas', monospace",
          scrollBeyondLastLine: false,
          tabSize: 2,
          scrollbar: {
            vertical: 'auto',
            horizontal: 'auto',
          },
          renderLineHighlight: 'none',
          overviewRulerLanes: 0,
          hideCursorInOverviewRuler: true,
          folding: true,
          glyphMargin: false,
          contextmenu: true,
        }}
      />
    </div>
  )
}

export default MonacoEditor
