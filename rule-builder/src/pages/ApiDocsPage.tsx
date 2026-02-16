/**
 * API Documentation Page
 *
 * Custom interactive API docs with sample code in curl, Python, and JavaScript.
 * Authorization via API key from Settings → API Keys.
 */

import { useState, useCallback, useMemo } from 'react'
import { useTheme } from '../hooks/useTheme'
import {
  Copy, Check, ChevronDown, ChevronRight, Key, BookOpen,
  Shield, Play, Server, Database, Brain, BarChart3, FileText,
  Layers, Send, Loader, X,
} from 'lucide-react'
import { API_BASE_URL } from '../api/apiClient'
import { MonacoEditor } from '../components/ui/MonacoEditor'

// ─── Types ──────────────────────────────────────────────────────────────────

type HttpMethod = 'GET' | 'POST' | 'PUT' | 'DELETE'
type CodeLang = 'curl' | 'python' | 'javascript'

interface Endpoint {
  method: HttpMethod
  path: string
  summary: string
  description?: string
  auth: boolean
  body?: Record<string, any>
}

interface EndpointGroup {
  label: string
  icon: React.ReactNode
  color: string
  endpoints: Endpoint[]
}

// ─── Endpoint Definitions ───────────────────────────────────────────────────

const ENDPOINT_GROUPS: EndpointGroup[] = [
  {
    label: 'Authentication',
    icon: <Shield size={16} />,
    color: '#e5a00d',
    endpoints: [
      {
        method: 'POST', path: '/api/v1/auth/token', summary: 'Exchange token',
        description: 'Exchange an Entra ID token for a JWT access token.',
        auth: false, body: { id_token: '<ENTRA_ID_TOKEN>' },
      },
      {
        method: 'POST', path: '/api/v1/auth/refresh', summary: 'Refresh JWT',
        description: 'Refresh an expired access token using the refresh token.',
        auth: false, body: { refresh_token: '<REFRESH_TOKEN>' },
      },
      {
        method: 'GET', path: '/api/v1/auth/me', summary: 'Get current user',
        description: 'Returns the authenticated user profile.', auth: true,
      },
      {
        method: 'POST', path: '/api/v1/auth/api-keys', summary: 'Create API key',
        description: 'Generate a new API key. The plain key is only shown once.', auth: true,
        body: { name: 'My API Key' },
      },
      {
        method: 'GET', path: '/api/v1/auth/api-keys', summary: 'List API keys',
        description: 'List all API keys for the authenticated user.', auth: true,
      },
      {
        method: 'DELETE', path: '/api/v1/auth/api-keys/{key_id}', summary: 'Delete API key',
        description: 'Revoke and delete an API key.', auth: true,
      },
    ],
  },
  {
    label: 'Evaluation',
    icon: <Play size={16} />,
    color: '#22c55e',
    endpoints: [
      {
        method: 'POST', path: '/api/v1/evaluate', summary: 'Evaluate text',
        description: 'Evaluate text against all active rules.', auth: true,
        body: { text: 'Sample email body text to classify' },
      },
      {
        method: 'POST', path: '/api/v1/evaluate/with-criteria', summary: 'Evaluate with criteria',
        description: 'Evaluate text against specific or all criteria classes.', auth: true,
        body: { text: 'Sample text', criteria_classes: ['ati_ressup.criteria_1'] },
      },
      {
        method: 'POST', path: '/api/v1/evaluate/rule/{rule_id}', summary: 'Evaluate against rule set',
        description: 'Evaluate text or JSON against a published rule set by ID.', auth: true,
        body: { text: 'Sample email text' },
      },
      {
        method: 'POST', path: '/api/v1/batch-evaluate', summary: 'Start batch evaluation',
        description: 'Submit a batch of texts for async evaluation. Returns a job_id.', auth: true,
        body: { texts: ['text 1', 'text 2'], criteria_id: null },
      },
      {
        method: 'GET', path: '/api/v1/batch-evaluate/{job_id}', summary: 'Batch job status',
        description: 'Get the status and progress of a batch evaluation job.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/batch-evaluate/{job_id}/results', summary: 'Batch results',
        description: 'Get results for a completed batch evaluation job.', auth: true,
      },
    ],
  },
  {
    label: 'Criteria',
    icon: <FileText size={16} />,
    color: '#3b82f6',
    endpoints: [
      {
        method: 'GET', path: '/api/v1/criteria', summary: 'List all criteria',
        description: 'Get all active criteria with their rules.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/criteria/{class_name}', summary: 'Get criteria',
        description: 'Get the active criteria rule for a specific class.', auth: true,
      },
      {
        method: 'POST', path: '/api/v1/criteria/{class_name}', summary: 'Create/update criteria',
        description: 'Save a new version of criteria for a class.', auth: true,
        body: {
          rule: { op: 'OR', left: { keyword: 'refund' }, right: { regex: 'chargeback|dispute' } },
          description: 'Updated rule',
          created_by: 'api-user',
        },
      },
      {
        method: 'GET', path: '/api/v1/criteria/{class_name}/versions', summary: 'List versions',
        description: 'Get all versions of a criteria class.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/criteria/{class_name}/versions/{version_id}', summary: 'Get version',
        description: 'Get a specific version of criteria.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/criteria/{class_name}/versions/{version_id}/rule', summary: 'Get rule JSON',
        description: 'Get only the rule JSON for a specific version (no metadata).', auth: true,
      },
      {
        method: 'POST', path: '/api/v1/criteria/{class_name}/rule-preview', summary: 'Preview rule',
        description: 'Validate and preview a rule before saving.', auth: true,
        body: { rule: { op: 'AND', left: { keyword: 'test' }, right: { regex: 'pattern' } } },
      },
      {
        method: 'POST', path: '/api/v1/criteria/{old_class_name}/rename', summary: 'Rename criteria',
        description: 'Rename a criteria class.', auth: true,
        body: { new_class_name: 'new.class.name' },
      },
      {
        method: 'POST', path: '/api/v1/criteria/{class_name}/versions/{version_id}/activate', summary: 'Activate version',
        description: 'Activate a specific version of criteria.', auth: true,
      },
      {
        method: 'DELETE', path: '/api/v1/criteria/{class_name}', summary: 'Delete criteria',
        description: 'Delete all versions of a criteria class.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/criteria/all/tree', summary: 'Get criteria tree',
        description: 'Get a hierarchical tree view of all criteria.', auth: true,
      },
    ],
  },
  {
    label: 'Rule Sets',
    icon: <Layers size={16} />,
    color: '#10b981',
    endpoints: [
      {
        method: 'POST', path: '/api/v1/rule-sets/publish', summary: 'Publish rule set',
        description: 'Publish a new rule set from selected criteria classes. Creates a snapshot.', auth: true,
        body: { name: 'Production v1', description: 'Production release', classes: ['ati_ressup.criteria_1', 'close_as_clutter.criteria_1'] },
      },
      {
        method: 'GET', path: '/api/v1/rule-sets', summary: 'List rule sets',
        description: 'List all published rule sets for the current user.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/rule-sets/{rule_id}', summary: 'Get rule set',
        description: 'Get a specific published rule set by ID with all rules.', auth: true,
      },
      {
        method: 'DELETE', path: '/api/v1/rule-sets/{rule_id}', summary: 'Delete rule set',
        description: 'Delete a published rule set. Only the creator can delete.', auth: true,
      },
    ],
  },
  {
    label: 'Datasets',
    icon: <Database size={16} />,
    color: '#a855f7',
    endpoints: [
      {
        method: 'POST', path: '/api/v1/datasets', summary: 'Create dataset',
        description: 'Create a new dataset for evaluation.', auth: true,
        body: {
          name: 'my-dataset',
          source_type: 'MANUAL',
          records: [{ text: 'Sample text', category: 'ati_ressup' }],
        },
      },
      {
        method: 'GET', path: '/api/v1/datasets', summary: 'List datasets',
        description: 'List all datasets.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/datasets/categories/available', summary: 'Available categories',
        description: 'Get available categories for datasets.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/datasets/{dataset_id}', summary: 'Get dataset',
        description: 'Get a specific dataset with all records.', auth: true,
      },
      {
        method: 'PUT', path: '/api/v1/datasets/{dataset_id}', summary: 'Update dataset',
        description: 'Update dataset metadata or records.', auth: true,
        body: { name: 'updated-name' },
      },
      {
        method: 'GET', path: '/api/v1/datasets/templates/csv', summary: 'CSV template',
        description: 'Download a CSV template for dataset import.', auth: true,
      },
      {
        method: 'POST', path: '/api/v1/datasets/import/csv', summary: 'Import CSV',
        description: 'Import a dataset from a CSV file (multipart/form-data).', auth: true,
      },
      {
        method: 'POST', path: '/api/v1/datasets/{dataset_id}/generate-synthetic', summary: 'Generate synthetic data',
        description: 'Generate synthetic evaluation data for a dataset.', auth: true,
        body: { count: 10, categories: ['ati_ressup'] },
      },
      {
        method: 'POST', path: '/api/v1/datasets/{dataset_id}/evaluate', summary: 'Evaluate dataset',
        description: 'Start async evaluation of all records. Returns a job_id for SSE streaming.', auth: true,
        body: { investigate: false },
      },
      {
        method: 'GET', path: '/api/v1/datasets/{dataset_id}/evaluate/stream', summary: 'Stream evaluation (SSE)',
        description: 'Stream evaluation progress via Server-Sent Events. Pass token as query parameter.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/datasets/{dataset_id}/evaluate/status', summary: 'Evaluation status',
        description: 'Poll the evaluation job status and results.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/datasets/{dataset_id}/metrics', summary: 'Get metrics',
        description: 'Get cached evaluation metrics for a dataset.', auth: true,
      },
      {
        method: 'DELETE', path: '/api/v1/datasets/{dataset_id}/metrics', summary: 'Clear metrics',
        description: 'Delete cached evaluation metrics.', auth: true,
      },
      {
        method: 'DELETE', path: '/api/v1/datasets/{dataset_id}', summary: 'Delete dataset',
        description: 'Delete a dataset and all its records.', auth: true,
      },
    ],
  },
  {
    label: 'AI Rule Builder',
    icon: <Brain size={16} />,
    color: '#f59e0b',
    endpoints: [
      {
        method: 'POST', path: '/api/v1/ai/build-rule', summary: 'Generate rule',
        description: 'Generate a binary-tree rule from a natural language description.', auth: true,
        body: {
          description: 'Match emails about VCC overcharges or virtual card disputes',
          examples: ['VCC overcharge on booking #123'],
        },
      },
      {
        method: 'POST', path: '/api/v1/ai/refine-rule', summary: 'Refine rule',
        description: 'Refine an existing rule based on feedback.', auth: true,
        body: { rule: { keyword: 'vcc' }, feedback: 'Also match "virtual card" references' },
      },
      {
        method: 'POST', path: '/api/v1/ai/investigate-rules', summary: 'Investigate mismatches',
        description: 'Analyze mismatched records and suggest rule improvements.', auth: true,
        body: {
          mismatched_records: [{
            text: 'Sample text',
            expected_category: 'ati_ressup',
            predicted_category: 'no_match',
          }],
        },
      },
      {
        method: 'POST', path: '/api/v1/ai/apply-fix', summary: 'Apply AI fix',
        description: 'Generate an improved rule and save it as a new version.', auth: true,
        body: {
          class_name: 'ati_ressup',
          mismatched_records: [{ text: 'Sample text', expected_category: 'ati_ressup' }],
        },
      },
    ],
  },
  {
    label: 'Monitoring',
    icon: <BarChart3 size={16} />,
    color: '#06b6d4',
    endpoints: [
      {
        method: 'GET', path: '/api/v1/health', summary: 'Health check',
        description: 'Basic health check endpoint.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/health/detailed', summary: 'Detailed health',
        description: 'Detailed health check with dependency statuses.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/metrics', summary: 'Metrics',
        description: 'Application performance metrics.', auth: true,
      },
      {
        method: 'GET', path: '/api/v1/api/info', summary: 'API info',
        description: 'Get API version, capabilities, and available endpoint list.', auth: true,
      },
    ],
  },
]

