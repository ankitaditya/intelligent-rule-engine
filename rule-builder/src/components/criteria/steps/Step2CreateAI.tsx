import { useState, useEffect } from 'react'
import { useAppSelector } from '../../../store/hooks'
import { useTheme } from '../../../hooks/useTheme'
import { RuleAssistantChat } from '../../ruleAssistant/RuleAssistantChat'
import { RuleAssistantPanel } from '../../ruleAssistant/RuleAssistantPanel'
import '../../../styles/criteriaWizard.css'

interface Step2CreateAIProps {
  onNext: (criteria: any) => void
  onBack: () => void
}

export function Step2CreateAI({
  onNext,
  onBack,
}: Step2CreateAIProps) {
  const { colors } = useTheme()
  const messages = useAppSelector((state) => state.ruleAssistant.messages)
  const isLoading = useAppSelector((state) => state.ruleAssistant.isLoading)
  const [extractedJSON, setExtractedJSON] = useState<any>(null)
  const [extractError, setExtractError] = useState<string | null>(null)

  // Try to extract JSON from latest assistant message
  const parseLastMessage = () => {
    const lastAssistantMsg = [...messages]
      .reverse()
      .find((m) => m.role === 'assistant')

    if (!lastAssistantMsg) {
      setExtractError('No assistant response yet. Send a message first.')
      return
    }

    try {
      const text = lastAssistantMsg.content
      
      // Try to extract JSON from code block
      const codeBlockMatch = text.match(/```(?:json)?\s*([\s\S]*?)```/)
      const jsonStr = codeBlockMatch ? codeBlockMatch[1] : text

      const parsed = JSON.parse(jsonStr)
      
      // Validate required fields
      if (!parsed.rule) {
        setExtractError('Response must include a "rule" field')
        setExtractedJSON(null)
        return
      }

      setExtractError(null)
      setExtractedJSON(parsed)
    } catch (e) {
      const message = e instanceof Error ? e.message : 'Failed to parse'
      setExtractError(`Could not extract JSON: ${message}`)
      setExtractedJSON(null)
    }
  }

  // Auto-parse when last message changes
  useEffect(() => {
    if (messages.length > 0) {
      const lastMsg = messages[messages.length - 1]
      if (lastMsg.role === 'assistant') {
        setTimeout(() => parseLastMessage(), 500)
      }
    }
  }, [messages.length])

  const canProceed = !!extractedJSON && !extractError

  return (
    <div className="wizard-step">
      <div className="wizard-step-header">
        <h3 style={{ color: colors.textPrimary }}>Criteria Builder with AI</h3>
        <p style={{ color: colors.textSecondary }}>
          Describe the criteria you want to create. AI will generate the rule JSON.
        </p>
      </div>

      <div className="wizard-step-content ai-mode-layout">
        {/* Chat Area */}
        <div
          className="ai-chat-area"
          style={{
            backgroundColor: colors.bgSecondary,
            borderColor: colors.border,
          }}
        >
          <div
            className="ai-chat-header"
            style={{
              backgroundColor: colors.bgPrimary,
              borderBottomColor: colors.border,
              color: colors.textPrimary,
            }}
          >
            Rule Assistant
          </div>
          <div
            className="ai-chat-messages"
            style={{
              backgroundColor: colors.bgPrimary,
            }}
          >
            <RuleAssistantChat messages={messages} isLoading={isLoading} />
          </div>
          <div
            className="ai-chat-input"
            style={{
              backgroundColor: colors.bgSecondary,
              borderTopColor: colors.border,
            }}
          >
            <RuleAssistantPanel />
          </div>
        </div>

        {/* Preview Area */}
        <div
          className="ai-preview-area"
          style={{
            backgroundColor: colors.bgSecondary,
            borderColor: colors.border,
          }}
        >
          <div
            style={{
              padding: '12px',
              borderBottomColor: colors.border,
              borderBottomWidth: '1px',
              borderBottomStyle: 'solid',
              color: colors.textPrimary,
              fontWeight: 600,
            }}
          >
            Generated Criteria
          </div>

          <div
            style={{
              padding: '12px',
              flex: 1,
              overflowY: 'auto',
            }}
          >
            {!extractedJSON && !extractError && (
              <div
                style={{
                  color: colors.textSecondary,
                  fontSize: '12px',
                  textAlign: 'center',
                  paddingTop: '40px',
                }}
              >
                {messages.length === 0
                  ? 'Start chatting to generate criteria...'
                  : 'Waiting for valid JSON response...'}
              </div>
            )}

            {extractError && (
              <div
                style={{
                  color: colors.errorRed,
                  backgroundColor: `${colors.errorRed}15`,
                  padding: '12px',
                  borderRadius: '4px',
                  fontSize: '12px',
                }}
              >
                {extractError}
              </div>
            )}

            {extractedJSON && (
              <div>
                <div
                  style={{
                    backgroundColor: colors.bgPrimary,
                    color: colors.textSecondary,
                    padding: '12px',
                    borderRadius: '4px',
                    borderColor: colors.successGreen,
                    borderWidth: '1px',
                    borderStyle: 'solid',
                    marginBottom: '12px',
                  }}
                >
                  <pre
                    style={{
                      margin: 0,
                      fontSize: '11px',
                      fontFamily: 'monospace',
                      maxHeight: '300px',
                      overflowY: 'auto',
                    }}
                  >
                    <code>{JSON.stringify(extractedJSON, null, 2)}</code>
                  </pre>
                </div>
                <div
                  style={{
                    fontSize: '11px',
                    color: colors.successGreen,
                  }}
                >
                  Valid criteria ready to review
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="wizard-step-footer">
        <button
          onClick={onBack}
          className="wizard-button secondary"
          style={{
            backgroundColor: colors.bgSecondary,
            color: colors.textPrimary,
            borderColor: colors.border,
          }}
        >
          Back
        </button>
        <button
          onClick={() => canProceed && onNext(extractedJSON)}
          className="wizard-button primary"
          disabled={!canProceed}
          style={{
            backgroundColor: canProceed ? colors.successGreen : colors.bgTertiary,
            color: canProceed ? colors.bgPrimary : colors.textTertiary,
            cursor: canProceed ? 'pointer' : 'not-allowed',
            opacity: canProceed ? 1 : 0.5,
          }}
        >
          Review
        </button>
      </div>
    </div>
  )
}

export default Step2CreateAI
