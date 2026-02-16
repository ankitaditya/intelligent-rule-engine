/**
 * Type definitions for the Visual Rule Editor
 */

export type RuleNodeType = 'keyword' | 'regex' | 'genai' | 'similarity' | 'operator'

export interface KeywordNodeData {
  value: string
  label?: string
  onDelete?: (id: string) => void
  onUpdate?: (id: string, data: any) => void
}

export interface RegexNodeData {
  value: string
  label?: string
  onDelete?: (id: string) => void
  onUpdate?: (id: string, data: any) => void
}

export interface GenAINodeData {
  model: string
  temperature: number
  top_p: number
  system_prompt: string
  query: string
  label?: string
  onDelete?: (id: string) => void
  onUpdate?: (id: string, data: any) => void
}

export interface OperatorNodeData {
  operator: 'AND' | 'OR'
  label?: string
  onDelete?: (id: string) => void
}

export interface RuleConversionResult {
  nodes: any[]
  edges: any[]
  success: boolean
  error?: string
}

export interface RuleValidationResult {
  valid: boolean
  errors: string[]
  warnings?: string[]
}

export interface RuleNode {
  [key: string]: any
  op?: 'AND' | 'OR'
  left?: RuleNode
  right?: RuleNode
  keyword?: string
  regex?: string
  genai?: {
    model: string
    temperature: number
    top_p: number
    system_prompt: string
    query: string
  }
  similarity?: {
    threshold: number
    reference_texts?: string[]
    description?: string
  }
}