// ─── Code Generators ────────────────────────────────────────────────────────

function generateCurl(ep: Endpoint, baseUrl: string, apiKey: string): string {
  const url = `${baseUrl}${ep.path}`
  const parts = [`curl -X ${ep.method} '${url}'`]
  if (ep.auth && apiKey) parts.push(`  -H 'Authorization: Bearer ${apiKey}'`)
  else if (ep.auth) parts.push(`  -H 'Authorization: Bearer YOUR_API_KEY'`)
  if (ep.body) {
    parts.push(`  -H 'Content-Type: application/json'`)
    parts.push(`  -d '${JSON.stringify(ep.body, null, 2)}'`)
  }
  return parts.join(' \\\n')
}

function generatePython(ep: Endpoint, baseUrl: string, apiKey: string): string {
  const key = apiKey || 'YOUR_API_KEY'
  const url = `${baseUrl}${ep.path}`
  let code = `import requests\n\n`
  if (ep.auth) code += `headers = {"Authorization": f"Bearer ${key}"}\n`
  if (ep.body) code += `payload = ${JSON.stringify(ep.body, null, 4)}\n`
  code += `\nresponse = requests.${ep.method.toLowerCase()}(\n    "${url}"`
  if (ep.auth) code += `,\n    headers=headers`
  if (ep.body) code += `,\n    json=payload`
  code += `\n)\nprint(response.json())`
  return code
}

