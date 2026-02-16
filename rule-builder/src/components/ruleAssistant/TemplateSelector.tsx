import { useTheme } from '../../hooks/useTheme'
import type { RuleTemplate } from '../../utils/ruleTemplates'

interface TemplateSelectorProps {
  templates: RuleTemplate[]
  onSelectTemplate: (templateId: string) => void
}

export function TemplateSelector({ templates, onSelectTemplate }: TemplateSelectorProps) {
  const { colors } = useTheme()

  return (
    <div 
      className="rac-templates"
      style={{
        backgroundColor: colors.bgPrimary,
      }}
    >
      <div 
        className="rac-templates-header"
        style={{
          color: colors.textPrimary,
        }}
      >
        <span>Quick Start Templates</span>
      </div>
      <div className="rac-templates-grid">
        {templates.map((template) => (
          <button
            key={template.id}
            className="rac-template-card"
            onClick={() => onSelectTemplate(template.id)}
            title={template.description}
            style={{
              backgroundColor: colors.bgSecondary,
              borderColor: colors.border,
              color: colors.textPrimary,
            }}
          >
            <div className="rac-template-name">{template.name}</div>
            <div 
              className="rac-template-description"
              style={{
                color: colors.textSecondary,
              }}
            >
              {template.description}
            </div>
            <div 
              className="rac-template-keywords"
              style={{
                color: colors.textSecondary,
              }}
            >
              {template.keywords.slice(0, 3).join(', ')}
              {template.keywords.length > 3 ? '...' : ''}
            </div>
          </button>
        ))}
      </div>
      <div 
        className="rac-templates-hint"
        style={{
          backgroundColor: colors.bgSecondary,
          borderLeftColor: '#f59e0b',
          color: colors.textSecondary,
        }}
      >
        Select a template to get started, or describe your rule in the chat below
      </div>
    </div>
  )
}

export default TemplateSelector
