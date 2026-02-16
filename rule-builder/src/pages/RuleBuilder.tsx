import { Toaster } from 'react-hot-toast'
import { RuleBuilderApp } from '../components/ruleBuilder'

/**
 * RuleBuilder Route Page
 * 
 * Main page for the rule-builder interface.
 * Includes:
 * - CriteriaTreePanel (left sidebar)
 * - RuleEditorPanel (center top)
 * - EvaluationPanel + EvaluationResultsPanel (center bottom)
 * - Toast notifications
 */
export function RuleBuilder() {
  return (
    <>
      <RuleBuilderApp />
      <Toaster
        position="bottom-right"
        reverseOrder={false}
        gutter={8}
        toastOptions={{
          duration: 4000,
          style: {
            background: '#1a1a1a',
            color: '#e0e0e0',
            borderRadius: '6px',
            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.5)',
            border: '1px solid #2d2d2d',
          },
          success: {
            style: {
              borderLeft: '4px solid #10b981',
            },
          },
          error: {
            style: {
              borderLeft: '4px solid #ef4444',
            },
          },
        }}
      />
    </>
  )
}

export default RuleBuilder