function generateJavaScript(ep: Endpoint, baseUrl: string, apiKey: string): string {
  const key = apiKey || 'YOUR_API_KEY'
  const url = `${baseUrl}${ep.path}`
  let code = `const response = await fetch('${url}', {\n  method: '${ep.method}'`
  const hdrs: Record<string, string> = {}
  if (ep.auth) hdrs['Authorization'] = `Bearer ${key}`
  if (ep.body) hdrs['Content-Type'] = 'application/json'
  if (Object.keys(hdrs).length) code += `,\n  headers: ${JSON.stringify(hdrs, null, 4)}`
  if (ep.body) code += `,\n  body: JSON.stringify(${JSON.stringify(ep.body, null, 4)})`
  code += `\n});\n\nconst data = await response.json();\nconsole.log(data);`
  return code
}

// ─── Sub-components ─────────────────────────────────────────────────────────

const METHOD_COLORS: Record<HttpMethod, string> = {
  GET: '#22c55e',
  POST: '#3b82f6',
  PUT: '#f59e0b',
  DELETE: '#ef4444',
}

function MethodBadge({ method }: { method: HttpMethod }) {
  return (
    <span
      className="px-2 py-0.5 rounded text-xs font-bold font-mono inline-block min-w-[52px] text-center"
      style={{ backgroundColor: METHOD_COLORS[method] + '20', color: METHOD_COLORS[method] }}
    >
      {method}
    </span>
  )
}

