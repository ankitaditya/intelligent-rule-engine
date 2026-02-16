import { useState } from 'react'
import { Group, Panel } from 'react-resizable-panels'
import { useThemeContext } from '../../context/ThemeContext'
import CriteriaTreePanel from './CriteriaTreePanel'
import RuleEditorPanel from './RuleEditorPanel'
import EvaluationPanel from './EvaluationPanel'
import EvaluationResultsPanel from './EvaluationResultsPanel'
import { CriteriaWizard } from '../criteria/CriteriaWizard'
// import { BatchEvaluationPanel } from '../batchEvaluation/BatchEvaluationPanel'
import './RuleBuilderApp.css'

interface SelectedVersion {
  className: string
  versionId: string
}

export function RuleBuilderApp() {
  const { colors } = useThemeContext()
  const [selectedVersion, setSelectedVersion] = useState<SelectedVersion | undefined>()
  const [evaluationResult, setEvaluationResult] = useState<any>(null)
  const [criteriaWizardOpen, setCriteriaWizardOpen] = useState(false)

  const panelBorder = `1px solid ${colors.bgSecondary}`

  return (
    <div
      className="flex flex-col h-full w-full"
      style={{ backgroundColor: colors.bgPrimary }}
    >
      {/* Header */}
      <div
        className="px-4 py-3 border-b text-xs font-medium"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgSecondary,
          color: colors.textPrimary,
        }}
      >
        Rule Builder - Criteria Management & Evaluation
      </div>

      {/* Main Content */}
      <div className="flex-1 overflow-hidden">
        <Group orientation="horizontal" id="rule-builder-main">
          {/* Left: Criteria Tree */}
          <Panel defaultSize={20} minSize={15} id="criteria-tree" style={{ border: panelBorder }}>
            <CriteriaTreePanel
              onSelectVersion={setSelectedVersion}
              selectedVersion={selectedVersion}
            />
          </Panel>

          {/* Center: Vertical split for editor and evaluation */}
          <Panel defaultSize={80} id="main-content">
            <Group orientation="vertical" id="main-vertical">
              {/* Top: Rule Editor */}
              <Panel defaultSize={60} minSize={30} id="rule-editor" style={{ border: panelBorder }}>
                <RuleEditorPanel
                  className={selectedVersion?.className}
                  versionId={selectedVersion?.versionId}
                />
              </Panel>

              {/* Bottom: Evaluation Input and Results */}
              <Panel defaultSize={40} minSize={20} id="evaluation-section">
                <Group orientation="horizontal" id="evaluation-group">
                  {/* Left: Evaluation Input */}
                  <Panel defaultSize={50} minSize={30} id="evaluation-input" style={{ border: panelBorder }}>
                    <EvaluationPanel
                      className={selectedVersion?.className}
                      versionId={selectedVersion?.versionId}
                      onEvaluationComplete={setEvaluationResult}
                    />
                  </Panel>

                  {/* Right: Evaluation Results */}
                  <Panel defaultSize={50} minSize={30} id="evaluation-results" style={{ border: panelBorder }}>
                    <EvaluationResultsPanel
                      result={evaluationResult}
                      onClear={() => setEvaluationResult(null)}
                    />
                  </Panel>
                </Group>
              </Panel>
            </Group>
          </Panel>
        </Group>
      </div>

      {/* Footer/Status Bar */}
      <div
        className="px-4 py-2 border-t text-xs flex items-center justify-between"
        style={{
          backgroundColor: colors.bgPrimary,
          borderColor: colors.bgTertiary,
          color: colors.textSecondary,
        }}
      >
        <div>
          {selectedVersion ? (
            <span>
              Selected: {selectedVersion.className} ({selectedVersion.versionId})
            </span>
          ) : (
            <span>Select a criteria version to view rules</span>
          )}
        </div>
        <div className="flex items-center gap-4">
          {/* <button
            onClick={() => setCriteriaWizardOpen(true)}
            style={{
              backgroundColor: colors.brandRed,
              color: colors.textPrimary,
              border: 'none',
              padding: '6px 12px',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '12px',
              fontWeight: 600,
            }}
          >
            Add Criteria
          </button> */}
          <div>
            {evaluationResult ? (
              <span>
                Evaluation complete •{' '}
                {evaluationResult.evaluate_all
                  ? `${evaluationResult.results?.length || 0} rules evaluated`
                  : evaluationResult.matched
                    ? 'Match found'
                    : 'No match'}
              </span>
            ) : (
              <span>Ready</span>
            )}
          </div>
        </div>
      </div>

      {/* Criteria Wizard Modal */}
      <CriteriaWizard
        isOpen={criteriaWizardOpen}
        onClose={() => setCriteriaWizardOpen(false)}
        onSaveSuccess={() => {
          setCriteriaWizardOpen(false)
          // Trigger criteria tree refresh if needed
          setSelectedVersion(undefined)
        }}
      />

      {/* Batch Evaluation Panel */}
      {/* <BatchEvaluationPanel /> */}
    </div>
  )
}

export default RuleBuilderApp
