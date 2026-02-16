import { VSCodeButton } from '../vscodeUI'
import { RuleAssistantChat } from '../ruleAssistant/RuleAssistantChat'
import { RuleAssistantPanel } from '../ruleAssistant/RuleAssistantPanel'
import { useTheme } from '../../hooks/useTheme'
import { useAppSelector } from '../../store/hooks'
import '../../styles/aiPopover.css'

interface AIAssistantPopoverProps {
  isOpen: boolean
  onClose: () => void
  context?: string
}

export function AIAssistantPopover({
  isOpen,
  onClose,
  context,
}: AIAssistantPopoverProps) {
  const { colors } = useTheme()
  const messages = useAppSelector((state) => state.ruleAssistant.messages)
  const isLoading = useAppSelector((state) => state.ruleAssistant.isLoading)

  return (
    <div
      className={`ai-assistant-popover ${isOpen ? 'open' : 'closed'}`}
      style={{
        backgroundColor: colors.bgSecondary,
        borderColor: colors.border,
      }}
    >
      {/* Header */}
      <div
        className="popover-header"
        style={{
          borderBottomColor: colors.border,
          backgroundColor: colors.bgPrimary,
        }}
      >
        <h3 style={{ color: colors.textPrimary }}>Rule Assistant</h3>
        <VSCodeButton
          appearance="icon"
          onClick={onClose}
          title="Close assistant"
          style={{
            padding: '4px 8px',
            minWidth: 'auto',
          }}
        >
          ✕
        </VSCodeButton>
      </div>

      {/* Context Display (if provided) */}
      {context && (
        <div
          className="popover-context"
          style={{
            borderBottomColor: colors.border,
            backgroundColor: colors.bgTertiary,
            color: colors.textSecondary,
          }}
        >
          <small>Current Context:</small>
          <pre style={{ color: colors.textTertiary, fontSize: '10px' }}>
            {context.substring(0, 150)}
            {context.length > 150 ? '...' : ''}
          </pre>
        </div>
      )}

      {/* Chat Messages */}
      <div
        className="popover-messages"
        style={{ backgroundColor: colors.bgPrimary }}
      >
        <RuleAssistantChat messages={messages} isLoading={isLoading} />
      </div>

      {/* Input Area */}
      <div
        className="popover-input"
        style={{
          borderTopColor: colors.border,
          backgroundColor: colors.bgSecondary,
        }}
      >
        <RuleAssistantPanel />
      </div>
    </div>
  )
}

export default AIAssistantPopover
