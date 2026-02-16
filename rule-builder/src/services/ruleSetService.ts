import apiClient from './apiClient'

interface RuleSetCreate {
  name: string
  class_names: string[]
  description?: string
}

interface RuleSetResponse {
  rule_id: string
  name: string
  class_names: string[]
  created_by: string
  created_at: string
  description?: string
  class_count: number
}

interface ClassEvaluationResult {
  class_name: string
  matched: boolean
  rule_results?: any
  investigation?: any
}

interface RuleSetEvaluationResponse {
  rule_set_id: string
  text_preview: string
  text_converted: boolean
  results: ClassEvaluationResult[]
  evaluated_at: string
  matched_count: number
  total_count: number
}

class RuleSetService {
  /**
   * Publish a new rule set from selected classes
   */
  async publishRuleSet(request: RuleSetCreate): Promise<RuleSetResponse> {
    try {
      const response = await apiClient.post('/api/v1/rule-sets/publish', request)
      return response.data as RuleSetResponse
    } catch (error) {
      console.error('Failed to publish rule set:', error)
      throw error
    }
  }

  /**
   * Get all rule sets for current user
   */
  async getRuleSets(): Promise<RuleSetResponse[]> {
    try {
      const response = await apiClient.get('/api/v1/rule-sets')
      const data = response.data as any
      return (data.rule_sets || []) as RuleSetResponse[]
    } catch (error) {
      console.error('Failed to fetch rule sets:', error)
      throw error
    }
  }

  /**
   * Get a specific rule set by ID
   */
  async getRuleSet(ruleSetId: string): Promise<RuleSetResponse> {
    try {
      const response = await apiClient.get(`/api/v1/rule-sets/${ruleSetId}`)
      return response.data as RuleSetResponse
    } catch (error) {
      console.error(`Failed to fetch rule set ${ruleSetId}:`, error)
      throw error
    }
  }

  /**
   * Delete a rule set
   */
  async deleteRuleSet(ruleSetId: string): Promise<void> {
    try {
      await apiClient.delete(`/api/v1/rule-sets/${ruleSetId}`)
    } catch (error) {
      console.error(`Failed to delete rule set ${ruleSetId}:`, error)
      throw error
    }
  }

  /**
   * Evaluate text with a rule set
   */
  async evaluateWithRuleSet(
    ruleSetId: string,
    text: string
  ): Promise<RuleSetEvaluationResponse> {
    try {
      const response = await apiClient.post(
        `/api/v1/evaluate/rule/${ruleSetId}`,
        { text }
      )
      return response.data as RuleSetEvaluationResponse
    } catch (error) {
      console.error(`Failed to evaluate with rule set ${ruleSetId}:`, error)
      throw error
    }
  }

  /**
   * Evaluate JSON data with a rule set (auto-converts to text)
   */
  async evaluateWithRuleSetJson(
    ruleSetId: string,
    data: Record<string, any>
  ): Promise<RuleSetEvaluationResponse> {
    try {
      const response = await apiClient.post(
        `/api/v1/evaluate/rule/${ruleSetId}`,
        data
      )
      return response.data as RuleSetEvaluationResponse
    } catch (error) {
      console.error(
        `Failed to evaluate JSON with rule set ${ruleSetId}:`,
        error
      )
      throw error
    }
  }
}

export default new RuleSetService()