function CodeBlock({ code, lang, colors }: { code: string; lang: string; colors: any }) {
  const [copied, setCopied] = useState(false)
  const handleCopy = () => {
    navigator.clipboard.writeText(code)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }
  return (
    <div className="relative group">
      <pre
        className="p-3 pt-6 rounded text-xs font-mono overflow-x-auto whitespace-pre"
        style={{ backgroundColor: colors.bgPrimary, color: colors.textPrimary, border: `1px solid ${colors.border}` }}
      >
        <code>{code}</code>
      </pre>
      <button
        onClick={handleCopy}
        className="absolute top-2 right-2 p-1 rounded opacity-0 group-hover:opacity-100 transition-opacity"
        style={{ backgroundColor: colors.bgTertiary }}
        title="Copy to clipboard"
      >
        {copied
          ? <Check size={14} style={{ color: colors.successGreen }} />
          : <Copy size={14} style={{ color: colors.textSecondary }} />}
      </button>
      <span className="absolute top-2 left-3 text-[10px] font-mono uppercase" style={{ color: colors.textTertiary }}>{lang}</span>
    </div>
  )
}

function CopyBtn({ text, colors }: { text: string; colors: any }) {
  const [copied, setCopied] = useState(false)
  return (
    <button
      onClick={() => { navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000) }}
      className="absolute top-2 right-2 p-1 rounded opacity-0 group-hover:opacity-100 transition-opacity"
      style={{ backgroundColor: colors.bgTertiary }}
    >
      {copied
        ? <Check size={14} style={{ color: colors.successGreen }} />
        : <Copy size={14} style={{ color: colors.textSecondary }} />}
    </button>
  )
}

