import { useState, useCallback } from 'react'
import { ruleAssistantService } from '../services/ruleAssistantService'
import { validateRuleStructure } from '../utils/rulePromptEngine'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  rule?: any
  error?: string
}

interface UseRuleAssistantState {
  messages: ChatMessage[]
  isLoading: boolean
  error: string | null
  currentRule: any | null
}

interface UseRuleAssistantActions {
  sendMessage: (message: string, className?: string, context?: string) => Promise<void>
  refineRule: (feedback: string, className?: string) => Promise<void>
  setCurrentRule: (rule: any) => void
  clearMessages: () => void
  clearError: () => void
}

export function useRuleAssistant(): UseRuleAssistantState & UseRuleAssistantActions {
  const [state, setState] = useState<UseRuleAssistantState>({
    messages: [],
    isLoading: false,
    error: null,
    currentRule: null,
  })

  const generateId = useCallback(() => {
    return `msg-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`
  }, [])

  const sendMessage = useCallback(
    async (message: string, className = 'unknown', context?: string) => {
      try {
        setState((prev) => ({ ...prev, isLoading: true, error: null }))

        // Add user message
        const userMessage: ChatMessage = {
          id: generateId(),
          role: 'user',
          content: message,
          timestamp: new Date(),
        }

        setState((prev) => ({
          ...prev,
          messages: [...prev.messages, userMessage],
        }))

        // Call API
        const response = await ruleAssistantService.buildRule({
          class_name: className,
          user_prompt: message,
          context,
        })

        if (!response.success) {
          const errorMsg = response.error || 'Failed to generate rule'
          setState((prev) => ({ ...prev, error: errorMsg, isLoading: false }))
          return
        }

        // Validate rule structure
        if (response.rule) {
          const validation = validateRuleStructure(response.rule)
          if (!validation.valid) {
            setState((prev) => ({
              ...prev,
              error: `Invalid rule structure: ${validation.error}`,
              isLoading: false,
            }))
            return
          }
        }

        // Add assistant message with rule
        const assistantMessage: ChatMessage = {
          id: generateId(),
          role: 'assistant',
          content: response.explanation || 'Rule generated successfully',
          timestamp: new Date(),
          rule: response.rule,
        }

        setState((prev) => ({
          ...prev,
          messages: [...prev.messages, assistantMessage],
          currentRule: response.rule,
          isLoading: false,
        }))
      } catch (err) {
        const errorMsg = err instanceof Error ? err.message : 'Unexpected error'
        setState((prev) => ({ ...prev, error: errorMsg, isLoading: false }))
      }
    },
    [generateId]
  )

  const refineRule = useCallback(
    async (feedback: string, className = 'unknown') => {
      if (!state.currentRule) {
        setState((prev) => ({ ...prev, error: 'No rule to refine' }))
        return
      }

      try {
        setState((prev) => ({ ...prev, isLoading: true, error: null }))

        // Add user message
        const userMessage: ChatMessage = {
          id: generateId(),
          role: 'user',
          content: feedback,
          timestamp: new Date(),
        }

        setState((prev) => ({
          ...prev,
          messages: [...prev.messages, userMessage],
        }))

        // Call API
        const response = await ruleAssistantService.refineRule(state.currentRule, feedback, className)

        if (!response.success) {
          const errorMsg = response.error || 'Failed to refine rule'
          setState((prev) => ({ ...prev, error: errorMsg, isLoading: false }))
          return
        }

        // Validate rule structure
        if (response.rule) {
          const validation = validateRuleStructure(response.rule)
          if (!validation.valid) {
            setState((prev) => ({
              ...prev,
              error: `Invalid rule structure: ${validation.error}`,
              isLoading: false,
            }))
            return
          }
        }

        // Add assistant message
        const assistantMessage: ChatMessage = {
          id: generateId(),
          role: 'assistant',
          content: response.explanation || 'Rule refined successfully',
          timestamp: new Date(),
          rule: response.rule,
        }

        setState((prev) => ({
          ...prev,
          messages: [...prev.messages, assistantMessage],
          currentRule: response.rule,
          isLoading: false,
        }))
      } catch (err) {
        const errorMsg = err instanceof Error ? err.message : 'Unexpected error'
        setState((prev) => ({ ...prev, error: errorMsg, isLoading: false }))
      }
    },
    [state.currentRule, generateId]
  )

  const setCurrentRule = useCallback((rule: any) => {
    setState((prev) => ({ ...prev, currentRule: rule }))
  }, [])

  const clearMessages = useCallback(() => {
    setState((prev) => ({ ...prev, messages: [], currentRule: null, error: null }))
  }, [])

  const clearError = useCallback(() => {
    setState((prev) => ({ ...prev, error: null }))
  }, [])

  return {
    ...state,
    sendMessage,
    refineRule,
    setCurrentRule,
    clearMessages,
    clearError,
  }
}
