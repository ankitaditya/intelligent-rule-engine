interface BuildRuleRequest {
  class_name: string
  user_prompt: string
  context?: string
}

interface BuildRuleResponse {
  success: boolean
  rule?: any
  explanation?: string
  error?: string
}

class RuleAssistantService {
  private baseUrl = '/api/v1'

  async buildRule(request: BuildRuleRequest): Promise<BuildRuleResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/ai/build-rule`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(request),
      })

      if (!response.ok) {
        const error = await response.json().catch(() => ({ message: response.statusText }))
        return {
          success: false,
          error: error.message || `Server error: ${response.status}`,
        }
      }

      const data = await response.json()
      return {
        success: true,
        rule: data.rule,
        explanation: data.explanation,
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to generate rule',
      }
    }
  }

  async refineRule(
    currentRule: any,
    feedback: string,
    className: string
  ): Promise<BuildRuleResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/ai/refine-rule`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          class_name: className,
          current_rule: currentRule,
          feedback,
        }),
      })

      if (!response.ok) {
        const error = await response.json().catch(() => ({ message: response.statusText }))
        return {
          success: false,
          error: error.message || `Server error: ${response.status}`,
        }
      }

      const data = await response.json()
      return {
        success: true,
        rule: data.rule,
        explanation: data.explanation,
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to refine rule',
      }
    }
  }
}

export const ruleAssistantService = new RuleAssistantService()