function EndpointCard({ ep, baseUrl, apiKey, colors }: { ep: Endpoint; baseUrl: string; apiKey: string; colors: any }) {
  const [expanded, setExpanded] = useState(false)
  const [lang, setLang] = useState<CodeLang>('curl')
  const [showExecute, setShowExecute] = useState(false)
  const [reqPath, setReqPath] = useState(ep.path)
  const [reqBody, setReqBody] = useState(ep.body ? JSON.stringify(ep.body, null, 2) : '')
  const [response, setResponse] = useState<{ status: number; statusText: string; body: string; time: number } | null>(null)
  const [executing, setExecuting] = useState(false)

  const code = useMemo(() => {
    if (lang === 'curl') return generateCurl(ep, baseUrl, apiKey)
    if (lang === 'python') return generatePython(ep, baseUrl, apiKey)
    return generateJavaScript(ep, baseUrl, apiKey)
  }, [ep, baseUrl, apiKey, lang])

  const handleExecute = async () => {
    setExecuting(true)
    setResponse(null)
    const start = performance.now()
    try {
      const headers: Record<string, string> = {}
      if (ep.auth && apiKey) headers['Authorization'] = `Bearer ${apiKey}`
      if (ep.body || (ep.method === 'POST' || ep.method === 'PUT')) headers['Content-Type'] = 'application/json'

      const url = `${baseUrl}${reqPath}`
      const opts: RequestInit = { method: ep.method, headers }
      if (reqBody && (ep.method === 'POST' || ep.method === 'PUT')) {
        opts.body = reqBody
      }
      const res = await fetch(url, opts)
      const time = Math.round(performance.now() - start)
      let body: string
      const ct = res.headers.get('content-type') || ''
      if (ct.includes('json')) {
        const json = await res.json()
        body = JSON.stringify(json, null, 2)
      } else {
        body = await res.text()
      }
      setResponse({ status: res.status, statusText: res.statusText, body, time })
    } catch (err) {
      const time = Math.round(performance.now() - start)
      setResponse({ status: 0, statusText: 'Network Error', body: err instanceof Error ? err.message : 'Request failed', time })
    } finally {
      setExecuting(false)
    }
  }

  return (
    <div
      className="rounded border transition-colors"
      style={{ borderColor: colors.border, backgroundColor: expanded ? colors.bgSecondary : 'transparent' }}
    >
      <button
        className="w-full flex items-center gap-3 px-4 py-2.5 text-left transition-colors"
        style={{ color: colors.textPrimary }}
        onClick={() => setExpanded(!expanded)}
      >
        {expanded
          ? <ChevronDown size={14} style={{ color: colors.textTertiary }} />
          : <ChevronRight size={14} style={{ color: colors.textTertiary }} />}
        <MethodBadge method={ep.method} />
        <span className="font-mono text-sm flex-1" style={{ color: colors.textPrimary }}>{ep.path}</span>
        <span className="text-xs hidden sm:inline" style={{ color: colors.textSecondary }}>{ep.summary}</span>
        {ep.auth && <span title="Requires API key"><Key size={12} style={{ color: colors.warningOrange }} /></span>}
      </button>

      {expanded && (
        <div className="px-4 pb-4 space-y-3">
          {ep.description && (
            <p className="text-sm" style={{ color: colors.textSecondary }}>{ep.description}</p>
          )}

          {/* Lang tabs + Execute toggle */}
          <div className="flex items-center gap-1">
            {(['curl', 'python', 'javascript'] as CodeLang[]).map(l => (
              <button
                key={l}
                onClick={() => { setLang(l); setShowExecute(false) }}
                className="px-3 py-1 rounded text-xs font-medium transition-colors"
                style={{
                  backgroundColor: lang === l && !showExecute ? colors.brandRed + '20' : colors.bgTertiary,
                  color: lang === l && !showExecute ? colors.brandRed : colors.textSecondary,
                  border: lang === l && !showExecute ? `1px solid ${colors.brandRed}40` : '1px solid transparent',
                }}
              >
                {l === 'javascript' ? 'JavaScript' : l.charAt(0).toUpperCase() + l.slice(1)}
              </button>
            ))}
            <div className="flex-1" />
            <button
              onClick={() => setShowExecute(!showExecute)}
              className="px-3 py-1 rounded text-xs font-medium flex items-center gap-1.5 transition-colors"
              style={{
                backgroundColor: showExecute ? colors.successGreen + '20' : colors.bgTertiary,
                color: showExecute ? colors.successGreen : colors.textSecondary,
                border: showExecute ? `1px solid ${colors.successGreen}40` : `1px solid ${colors.border}`,
              }}
            >
              <Send size={11} />
              Try it
            </button>
          </div>

          {/* Code view */}
          {!showExecute && <CodeBlock code={code} lang={lang} colors={colors} />}

          {/* Execute panel */}
          {showExecute && (
            <div className="space-y-2">
              {/* Path */}
              <div>
                <label className="text-[10px] font-mono uppercase block mb-1" style={{ color: colors.textTertiary }}>URL</label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={reqPath}
                    onChange={e => setReqPath(e.target.value)}
                    className="flex-1 px-2 py-1.5 rounded text-xs font-mono"
                    style={{ backgroundColor: colors.bgPrimary, color: colors.textPrimary, border: `1px solid ${colors.border}` }}
                  />
                </div>
              </div>

              {/* Body */}
              {(ep.method === 'POST' || ep.method === 'PUT') && (
                <div>
                  <label className="text-[10px] font-mono uppercase block mb-1" style={{ color: colors.textTertiary }}>Body (JSON)</label>
                  <MonacoEditor
                    value={reqBody}
                    onChange={(val) => setReqBody(val)}
                    language="json"
                    height={`${Math.min(Math.max(reqBody.split('\n').length * 18, 60), 220)}px`}
                  />
                </div>
              )}

              {/* Execute button */}
              <div className="flex items-center gap-2">
                <button
                  onClick={handleExecute}
                  disabled={executing}
                  className="px-4 py-1.5 rounded text-xs font-medium flex items-center gap-1.5 transition-colors"
                  style={{
                    backgroundColor: executing ? colors.bgTertiary : colors.successGreen,
                    color: executing ? colors.textSecondary : '#fff',
                    opacity: executing ? 0.7 : 1,
                    cursor: executing ? 'not-allowed' : 'pointer',
                  }}
                >
                  {executing ? <Loader size={12} className="animate-spin" /> : <Send size={12} />}
                  {executing ? 'Sending...' : 'Send Request'}
                </button>
                {ep.auth && !apiKey && (
                  <span className="text-xs" style={{ color: colors.warningOrange }}>
                    ⚠ Set API key above to authenticate
                  </span>
                )}
                {response && (
                  <button
                    onClick={() => setResponse(null)}
                    className="ml-auto p-1 rounded"
                    style={{ color: colors.textTertiary }}
                  >
                    <X size={14} />
                  </button>
                )}
              </div>

              {/* Response */}
              {response && (
                <div className="space-y-1">
                  <div className="flex items-center gap-2 text-xs">
                    <span
                      className="px-2 py-0.5 rounded font-mono font-bold"
                      style={{
                        backgroundColor: (response.status >= 200 && response.status < 300 ? colors.successGreen : colors.errorRed) + '20',
                        color: response.status >= 200 && response.status < 300 ? colors.successGreen : colors.errorRed,
                      }}
                    >
                      {response.status} {response.statusText}
                    </span>
                    <span style={{ color: colors.textTertiary }}>{response.time}ms</span>
                  </div>
                  <div className="relative group">
                    <pre
                      className="p-3 rounded text-xs font-mono overflow-x-auto whitespace-pre max-h-80 overflow-y-auto"
                      style={{ backgroundColor: colors.bgPrimary, color: colors.textPrimary, border: `1px solid ${colors.border}` }}
                    >
                      {response.body}
                    </pre>
                    <CopyBtn text={response.body} colors={colors} />
                  </div>
                </div>
              )}
            </div>
          )}

          {!showExecute && ep.body && (
            <details className="text-xs">
              <summary className="cursor-pointer font-medium" style={{ color: colors.textSecondary }}>
                Request Body Schema
              </summary>
              <pre
                className="mt-1 p-2 rounded font-mono overflow-x-auto"
                style={{ backgroundColor: colors.bgPrimary, color: colors.textTertiary, border: `1px solid ${colors.border}` }}
              >
                {JSON.stringify(ep.body, null, 2)}
              </pre>
            </details>
          )}
        </div>
      )}
    </div>
  )
}

