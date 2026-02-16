/**
 * Layout engine for positioning nodes in the visual editor
 */

export interface LayoutOptions {
  direction?: 'TB' | 'LR' | 'BT' | 'RL'
  spacing?: {
    horizontal: number
    vertical: number
  }
}

const DEFAULT_OPTIONS: Required<LayoutOptions> = {
  direction: 'TB',
  spacing: {
    horizontal: 250,
    vertical: 150,
  },
}

export function applyHierarchicalLayout(nodes: any[], options?: LayoutOptions): any[] {
  const opts = { ...DEFAULT_OPTIONS, ...options }
  const outgoing = new Map<string, string[]>()
  const incoming = new Map<string, number>()

  nodes.forEach((node) => {
    outgoing.set(node.id, [])
    incoming.set(node.id, 0)
  })

  const levels = new Map<string, number>()
  const visited = new Set<string>()

  function assignLevel(nodeId: string, level: number): void {
    if (visited.has(nodeId)) return
    visited.add(nodeId)
    levels.set(nodeId, level)

    const children = outgoing.get(nodeId) || []
    children.forEach((childId) => {
      assignLevel(childId, level + 1)
    })
  }

  nodes.forEach((root) => {
    assignLevel(root.id, 0)
  })

  const levelGroups = new Map<number, any[]>()
  nodes.forEach((node) => {
    const level = levels.get(node.id) || 0
    if (!levelGroups.has(level)) {
      levelGroups.set(level, [])
    }
    levelGroups.get(level)!.push(node)
  })

  const positionedNodes = nodes.map((node) => {
    const level = levels.get(node.id) || 0
    const nodesInLevel = levelGroups.get(level) || []
    const indexInLevel = nodesInLevel.indexOf(node)
    const countInLevel = nodesInLevel.length

    let x = 0
    let y = 0

    if (opts.direction === 'TB') {
      x = (indexInLevel - countInLevel / 2) * opts.spacing.horizontal + 400
      y = level * opts.spacing.vertical + 100
    } else if (opts.direction === 'LR') {
      x = level * opts.spacing.vertical + 100
      y = (indexInLevel - countInLevel / 2) * opts.spacing.horizontal + 400
    } else if (opts.direction === 'BT') {
      x = (indexInLevel - countInLevel / 2) * opts.spacing.horizontal + 400
      y = -level * opts.spacing.vertical
    } else {
      x = -level * opts.spacing.vertical
      y = (indexInLevel - countInLevel / 2) * opts.spacing.horizontal + 400
    }

    return {
      ...node,
      position: { x: Math.round(x), y: Math.round(y) },
    }
  })

  return positionedNodes
}

export function applyGridLayout(nodes: any[], cols = 3): any[] {
  return nodes.map((node, idx) => {
    const row = Math.floor(idx / cols)
    const col = idx % cols

    return {
      ...node,
      position: {
        x: col * 250 + 100,
        y: row * 150 + 100,
      },
    }
  })
}

export function applyRadialLayout(nodes: any[], center = { x: 500, y: 400 }): any[] {
  if (nodes.length === 0) return nodes

  const radius = 150
  const angleSlice = (2 * Math.PI) / nodes.length

  return nodes.map((node, idx) => {
    const angle = angleSlice * idx
    const x = center.x + radius * Math.cos(angle)
    const y = center.y + radius * Math.sin(angle)

    return {
      ...node,
      position: {
        x: Math.round(x),
        y: Math.round(y),
      },
    }
  })
}

export function fitNodesToBounds(nodes: any[], bounds = { width: 1000, height: 800 }): any[] {
  if (nodes.length === 0) return nodes

  let minX = Infinity,
    maxX = -Infinity
  let minY = Infinity,
    maxY = -Infinity

  nodes.forEach((node) => {
    minX = Math.min(minX, node.position.x)
    maxX = Math.max(maxX, node.position.x)
    minY = Math.min(minY, node.position.y)
    maxY = Math.max(maxY, node.position.y)
  })

  const width = maxX - minX
  const height = maxY - minY
  const padding = 50

  const scaleX = width > 0 ? (bounds.width - padding * 2) / width : 1
  const scaleY = height > 0 ? (bounds.height - padding * 2) / height : 1
  const scale = Math.min(scaleX, scaleY, 1)

  const centerX = bounds.width / 2 - ((minX + maxX) / 2) * scale
  const centerY = bounds.height / 2 - ((minY + maxY) / 2) * scale

  return nodes.map((node) => ({
    ...node,
    position: {
      x: Math.round(node.position.x * scale + centerX),
      y: Math.round(node.position.y * scale + centerY),
    },
  }))
}
