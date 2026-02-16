import { useState } from 'react'
import { VSCodeButton } from '../vscodeUI'
import { useTheme } from '../../hooks/useTheme'

interface RulePreviewProps {
  rule: any
  onCopyToEditor: () => void
}

export function RulePreview({ rule, onCopyToEditor }: RulePreviewProps) {
  const { colors } = useTheme()
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
    onCopyToEditor()
  }

  return (
    <div 
      className="rac-preview"
      style={{
        backgroundColor: colors.bgSecondary,
        borderTopColor: colors.border,
      }}
    >
      <div 
        className="rac-preview-header"
        style={{
          borderBottomColor: colors.border,
        }}
      >
        <h4 style={{ color: colors.textPrimary }}>Generated Rule</h4>
        <VSCodeButton
          appearance="primary"
          onClick={handleCopy}
          title="Copy to Query Builder"
        >
          {copied ? 'Copied!' : 'Copy to Editor'}
        </VSCodeButton>
      </div>
      <pre 
        className="rac-preview-json"
        style={{
          backgroundColor: colors.bgPrimary,
          color: colors.textPrimary,
          borderColor: colors.border,
        }}
      >
        {JSON.stringify(rule, null, 2)}
      </pre>
    </div>
  )
}

export default RulePreview
