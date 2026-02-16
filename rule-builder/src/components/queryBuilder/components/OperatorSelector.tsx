import type { RuleOperator } from '../types'

interface OperatorSelectorProps {
  operator: RuleOperator
  onChange: (operator: RuleOperator) => void
}

export function OperatorSelector({ operator, onChange }: OperatorSelectorProps) {
  return (
    <div className="operator-selector">
      <select
        className={`operator-select ${operator.toLowerCase()}`}
        value={operator}
        onChange={(e) => onChange(e.target.value as RuleOperator)}
      >
        <option value="AND">AND</option>
        <option value="OR">OR</option>
        <option value="NOT">NOT</option>
      </select>
    </div>
  )
}
