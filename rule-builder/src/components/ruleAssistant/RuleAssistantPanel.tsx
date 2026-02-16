import { useState } from 'react'
import { VSCodeButton, VSCodeTextArea } from '../vscodeUI'
import { useAppDispatch, useAppSelector } from '../../store/hooks'
import {
  addMessage,
  setCurrentRule,
  setAssistantLoading,
  setAssistantError,
  clearHistory,
  type Message,
} from '../../store/slices'
import { useRuleAssistant } from '../../hooks/useRuleAssistant'
import { RULE_TEMPLATES } from '../../utils/ruleTemplates'
import { useTheme } from '../../hooks/useTheme'
import RuleAssistantChat from './RuleAssistantChat'
import TemplateSelector from './TemplateSelector'
import RulePreview from './RulePreview'
import './ruleAssistant.css'

interface RuleAssistantPanelProps {
  className?: string
  versionId?: string
  onRuleSelect?: (rule: any) => void
}

export function RuleAssistantPanel({
  className,
  versionId,
  onRuleSelect,
}: RuleAssistantPanelProps) {
  const dispatch = useAppDispatch()
  const { colors } = useTheme()
  const assistant = useRuleAssistant()
  
  // Redux state
  const messages = useAppSelector((state) => state.ruleAssistant.messages)
  const currentRule = useAppSelector((state) => state.ruleAssistant.currentRule)
  const isLoading = useAppSelector((state) => state.ruleAssistant.isLoading)
  const error = useAppSelector((state) => state.ruleAssistant.error)
  
  const [inputValue, setInputValue] = useState('')
  const [showTemplates, setShowTemplates] = useState(true)

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return

    const message = inputValue.trim()
    setInputValue('')
    setShowTemplates(false)

    // Add user message to Redux
    const userMessage: Message = {
      id: `msg-${Date.now()}`,
      role: 'user',
      content: message,
      timestamp: new Date(),
    }
    dispatch(addMessage(userMessage))
    dispatch(setAssistantLoading(true))

    try {
      await assistant.sendMessage(
        message,
        className || 'unknown',
        `Building rule for class: ${className || 'unknown'}, version: ${versionId || 'unknown'}`
      )

      // The hook already adds the message to its internal state,
      // now sync assistant messages to Redux from the updated messages
      if (assistant.messages.length > messages.length) {
        const newMessages = assistant.messages.slice(messages.length)
        newMessages.forEach(msg => {
          dispatch(addMessage({
            id: msg.id,
            role: msg.role,
            content: msg.content,
            timestamp: msg.timestamp,
          }))
        })
        
        // If there's a rule in the last assistant message, set it
        const lastMsg = newMessages[newMessages.length - 1]
        if (lastMsg.rule) {
          dispatch(setCurrentRule(lastMsg.rule))
        }
      }
    } catch (err) {
      dispatch(setAssistantError(err instanceof Error ? err.message : 'Failed to generate rule'))
    } finally {
      dispatch(setAssistantLoading(false))
    }
  }

  const handleSelectTemplate = (templateId: string) => {
    const template = RULE_TEMPLATES.find((t) => t.id === templateId)
    if (template) {
      dispatch(setCurrentRule(template.rule))
      setShowTemplates(false)
    }
  }

  const handleCopyToEditor = () => {
    if (currentRule && onRuleSelect) {
      onRuleSelect(currentRule)
    }
  }

  const handleClearHistory = () => {
    dispatch(clearHistory())
    setShowTemplates(true)
    setInputValue('')
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSendMessage()
    }
  }

  const templates = RULE_TEMPLATES

  return (
    <div 
      className="rule-assistant-panel"
      style={{
        backgroundColor: colors.bgPrimary,
        color: colors.textPrimary,
      }}
    >
      <div 
        className="rac-header"
        style={{
          backgroundColor: colors.bgSecondary,
          borderBottomColor: colors.border,
        }}
      >
        <h3>🤖 AI Rule Builder</h3>
        {messages.length > 0 && (
          <VSCodeButton
            appearance="secondary"
            onClick={handleClearHistory}
            title="Clear conversation"
            style={{ padding: '4px 8px' }}
          >
            Clear
          </VSCodeButton>
        )}
      </div>

      {error && (
        <div 
          className="rac-error"
          style={{
            backgroundColor: colors.bgSecondary,
            borderLeftColor: colors.errorRed,
            color: colors.errorRed,
          }}
        >
          <span>Error: {error}</span>
          <button 
            onClick={() => dispatch(setAssistantError(null))}
            style={{ color: colors.errorRed, cursor: 'pointer' }}
          >
            ×
          </button>
        </div>
      )}

      <div 
        className="rac-content"
        style={{
          backgroundColor: colors.bgPrimary,
        }}
      >
        {showTemplates && messages.length === 0 ? (
          <TemplateSelector templates={templates} onSelectTemplate={handleSelectTemplate} />
        ) : (
          <RuleAssistantChat messages={messages} isLoading={isLoading} />
        )}
      </div>

      {currentRule && (
        <RulePreview rule={currentRule} onCopyToEditor={handleCopyToEditor} />
      )}

      <div 
        className="rac-input-area"
        style={{
          backgroundColor: colors.bgSecondary,
          borderTopColor: colors.border,
        }}
      >
        <VSCodeTextArea
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Describe the rule you want to build... (Shift+Enter for new line)"
          className="rac-input"
          disabled={isLoading}
        />
        <VSCodeButton
          appearance="primary"
          onClick={handleSendMessage}
          disabled={!inputValue.trim() || isLoading}
          title="Send message (Enter)"
        >
          {isLoading ? 'Generating...' : 'Send'}
        </VSCodeButton>
      </div>
    </div>
  )
}

export default RuleAssistantPanel
