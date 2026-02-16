import type { RuleNode, QueryGroup, QueryRule, ValidationResult, ConversionResult } from '../types'

export function ruleTreeToQueryGroup(rule: RuleNode | null): ConversionResult {
  if (!rule) {
    return {
      success: true,
      result: {
        operator: 'AND',
        rules: [],
      },
    }
  }

  try {
    const converted = convertRuleToGroup(rule)
    return { success: true, result: converted }
  } catch (error) {
    return {
      success: false,
      error: `Failed to convert rule: ${error instanceof Error ? error.message : String(error)}`,
    }
  }
}

function convertRuleToGroup(rule: RuleNode): QueryGroup | QueryRule {
  if (rule.op === 'AND' || rule.op === 'OR' || rule.op === 'NOT') {
    const rules: (QueryRule | QueryGroup)[] = []

    if (rule.left) {
      const left = convertRuleToGroup(rule.left)
      rules.push(left)
    }

    if (rule.right) {
      const right = convertRuleToGroup(rule.right)
      rules.push(right)
    }

    const group: QueryGroup = {
      operator: rule.op,
      rules,
    }
    if (rule.weight !== undefined && rule.weight !== 1.0) {
      group.weight = rule.weight
    }
    return group
  }

  if (rule.keyword !== undefined) {
    const r: QueryRule = { type: 'keyword', value: rule.keyword }
    if (rule.weight !== undefined && rule.weight !== 1.0) r.weight = rule.weight
    return r
  }

  if (rule.regex !== undefined) {
    const r: QueryRule = { type: 'regex', value: rule.regex }
    if (rule.weight !== undefined && rule.weight !== 1.0) r.weight = rule.weight
    return r
  }

  if (rule.genai !== undefined) {
    const r: QueryRule = { type: 'genai', value: rule.genai }
    if (rule.weight !== undefined && rule.weight !== 1.0) r.weight = rule.weight
    return r
  }

  if (rule.similarity !== undefined) {
    const r: QueryRule = { type: 'similarity', value: rule.similarity }
    if (rule.weight !== undefined && rule.weight !== 1.0) r.weight = rule.weight
    return r
  }

  throw new Error('Unknown rule type')
}

export function queryGroupToRuleTree(group: QueryGroup | null): ConversionResult {
  if (!group || group.rules.length === 0) {
    return {
      success: true,
      result: null,
    }
  }

  try {
    const converted = convertGroupToRule(group)
    return { success: true, result: converted }
  } catch (error) {
    return {
      success: false,
      error: `Failed to convert query: ${error instanceof Error ? error.message : String(error)}`,
    }
  }
}

function convertGroupToRule(group: QueryGroup | QueryRule): RuleNode {
  if ('operator' in group) {
    const { operator, rules } = group
    const groupWeight = (group as QueryGroup).weight

    if (rules.length === 0) {
      throw new Error('Group must have at least one rule')
    }

    if (rules.length === 1) {
      if (operator === 'NOT') {
        const node: RuleNode = { op: 'NOT', left: convertGroupToRule(rules[0]) }
        if (groupWeight !== undefined && groupWeight !== 1.0) node.weight = groupWeight
        return node
      }
      return convertGroupToRule(rules[0])
    }

    if (operator === 'NOT') {
      const node: RuleNode = { op: 'NOT', left: convertGroupToRule(rules[0]) }
      if (groupWeight !== undefined && groupWeight !== 1.0) node.weight = groupWeight
      return node
    }

    let result = convertGroupToRule(rules[0])

    for (let i = 1; i < rules.length; i++) {
      const right = convertGroupToRule(rules[i])
      result = {
        op: operator,
        left: result,
        right,
      }
    }

    if (groupWeight !== undefined && groupWeight !== 1.0) result.weight = groupWeight
    return result
  }

  const rule = group as QueryRule
  const ruleWeight = rule.weight
  let node: RuleNode
  switch (rule.type) {
    case 'keyword':
      node = { keyword: rule.value }
      break
    case 'regex':
      node = { regex: rule.value }
      break
    case 'genai':
      node = { genai: rule.value }
      break
    case 'similarity':
      node = { similarity: rule.value }
      break
    default:
      throw new Error(`Unknown rule type: ${(rule as any).type}`)
  }
  if (ruleWeight !== undefined && ruleWeight !== 1.0) node.weight = ruleWeight
  return node
}

export function validateQueryGroup(group: QueryGroup | null): ValidationResult {
  if (!group) {
    return { success: true }
  }

  try {
    validateGroup(group, 0)
    return { success: true }
  } catch (error) {
    return {
      success: false,
      error: error instanceof Error ? error.message : String(error),
    }
  }
}

function validateGroup(group: QueryGroup | QueryRule, depth: number): void {
  if (depth > 20) {
    throw new Error('Rule nesting is too deep (max 20 levels)')
  }

  if ('operator' in group) {
    if (!['AND', 'OR', 'NOT'].includes(group.operator)) {
      throw new Error(`Invalid operator: ${group.operator}`)
    }

    if (group.rules.length === 0) {
      throw new Error('Group must have at least one rule')
    }

    for (const rule of group.rules) {
      validateGroup(rule, depth + 1)
    }
  } else {
    const rule = group as QueryRule
    if (!['keyword', 'regex', 'genai', 'similarity'].includes(rule.type)) {
      throw new Error(`Invalid rule type: ${rule.type}`)
    }

    if (rule.type === 'keyword') {
      if (!rule.value || typeof rule.value !== 'string') {
        throw new Error('Keyword must be a non-empty string')
      }
    }

    if (rule.type === 'regex') {
      if (!rule.value || typeof rule.value !== 'string') {
        throw new Error('Regex must be a non-empty string')
      }

      try {
        new RegExp(rule.value, 'i')
      } catch (error) {
        throw new Error(`Invalid regex pattern: ${error instanceof Error ? error.message : 'unknown error'}`)
      }
    }

    if (rule.type === 'genai') {
      if (!rule.value || typeof rule.value !== 'object') {
        throw new Error('GenAI must be an object')
      }

      const { model, temperature, top_p, system_prompt, query } = rule.value
      if (!model || typeof model !== 'string') throw new Error('GenAI missing model')
      if (temperature === undefined || typeof temperature !== 'number') throw new Error('GenAI missing temperature')
      if (top_p === undefined || typeof top_p !== 'number') throw new Error('GenAI missing top_p')
      if (!system_prompt || typeof system_prompt !== 'string') throw new Error('GenAI missing system_prompt')
      if (!query || typeof query !== 'string') throw new Error('GenAI missing query')
    }

    if (rule.type === 'similarity') {
      if (!rule.value || typeof rule.value !== 'object') {
        throw new Error('Similarity must be an object')
      }
      const { threshold } = rule.value
      if (threshold === undefined || typeof threshold !== 'number') throw new Error('Similarity missing threshold')
      if (threshold < 0 || threshold > 1) throw new Error('Similarity threshold must be between 0 and 1')
    }
  }
}
