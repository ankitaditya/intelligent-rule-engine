export type RuleOperator = 'AND' | 'OR' | 'NOT'

export interface QueryRule {
  type: 'keyword' | 'regex' | 'genai' | 'similarity'
  value: any
  weight?: number
}

export interface QueryGroup {
  operator: RuleOperator
  rules: (QueryRule | QueryGroup)[]
  weight?: number
}

export interface GenAIConfig {
  model: string
  temperature: number
  top_p: number
  system_prompt: string
  query: string
}

export interface SimilarityConfig {
  threshold: number
  reference_texts?: string[]
  description?: string
}

export interface RuleNode {
  [key: string]: any
  op?: 'AND' | 'OR' | 'NOT'
  left?: RuleNode
  right?: RuleNode
  keyword?: string
  regex?: string
  genai?: GenAIConfig
  similarity?: SimilarityConfig
  weight?: number
}

export interface ValidationResult {
  success: boolean
  error?: string
}

export interface ConversionResult {
  success: boolean
  result?: QueryGroup | RuleNode | null
  error?: string
}
