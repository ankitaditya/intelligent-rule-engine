import { useState } from 'react'
import { Play, Copy, Trash2, X } from 'lucide-react'
import { FaFilePen } from "react-icons/fa6"
import { useThemeContext } from '../context/ThemeContext'
import { ExplorerPanel, type SelectedVersion } from '../components/panels/ExplorerPanel'
import criteriaService from '../services/criteriaService'
import type { RuleNode } from '../services/criteriaService'

interface OpenTab {
  id: string
  className: string
  versionId: string
  rule?: RuleNode
  loading?: boolean
}

export function RuleEvaluator() {
  const { colors } = useThemeContext()
  const [emailText, setEmailText] = useState('')
  const [result, setResult] = useState<null | {
    category: string
    decision: string
    confidence: number
  }>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [copyHovered, setCopyHovered] = useState(false)
  const [clearHovered, setClearHovered] = useState(false)
  const [evaluateHovered, setEvaluateHovered] = useState(false)
  const [clearAllHovered, setClearAllHovered] = useState(false)
  const [openTabs, setOpenTabs] = useState<OpenTab[]>([])
  const [activeTabId, setActiveTabId] = useState<string | null>(null)

  // Handle selected versions from ExplorerPanel
  const handleSelectVersions = async (versions: SelectedVersion[]) => {
    const newTabs: OpenTab[] = versions.map(v => ({
      id: `${v.className}-${v.versionId}`,
      className: v.className,
      versionId: v.versionId,
      loading: true,
    }))
    
    setOpenTabs(newTabs)
    if (newTabs.length > 0) {
      setActiveTabId(newTabs[0].id)
    }

    // Load rules for all selected versions
    for (const tab of newTabs) {
      try {
        const ruleData = await criteriaService.fetchRuleForVersion(tab.className, tab.versionId)
        setOpenTabs(prev => 
          prev.map(t => 
            t.id === tab.id ? { ...t, rule: ruleData.rule, loading: false } : t
          )
        )
      } catch (err) {
        console.error(`Failed to load rule for ${tab.className}/${tab.versionId}:`, err)
        setOpenTabs(prev => 
          prev.map(t => 
            t.id === tab.id ? { ...t, loading: false } : t
          )
        )
      }
    }
  }

  const closeTab = (tabId: string) => {
    const newTabs = openTabs.filter(t => t.id !== tabId)
    setOpenTabs(newTabs)
    
    if (activeTabId === tabId) {
      setActiveTabId(newTabs.length > 0 ? newTabs[0].id : null)
    }
  }

  const activeTab = openTabs.find(t => t.id === activeTabId)

  const handleEvaluate = async () => {
    if (!emailText.trim()) return

    setIsLoading(true)
    await new Promise(resolve => setTimeout(resolve, 800))

    const mockResult = {
      category: emailText.includes('vcc') ? 'payment.virtual_card' : 'billing.general',
      decision: emailText.length > 20 ? 'match' : 'no_match',
      confidence: emailText.length > 20 ? 0.85 : 0.45,
    }

    setResult(mockResult)
    setIsLoading(false)
  }

  const handleCopy = () => {
    if (result) {
      navigator.clipboard.writeText(JSON.stringify(result, null, 2))
    }
  }

  return (
    <div 
      className="h-full w-full flex flex-row text-[#cccccc]"
      style={{ backgroundColor: colors.bgPrimary, color: colors.textPrimary }}
    >
      {/* Left: Explorer Panel */}
      <div style={{ width: '20%', borderRight: `1px solid ${colors.bgTertiary}` }}>
        <ExplorerPanel onSelectVersions={handleSelectVersions} />
      </div>

      {/* Right: Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Tabs Bar */}
        <div 
          className="flex items-center border-b overflow-x-auto"
          style={{ 
            backgroundColor: colors.bgPrimary,
            borderColor: colors.bgTertiary,
            minHeight: '40px'
          }}
        >
          {openTabs.length === 0 ? (
            <div className="px-4 py-2 text-xs" style={{ color: colors.textSecondary }}>
              Select versions from the explorer to open them
            </div>
          ) : (
            openTabs.map((tab) => (
              <div
                key={tab.id}
                onClick={() => setActiveTabId(tab.id)}
                className="flex items-center gap-2 px-3 py-2 border-b-2 cursor-pointer transition-colors text-xs whitespace-nowrap flex-shrink-0"
                style={{
                  backgroundColor: activeTabId === tab.id ? colors.bgSecondary : 'transparent',
                  borderColor: activeTabId === tab.id ? colors.brandRed : 'transparent',
                  color: activeTabId === tab.id ? colors.textPrimary : colors.textSecondary,
                }}
              >
                <FaFilePen size={12} />
                <span>{tab.className} | {tab.versionId}</span>
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    closeTab(tab.id)
                  }}
                  className="hover:opacity-70 transition-opacity"
                  title="Close tab"
                >
                  <X size={14} />
                </button>
              </div>
            ))
          )}
        </div>

        {/* Content Area */}
        <div className="flex-1 flex flex-col overflow-hidden">
          {openTabs.length === 0 ? (
            // Email evaluation section when no tabs
            <div className="flex-1 flex flex-col overflow-hidden">
              {/* Input Section */}
              <div 
                className="flex-1 flex flex-col border-b overflow-hidden"
                style={{ borderColor: colors.bgTertiary }}
              >
                <div 
                  className="px-4 py-3 border-b text-xs uppercase tracking-wider"
                  style={{ 
                    backgroundColor: colors.bgPrimary,
                    borderColor: colors.bgTertiary,
                    color: colors.textSecondary
                  }}
                >
                  Email Content
                </div>

                <textarea
                  value={emailText}
                  onChange={(e) => setEmailText(e.target.value)}
                  placeholder="Paste email content here... (e.g., 'We have a VCC overcharge issue')"
                  className="flex-1 p-4 font-mono text-xs resize-none border-none focus:outline-none"
                  style={{
                    backgroundColor: colors.bgSecondary,
                    color: colors.textPrimary
                  }}
                  spellCheck="false"
                />

                <div 
                  className="h-6 px-4 flex items-center border-t text-xs gap-6"
                  style={{ 
                    backgroundColor: colors.bgPrimary,
                    borderColor: colors.bgTertiary,
                    color: colors.textSecondary
                  }}
                >
                  <span>Characters: {emailText.length}</span>
                  <span>Words: {emailText.split(/\s+/).filter(w => w).length}</span>
                  <span>Lines: {emailText.split('\n').length}</span>
                </div>
              </div>

              {/* Output Section */}
              <div 
                className="flex-1 flex flex-col border-b overflow-hidden"
                style={{ borderColor: colors.bgTertiary }}
              >
                <div 
                  className="px-4 py-3 border-b text-xs uppercase tracking-wider flex items-center justify-between"
                  style={{ 
                    backgroundColor: colors.bgPrimary,
                    borderColor: colors.bgTertiary,
                    color: colors.textSecondary
                  }}
                >
                  <span>Evaluation Results</span>
                  {result && (
                    <div className="flex gap-2">
                      <button
                        onClick={handleCopy}
                        title="Copy results"
                        className="px-3 py-1 rounded text-xs transition-colors flex items-center gap-1"
                        style={{
                          backgroundColor: copyHovered ? colors.bgTertiary : colors.bgTertiary,
                          opacity: copyHovered ? 0.8 : 1
                        }}
                        onMouseOver={() => setCopyHovered(true)}
                        onMouseOut={() => setCopyHovered(false)}
                      >
                        <Copy size={14} /> Copy
                      </button>
                      <button
                        onClick={() => setResult(null)}
                        title="Clear results"
                        className="px-3 py-1 rounded text-xs transition-colors flex items-center gap-1"
                        style={{
                          backgroundColor: clearHovered ? colors.bgTertiary : colors.bgTertiary,
                          opacity: clearHovered ? 0.8 : 1
                        }}
                        onMouseOver={() => setClearHovered(true)}
                        onMouseOut={() => setClearHovered(false)}
                      >
                        <Trash2 size={14} /> Clear
                      </button>
                    </div>
                  )}
                </div>

                {!result ? (
                  <div 
                    className="flex-1 flex items-center justify-center font-mono text-xs"
                    style={{ color: colors.textSecondary }}
                  >
                    {isLoading ? (
                      <div className="flex flex-col items-center gap-3">
                        <div className="relative w-8 h-8">
                          <div 
                            className="absolute inset-0 rounded-full border-2 border-t-4 animate-spin"
                            style={{ 
                              borderColor: colors.bgTertiary,
                              borderTopColor: colors.brandRed
                            }}
                          ></div>
                        </div>
                        <span>Evaluating...</span>
                      </div>
                    ) : (
                      <span>No results yet. Click "Evaluate" to run the rule engine.</span>
                    )}
                  </div>
                ) : (
                  <div className="flex-1 overflow-auto p-4 font-mono text-xs space-y-3">
                    <div style={{ color: colors.textSecondary }}>
                      <span style={{ color: colors.successGreen }}>//  Evaluation Result</span>
                    </div>

                    <div>
                      <span style={{ color: '#9cdcfe' }}>matched_category:</span>
                      <span style={{ color: '#ce9178' }}> "{result.category}"</span>
                    </div>

                    <div>
                      <span style={{ color: '#9cdcfe' }}>final_decision:</span>
                      <span style={{ color: result.decision === 'match' ? colors.successGreen : colors.errorRed }}>
                        {' '}{result.decision}
                      </span>
                    </div>

                    <div>
                      <span style={{ color: '#9cdcfe' }}>confidence:</span>
                      <span style={{ color: '#b5cea8' }}> {(result.confidence * 100).toFixed(1)}%</span>
                    </div>

                    <div 
                      className="mt-4 p-3 rounded border"
                      style={{
                        backgroundColor: colors.bgSecondary,
                        borderColor: colors.bgTertiary
                      }}
                    >
                      <div style={{ color: colors.textSecondary }} className="mb-2">Confidence Meter</div>
                      <div 
                        className="w-full rounded-full h-2"
                        style={{ backgroundColor: colors.bgTertiary }}
                      >
                        <div
                          className="bg-gradient-to-r h-full rounded-full transition-all duration-300"
                          style={{ 
                            background: `linear-gradient(to right, ${colors.errorRed}, ${colors.textPrimary}, ${colors.successGreen})`,
                            width: `${result.confidence * 100}%`
                          }}
                        />
                      </div>
                    </div>
                  </div>
                )}

                <div 
                  className="h-6 px-4 flex items-center border-t text-xs justify-between"
                  style={{ 
                    backgroundColor: colors.bgPrimary,
                    borderColor: colors.bgTertiary,
                    color: colors.textSecondary
                  }}
                >
                  <span>{isLoading ? '⟳ Processing...' : result ? '✓ Complete' : '○ Ready'}</span>
                  <span>{result ? `${result.confidence.toFixed(0)}% confidence` : 'Awaiting input'}</span>
                </div>
              </div>

              {/* Control Bar */}
              <div 
                className="h-14 px-4 py-3 border-t flex items-center gap-3"
                style={{ 
                  backgroundColor: colors.bgPrimary,
                  borderColor: colors.bgTertiary
                }}
              >
                <button
                  onClick={handleEvaluate}
                  disabled={!emailText.trim() || isLoading}
                  className="px-4 py-2 rounded flex items-center gap-2 transition-colors font-medium text-xs"
                  style={{
                    backgroundColor: evaluateHovered && !(!emailText.trim() || isLoading) ? colors.bgTertiary : colors.bgSecondary,
                    color: colors.textPrimary,
                    opacity: !emailText.trim() || isLoading ? 0.5 : 1,
                    cursor: !emailText.trim() || isLoading ? 'not-allowed' : 'pointer'
                  }}
                  onMouseOver={() => setEvaluateHovered(true)}
                  onMouseOut={() => setEvaluateHovered(false)}
                >
                  <Play size={16} />
                  Evaluate Text
                </button>

                <button
                  onClick={() => {
                    setEmailText('')
                    setResult(null)
                  }}
                  className="px-4 py-2 rounded text-xs transition-colors"
                  disabled={isLoading}
                  style={{
                    backgroundColor: clearAllHovered ? colors.bgTertiary : colors.bgSecondary,
                    color: colors.textPrimary,
                    opacity: clearAllHovered ? 0.8 : 1,
                    cursor: isLoading ? 'not-allowed' : 'pointer'
                  }}
                  onMouseOver={() => setClearAllHovered(true)}
                  onMouseOut={() => setClearAllHovered(false)}
                >
                  Clear All
                </button>

                <div className="flex-1" />

                <div style={{ color: colors.textSecondary }} className="text-xs">
                  {result && `Processed in 0.45s`}
                </div>
              </div>
            </div>
          ) : activeTab ? (
            // Rule editor section when tabs are open
            <div className="flex-1 flex flex-col overflow-hidden">
              <div 
                className="px-4 py-3 border-b text-xs uppercase tracking-wider"
                style={{ 
                  backgroundColor: colors.bgPrimary,
                  borderColor: colors.bgTertiary,
                  color: colors.textSecondary
                }}
              >
                Rule JSON Editor
              </div>

              {activeTab.loading ? (
                <div 
                  className="flex-1 flex items-center justify-center gap-2"
                  style={{ color: colors.textSecondary }}
                >
                  <div className="relative w-8 h-8">
                    <div 
                      className="absolute inset-0 rounded-full border-2 border-t-4 animate-spin"
                      style={{ 
                        borderColor: colors.bgTertiary,
                        borderTopColor: colors.brandRed
                      }}
                    ></div>
                  </div>
                  <span>Loading rule...</span>
                </div>
              ) : activeTab.rule ? (
                <pre 
                  className="flex-1 overflow-auto p-4 font-mono text-xs"
                  style={{
                    backgroundColor: colors.bgSecondary,
                    color: colors.textPrimary,
                    whiteSpace: 'pre-wrap',
                    wordWrap: 'break-word'
                  }}
                >
                  {JSON.stringify(activeTab.rule, null, 2)}
                </pre>
              ) : (
                <div 
                  className="flex-1 flex items-center justify-center"
                  style={{ color: colors.textSecondary }}
                >
                  Failed to load rule
                </div>
              )}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  )
}

export default RuleEvaluator
