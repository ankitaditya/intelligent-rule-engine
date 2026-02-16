/**
 * Bidirectional conversion between JSON rules and visual node structure
 */

import { v4 as uuidv4 } from 'uuid'

export function ruleToVisualFlow(rule: any): { nodes: any[]; edges: any[]; success: boolean; error?: string } {
  if (!rule) {
    return {
      nodes: [],
      edges: [],
      success: true,
    }
  }

  try {
    const nodes: any[] = []
    const edges: any[] = []

    function traverseRule(ruleNode: any, position: string = 'root'): string {
      const nodeId = uuidv4()
      const yOffset = nodes.length * 120
      const xOffset = position === 'left' ? -200 : position === 'right' ? 200 : 0

      if (ruleNode.op) {
        const operatorNode = {
          id: nodeId,
          type: 'operator',
          position: { x: 100 + xOffset, y: yOffset },
          data: {
            operator: ruleNode.op,
            label: ruleNode.op,
            onDelete: null,
          },
        }
        nodes.push(operatorNode)

        if (ruleNode.left) {
          const leftChildId = traverseRule(ruleNode.left, 'left')
          edges.push({
            id: `${nodeId}-${leftChildId}-left`,
            source: nodeId,
            target: leftChildId,
            type: 'left',
          })
        }

        if (ruleNode.right) {
          const rightChildId = traverseRule(ruleNode.right, 'right')
          edges.push({
            id: `${nodeId}-${rightChildId}-right`,
            source: nodeId,
            target: rightChildId,
            type: 'right',
          })
        }
      } else if (ruleNode.keyword !== undefined) {
        const keywordNode = {
          id: nodeId,
          type: 'keyword',
          position: { x: 100 + xOffset, y: yOffset },
          data: {
            value: ruleNode.keyword,
            label: `Keyword: "${ruleNode.keyword}"`,
            onDelete: null,
          },
        }
        nodes.push(keywordNode)
      } else if (ruleNode.regex !== undefined) {
        const regexNode = {
          id: nodeId,
          type: 'regex',
          position: { x: 100 + xOffset, y: yOffset },
          data: {
            value: ruleNode.regex,
            label: `Regex: "${ruleNode.regex}"`,
            onDelete: null,
          },
        }
        nodes.push(regexNode)
      } else if (ruleNode.genai) {
        const genaiNode = {
          id: nodeId,
          type: 'genai',
          position: { x: 100 + xOffset, y: yOffset },
          data: {
            model: ruleNode.genai.model,
            temperature: ruleNode.genai.temperature,
            top_p: ruleNode.genai.top_p,
            system_prompt: ruleNode.genai.system_prompt,
            query: ruleNode.genai.query,
            label: `GenAI: ${ruleNode.genai.model}`,
            onDelete: null,
          },
        }
        nodes.push(genaiNode)
      } else if (ruleNode.similarity) {
        const similarityNode = {
          id: nodeId,
          type: 'similarity',
          position: { x: 100 + xOffset, y: yOffset },
          data: {
            threshold: ruleNode.similarity.threshold,
            reference_texts: ruleNode.similarity.reference_texts,
            description: ruleNode.similarity.description,
            label: `Similarity: ${ruleNode.similarity.threshold}`,
            onDelete: null,
          },
        }
        nodes.push(similarityNode)
      }

      return nodeId
    }

    traverseRule(rule)

    return {
      nodes,
      edges,
      success: true,
    }
  } catch (error) {
    return {
      nodes: [],
      edges: [],
      success: false,
      error: error instanceof Error ? error.message : 'Failed to convert rule to visual flow',
    }
  }
}

export function visualFlowToRule(nodes: any[], edges: any[]): { rule: any; success: boolean; error?: string } {
  try {
    if (nodes.length === 0) {
      return { rule: null, success: true }
    }

    const incomingIds = new Set(edges.map((e) => e.target))
    const rootNodes = nodes.filter((n) => n.type === 'operator' && !incomingIds.has(n.id))
    const rootNode = rootNodes.length > 0 ? rootNodes[0] : nodes[0]

    if (!rootNode) {
      return { rule: null, success: true }
    }

    const rule = reconstructRule(rootNode, nodes, edges)
    return { rule, success: true }
  } catch (error) {
    return {
      rule: null,
      success: false,
      error: error instanceof Error ? error.message : 'Failed to convert visual flow to rule',
    }
  }
}

function reconstructRule(node: any, nodes: any[], edges: any[]): any {
  if (node.type === 'operator') {
    const operator = node.data.operator

    const leftEdge = edges.find((e) => e.source === node.id && e.type === 'left')
    const rightEdge = edges.find((e) => e.source === node.id && e.type === 'right')

    const left = leftEdge ? reconstructRule(nodes.find((n) => n.id === leftEdge.target), nodes, edges) : undefined
    const right = rightEdge ? reconstructRule(nodes.find((n) => n.id === rightEdge.target), nodes, edges) : undefined

    return {
      op: operator,
      ...(left && { left }),
      ...(right && { right }),
    }
  } else if (node.type === 'keyword') {
    return { keyword: node.data.value }
  } else if (node.type === 'regex') {
    return { regex: node.data.value }
  } else if (node.type === 'genai') {
    return {
      genai: {
        model: node.data.model,
        temperature: node.data.temperature,
        top_p: node.data.top_p,
        system_prompt: node.data.system_prompt,
        query: node.data.query,
      },
    }
  }

  return {}
}

export function validateRule(rule: any): { valid: boolean; errors: string[] } {
  const errors: string[] = []

  function validate(node: any, depth = 0): void {
    if (depth > 20) {
      errors.push('Rule depth exceeds maximum (20 levels)')
      return
    }

    if (node.op) {
      if (!['AND', 'OR'].includes(node.op)) {
        errors.push(`Invalid operator: ${node.op}`)
      }
      if (node.left) validate(node.left, depth + 1)
      if (node.right) validate(node.right, depth + 1)
      if (!node.left && !node.right) {
        errors.push('Operator node must have at least one child')
      }
    } else if (typeof node.keyword === 'string') {
      if (node.keyword.trim() === '') {
        errors.push('Keyword cannot be empty')
      }
    } else if (typeof node.regex === 'string') {
      if (node.regex.trim() === '') {
        errors.push('Regex pattern cannot be empty')
      }
      try {
        new RegExp(node.regex)
      } catch (e) {
        errors.push(`Invalid regex pattern`)
      }
    } else if (node.genai) {
      if (!node.genai.model) errors.push('GenAI node must have a model')
      if (!node.genai.system_prompt) errors.push('GenAI node must have a system_prompt')
      if (!node.genai.query) errors.push('GenAI node must have a query')
    } else if (node.similarity) {
      if (node.similarity.threshold !== undefined && (typeof node.similarity.threshold !== 'number' || node.similarity.threshold < 0 || node.similarity.threshold > 1)) {
        errors.push('Similarity threshold must be a number between 0 and 1')
      }
    }
  }

  if (rule) validate(rule)
  return { valid: errors.length === 0, errors }
}
