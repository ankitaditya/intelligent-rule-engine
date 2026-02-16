import { useEffect, useRef } from 'react'
import { useTheme } from '../../hooks/useTheme'
import type { Message } from '../../store/slices'

interface RuleAssistantChatProps {
  messages: Message[]
  isLoading: boolean
}

export function RuleAssistantChat({ messages, isLoading }: RuleAssistantChatProps) {
  const { colors } = useTheme()
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div 
      className="rac-chat-messages"
      style={{
        backgroundColor: colors.bgPrimary,
      }}
    >
      {messages.map((msg) => (
        <div 
          key={msg.id} 
          className={`rac-message rac-message-${msg.role}`}
          style={{
            backgroundColor: msg.role === 'user' ? colors.bgSecondary : colors.bgTertiary,
            color: colors.textPrimary,
            borderColor: colors.border,
          }}
        >
          <div 
            className="rac-message-role"
            style={{
              color: msg.role === 'user' ? colors.brandRed : colors.successGreen,
            }}
          >
            {msg.role === 'user' ? 'You' : 'Assistant'}
          </div>
          <div className="rac-message-content">{msg.content}</div>
          <div 
            className="rac-message-time"
            style={{
              color: colors.textSecondary,
            }}
          >
            {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </div>
        </div>
      ))}
      {isLoading && (
        <div 
          className="rac-message rac-message-loading"
          style={{
            backgroundColor: colors.bgSecondary,
            color: colors.textPrimary,
          }}
        >
          <div className="rac-loading-spinner">
            <span></span><span></span><span></span>
          </div>
          <span>Generating rule...</span>
        </div>
      )}
      <div ref={messagesEndRef} />
    </div>
  )
}

export default RuleAssistantChat
