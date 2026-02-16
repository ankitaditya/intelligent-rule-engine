import { useCallback, useState, useEffect } from 'react'
import ReactFlow, {
  addEdge,
  useNodesState,
  useEdgesState,
  Controls,
  Background,
  Panel,
} from 'reactflow'
import type { Node, Connection } from 'reactflow'
import { Plus, Save, Trash2, Layout, AlertCircle, Zap } from 'lucide-react'
import { v4 as uuidv4 } from 'uuid'
import { KeywordNode, RegexNode, GenAINode, OperatorNode } from './nodes'
import {
  ruleToVisualFlow,
  visualFlowToRule,
  validateRule,
} from './utils/ruleConversion'
import { applyHierarchicalLayout, fitNodesToBounds } from './utils/layoutEngine'
import 'reactflow/dist/style.css'
import './styles/visualEditor.css'

interface RuleNode {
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
}

interface VisualRuleEditorProps {
  rule?: RuleNode | null
  onRuleChange?: (rule: RuleNode | null) => void
  readOnly?: boolean
}

const nodeTypes = {
  keyword: KeywordNode,
  regex: RegexNode,
  genai: GenAINode,
  operator: OperatorNode,
}

export function VisualRuleEditor({ rule, onRuleChange, readOnly = false }: VisualRuleEditorProps) {
  const [nodes, setNodes, onNodesChange] = useNodesState<any>([])
  const [edges, setEdges, onEdgesChange] = useEdgesState<any>([])
  const [errors, setErrors] = useState<string[]>([])
  const [warnings, setWarnings] = useState<string[]>([])

  // Load rule into visual editor
  useEffect(() => {
    if (rule) {
      const result = ruleToVisualFlow(rule)
      if (result.success) {
        setNodes(result.nodes)
        setEdges(result.edges)
        setErrors([])
      } else {
        setErrors([result.error || 'Failed to load rule'])
      }
    } else {
      setNodes([])
      setEdges([])
      setErrors([])
    }
  }, [rule, setNodes, setEdges])

  // Handle node creation
  const addKeywordNode = useCallback(() => {
    const newNode: Node = {
      id: uuidv4(),
      type: 'keyword',
      position: { x: Math.random() * 400, y: Math.random() * 400 },
      data: {
        value: 'new keyword',
        label: 'Keyword: "new keyword"',
        onDelete: handleNodeDelete,
        onUpdate: handleNodeUpdate,
      },
    }
    setNodes((nds) => [...nds, newNode])
  }, [setNodes])

  const addRegexNode = useCallback(() => {
    const newNode: Node = {
      id: uuidv4(),
      type: 'regex',
      position: { x: Math.random() * 400, y: Math.random() * 400 },
      data: {
        value: '.*',
        label: 'Regex: ".*"',
        onDelete: handleNodeDelete,
        onUpdate: handleNodeUpdate,
      },
    }
    setNodes((nds) => [...nds, newNode])
  }, [setNodes])

  const addGenAINode = useCallback(() => {
    const newNode: Node = {
      id: uuidv4(),
      type: 'genai',
      position: { x: Math.random() * 400, y: Math.random() * 400 },
      data: {
        model: 'gpt-4.1',
        temperature: 0.3,
        top_p: 0.1,
        system_prompt: 'You are a helpful assistant.',
        query: 'Analyze: {{input}}',
        label: 'GenAI: gpt-4.1',
        onDelete: handleNodeDelete,
        onUpdate: handleNodeUpdate,
      },
    }
    setNodes((nds) => [...nds, newNode])
  }, [setNodes])

  const addOperatorNode = useCallback((operator: 'AND' | 'OR') => {
    const newNode: Node = {
      id: uuidv4(),
      type: 'operator',
      position: { x: Math.random() * 400, y: Math.random() * 400 },
      data: {
        operator,
        label: operator,
        onDelete: handleNodeDelete,
      },
    }
    setNodes((nds) => [...nds, newNode])
  }, [setNodes])

  // Handle node deletion
  const handleNodeDelete = useCallback((nodeId: string) => {
    setNodes((nds) => nds.filter((n) => n.id !== nodeId))
    setEdges((eds) => eds.filter((e) => e.source !== nodeId && e.target !== nodeId))
  }, [setNodes, setEdges])

  // Handle node updates
  const handleNodeUpdate = useCallback(
    (nodeId: string, data: any) => {
      setNodes((nds) =>
        nds.map((n) =>
          n.id === nodeId
            ? {
                ...n,
                data: {
                  ...n.data,
                  ...data,
                  onDelete: handleNodeDelete,
                  onUpdate: handleNodeUpdate,
                },
              }
            : n
        )
      )
    },
    [setNodes, handleNodeDelete]
  )

  // Handle connections
  const onConnect = useCallback(
    (connection: Connection) => {
      setEdges((eds) => addEdge(connection, eds))
    },
    [setEdges]
  )

  // Convert visual to rule and save
  const handleSaveRule = useCallback(() => {
    const result = visualFlowToRule(nodes, edges)
    if (result.success) {
      if (result.rule) {
        const validation = validateRule(result.rule)
        if (validation.valid) {
          onRuleChange?.(result.rule)
          setErrors([])
          setWarnings([])
        } else {
          setErrors(validation.errors)
          setWarnings([])
        }
      } else {
        onRuleChange?.(null)
        setErrors([])
      }
    } else {
      setErrors([result.error || 'Failed to convert rule'])
    }
  }, [nodes, edges, onRuleChange])

  // Auto-layout nodes
  const handleAutoLayout = useCallback(() => {
    const layoutedNodes = applyHierarchicalLayout(nodes as any)
    const fittedNodes = fitNodesToBounds(layoutedNodes)
    setNodes(fittedNodes)
  }, [nodes, setNodes])

  // Clear all
  const handleClear = useCallback(() => {
    if (confirm('Clear all nodes and edges?')) {
      setNodes([])
      setEdges([])
      onRuleChange?.(null)
    }
  }, [setNodes, setEdges, onRuleChange])

  return (
    <div className="w-full h-full flex flex-col bg-white">
      {/* Toolbar */}
      <div className="px-4 py-3 border-b border-gray-200 bg-gray-50 flex items-center gap-2 flex-wrap">
        <div className="flex gap-2">
          <button
            onClick={addKeywordNode}
            disabled={readOnly}
            className="px-3 py-1 bg-green-500 text-white rounded text-xs font-medium hover:bg-green-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Plus size={16} /> Keyword
          </button>
          <button
            onClick={addRegexNode}
            disabled={readOnly}
            className="px-3 py-1 bg-orange-500 text-white rounded text-xs font-medium hover:bg-orange-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Plus size={16} /> Regex
          </button>
          <button
            onClick={addGenAINode}
            disabled={readOnly}
            className="px-3 py-1 bg-purple-500 text-white rounded text-xs font-medium hover:bg-purple-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Plus size={16} /> GenAI
          </button>
          <div className="border-l border-gray-300 mx-1" />
          <button
            onClick={() => addOperatorNode('AND')}
            disabled={readOnly}
            className="px-3 py-1 bg-red-500 text-white rounded text-xs font-medium hover:bg-red-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Plus size={16} /> AND
          </button>
          <button
            onClick={() => addOperatorNode('OR')}
            disabled={readOnly}
            className="px-3 py-1 bg-blue-500 text-white rounded text-xs font-medium hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Plus size={16} /> OR
          </button>
        </div>

        <div className="border-l border-gray-300 mx-1" />

        <div className="flex gap-2">
          <button
            onClick={handleAutoLayout}
            disabled={readOnly || nodes.length === 0}
            className="px-3 py-1 bg-indigo-500 text-white rounded text-xs font-medium hover:bg-indigo-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Layout size={16} /> Layout
          </button>
          <button
            onClick={handleSaveRule}
            disabled={readOnly}
            className="px-3 py-1 bg-emerald-500 text-white rounded text-xs font-medium hover:bg-emerald-600 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Save size={16} /> Save Rule
          </button>
          <button
            onClick={handleClear}
            disabled={readOnly || nodes.length === 0}
            className="px-3 py-1 bg-red-600 text-white rounded text-xs font-medium hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-1"
          >
            <Trash2 size={16} /> Clear
          </button>
        </div>
      </div>

      {/* Error/Warning Messages */}
      {(errors.length > 0 || warnings.length > 0) && (
        <div className="px-4 py-2 bg-red-50 border-b border-red-200 text-xs">
          {errors.map((err, i) => (
            <div key={`error-${i}`} className="text-red-700 flex items-center gap-2">
              <AlertCircle size={16} />
              {err}
            </div>
          ))}
          {warnings.map((warn, i) => (
            <div key={`warn-${i}`} className="text-orange-700 flex items-center gap-2">
              <Zap size={16} />
              {warn}
            </div>
          ))}
        </div>
      )}

      {/* Canvas */}
      <div className="flex-1 relative">
        <ReactFlow
          nodes={nodes.map((n: Node) => ({
            ...n,
            data: {
              ...n.data,
              onDelete: handleNodeDelete,
              onUpdate: handleNodeUpdate,
            },
          }))}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          nodeTypes={nodeTypes}
          fitView
        >
          <Background />
          <Controls />
          <Panel position="top-left" className="!m-0 !p-0 !border-0 !bg-transparent">
            <div className="text-xs text-gray-500 p-2">
              Nodes: {nodes.length} | Edges: {edges.length}
            </div>
          </Panel>
        </ReactFlow>
      </div>
    </div>
  )
}