// ─── Main Page ──────────────────────────────────────────────────────────────

export function ApiDocsPage() {
  const { colors } = useTheme()
  const [apiKey, setApiKey] = useState(() => localStorage.getItem('docs_api_key') || '')
  const [showKey, setShowKey] = useState(false)
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>(() =>
    Object.fromEntries(ENDPOINT_GROUPS.map(g => [g.label, true]))
  )
  const baseUrl = API_BASE_URL

  const handleApiKeyChange = useCallback((val: string) => {
    setApiKey(val)
    localStorage.setItem('docs_api_key', val)
  }, [])

  const toggleGroup = (label: string) => {
    setExpandedGroups(prev => ({ ...prev, [label]: !prev[label] }))
  }

  const totalEndpoints = ENDPOINT_GROUPS.reduce((sum, g) => sum + g.endpoints.length, 0)

  return (
    <div className="h-full w-full flex flex-col overflow-hidden" style={{ backgroundColor: colors.bgPrimary }}>
      {/* Header */}
      <div
        className="flex-shrink-0 border-b px-6 py-4"
        style={{ borderColor: colors.border, backgroundColor: colors.bgSecondary }}
      >
        <div className="flex items-center gap-3 mb-3">
          <BookOpen size={24} style={{ color: colors.brandRed }} />
          <div className="flex-1">
            <h1 className="text-xl font-bold" style={{ color: colors.textPrimary }}>
              API Documentation
            </h1>
            <p className="text-xs" style={{ color: colors.textSecondary }}>
              {totalEndpoints} endpoints &bull; Base URL:{' '}
              <code className="font-mono" style={{ color: colors.brandRed }}>{baseUrl}</code>
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Server size={14} style={{ color: colors.textTertiary }} />
            <span className="text-xs font-mono" style={{ color: colors.textTertiary }}>v1</span>
          </div>
        </div>

        {/* Authorization */}
        <div
          className="flex items-center gap-3 p-3 rounded"
          style={{ backgroundColor: colors.bgTertiary, border: `1px solid ${colors.border}` }}
        >
          <Key size={16} style={{ color: colors.warningOrange }} />
          <div className="flex-1">
            <label className="text-xs font-medium block mb-1" style={{ color: colors.textSecondary }}>
              API Key &mdash; paste from{' '}
              <a href="/settings" className="underline" style={{ color: colors.brandRed }}>
                Settings &rarr; API Keys
              </a>
            </label>
            <div className="flex gap-2">
              <input
                type={showKey ? 'text' : 'password'}
                value={apiKey}
                onChange={e => handleApiKeyChange(e.target.value)}
                placeholder="sk_rule_..."
                className="flex-1 px-2 py-1 rounded text-xs font-mono"
                style={{
                  backgroundColor: colors.bgPrimary,
                  color: colors.textPrimary,
                  border: `1px solid ${colors.border}`,
                }}
              />
              <button
                onClick={() => setShowKey(!showKey)}
                className="px-2 py-1 rounded text-xs"
                style={{
                  backgroundColor: colors.bgSecondary,
                  color: colors.textSecondary,
                  border: `1px solid ${colors.border}`,
                }}
              >
                {showKey ? 'Hide' : 'Show'}
              </button>
            </div>
          </div>
          {apiKey && (
            <div className="flex items-center gap-1">
              <Check size={14} style={{ color: colors.successGreen }} />
              <span className="text-xs" style={{ color: colors.successGreen }}>Set</span>
            </div>
          )}
        </div>
      </div>

      {/* Endpoint Groups */}
      <div className="flex-1 overflow-auto px-6 py-4 space-y-4">
        {ENDPOINT_GROUPS.map(group => (
          <div key={group.label} className="rounded-lg border" style={{ borderColor: colors.border }}>
            <button
              className="w-full flex items-center gap-3 px-4 py-3 text-left transition-colors rounded-t-lg"
              style={{ backgroundColor: colors.bgSecondary, color: colors.textPrimary }}
              onClick={() => toggleGroup(group.label)}
            >
              {expandedGroups[group.label]
                ? <ChevronDown size={16} style={{ color: colors.textTertiary }} />
                : <ChevronRight size={16} style={{ color: colors.textTertiary }} />}
              <span style={{ color: group.color }}>{group.icon}</span>
              <span className="font-semibold text-sm">{group.label}</span>
              <span
                className="text-xs px-2 py-0.5 rounded-full"
                style={{ backgroundColor: colors.bgTertiary, color: colors.textSecondary }}
              >
                {group.endpoints.length}
              </span>
            </button>

            {expandedGroups[group.label] && (
              <div className="px-3 pb-3 space-y-1">
                {group.endpoints.map((ep, i) => (
                  <EndpointCard
                    key={`${ep.method}-${ep.path}-${i}`}
                    ep={ep}
                    baseUrl={baseUrl}
                    apiKey={apiKey}
                    colors={colors}
                  />
                ))}
              </div>
            )}
          </div>
        ))}

        {/* Quick Start */}
        <div
          className="rounded-lg border p-4"
          style={{ borderColor: colors.border, backgroundColor: colors.bgSecondary }}
        >
          <h3 className="font-semibold text-sm mb-3" style={{ color: colors.textPrimary }}>
            ⚡ Quick Start
          </h3>
          <div className="space-y-3 text-sm" style={{ color: colors.textSecondary }}>
            {[
              {
                title: 'Get an API Key',
                text: <>Go to <a href="/settings" className="underline" style={{ color: colors.brandRed }}>Settings &rarr; API Keys</a> and create a new key. Paste it in the authorization field above.</>,
              },
              {
                title: 'Create Criteria Rules',
                text: <>Use the <a href="/" className="underline" style={{ color: colors.brandRed }}>Rule Builder</a> or <code className="font-mono text-xs" style={{ color: colors.textPrimary }}>POST /api/v1/criteria/&#123;class_name&#125;</code> to define rules.</>,
              },
              {
                title: 'Evaluate Text',
                text: <>Call <code className="font-mono text-xs" style={{ color: colors.textPrimary }}>POST /api/v1/evaluate</code> with your text to classify it against all active rules.</>,
              },
              {
                title: 'Evaluate Datasets',
                text: 'Upload a CSV dataset and evaluate all records to measure accuracy across categories.',
              },
            ].map((step, i) => (
              <div key={i} className="flex gap-3">
                <span
                  className="flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold"
                  style={{ backgroundColor: colors.brandRed + '20', color: colors.brandRed }}
                >
                  {i + 1}
                </span>
                <div>
                  <p className="font-medium" style={{ color: colors.textPrimary }}>{step.title}</p>
                  <p className="text-xs">{step.text}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Auth Info */}
        <div
          className="rounded-lg border p-4"
          style={{ borderColor: colors.border, backgroundColor: colors.bgSecondary }}
        >
          <h3 className="font-semibold text-sm mb-2" style={{ color: colors.textPrimary }}>
            🔐 Authentication
          </h3>
          <div className="text-xs space-y-2" style={{ color: colors.textSecondary }}>
            <p>
              All protected endpoints accept an{' '}
              <code
                className="font-mono px-1 rounded"
                style={{ backgroundColor: colors.bgTertiary, color: colors.textPrimary }}
              >
                Authorization: Bearer &lt;API_KEY&gt;
              </code>{' '}
              header.
            </p>
            <p>
              API keys start with{' '}
              <code
                className="font-mono px-1 rounded"
                style={{ backgroundColor: colors.bgTertiary, color: colors.textPrimary }}
              >
                sk_rule_
              </code>{' '}
              and can be created from{' '}
              <a href="/settings" className="underline" style={{ color: colors.brandRed }}>
                Settings
              </a>.
            </p>
            <p>
              Endpoints marked with{' '}
              <Key size={10} className="inline" style={{ color: colors.warningOrange }} />{' '}
              require authentication. Public endpoints (health, criteria read) do not.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default ApiDocsPage
