import apiClient from './apiClient'

// Types for rule evaluation
export interface Rule {
  id: string
  name: string
  category: string
  subcategory: string
}

export interface EvaluationRequest {
  text: string
  ruleId?: string
}

export interface EvaluationResult {
  matched_category: string
  rule_results: Record<string, unknown>
  final_decision: 'match' | 'no_match'
}

export interface Dataset {
  id: string
  name: string
  rows: number
  createdAt: string
  status: 'active' | 'inactive'
}

export interface DatasetRow {
  id: string
  text: string
  category: string
  status: string
  timestamp: string
}

// Rule Engine Service
export const ruleEngineService = {
  // Fetch all available rules
  getRules: async (): Promise<Rule[]> => {
    try {
      const response = await apiClient.get<Rule[]>('/api/rules')
      return response.data
    } catch (error) {
      console.error('Failed to fetch rules:', error)
      throw error
    }
  },

  // Evaluate text against rules
  evaluateText: async (request: EvaluationRequest): Promise<EvaluationResult> => {
    try {
      const response = await apiClient.post<EvaluationResult>('/api/evaluate', request)
      return response.data
    } catch (error) {
      console.error('Failed to evaluate text:', error)
      throw error
    }
  },

  // Fetch all datasets
  getDatasets: async (): Promise<Dataset[]> => {
    try {
      const response = await apiClient.get<Dataset[]>('/api/datasets')
      return response.data
    } catch (error) {
      console.error('Failed to fetch datasets:', error)
      throw error
    }
  },

  // Fetch dataset details with rows
  getDatasetDetails: async (datasetId: string): Promise<DatasetRow[]> => {
    try {
      const response = await apiClient.get<DatasetRow[]>(`/api/datasets/${datasetId}`)
      return response.data
    } catch (error) {
      console.error('Failed to fetch dataset details:', error)
      throw error
    }
  },
}

export default ruleEngineService
