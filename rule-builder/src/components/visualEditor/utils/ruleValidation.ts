/**
 * Rule validation utilities
 */

export function validateVisualStructure(nodes: any[], edges: any[]): { valid: boolean; errors: string[]; warnings: string[] } {
  const errors: string[] = []
  const warnings: string[] = []

  const nodeIds = new Set<string>()
  nodes.forEach((node) => {
    if (nodeIds.has(node.id)) {
      errors.push(`Duplicate node ID: ${node.id}`)
    }
    nodeIds.add(node.id)
  })

  edges.forEach((edge) => {
    if (!nodeIds.has(edge.source)) {
      errors.push(`Edge references non-existent source node: ${edge.source}`)
    }
    if (!nodeIds.has(edge.target)) {
      errors.push(`Edge references non-existent target node: ${edge.target}`)
    }
  })

  const incomingCount = new Map<string, number>()
  nodes.forEach((node) => {
    incomingCount.set(node.id, 0)
  })

  edges.forEach((edge) => {
    incomingCount.set(edge.target, (incomingCount.get(edge.target) || 0) + 1)
  })

  nodes.forEach((node) => {
    if (node.type === 'operator' && incomingCount.get(node.id)! > 1) {
      warnings.push(`Operator node ${node.id} has multiple parent connections`)
    }
    if (node.type !== 'operator' && incomingCount.get(node.id)! > 1) {
      errors.push(`Leaf node ${node.id} cannot have multiple parent connections`)
    }
  })

  return {
    valid: errors.length === 0,
    errors,
    warnings,
  }
}
