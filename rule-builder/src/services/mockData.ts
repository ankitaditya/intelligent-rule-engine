import type { Rule, Dataset, DatasetRow, EvaluationResult } from './ruleEngineService'

// Mock Rules Data
export const mockRules: Rule[] = [
  {
    id: 'rule-1',
    name: 'VCC Rule',
    category: 'payment',
    subcategory: 'virtual_card',
  },
  {
    id: 'rule-2',
    name: 'Overcharge Rule',
    category: 'billing',
    subcategory: 'overcharge',
  },
  {
    id: 'rule-3',
    name: 'Duplicate Invoice Rule',
    category: 'billing',
    subcategory: 'duplicate',
  },
  {
    id: 'rule-4',
    name: 'Tax Issue Rule',
    category: 'tax',
    subcategory: 'tax_compliance',
  },
  {
    id: 'rule-5',
    name: 'PO Mismatch Rule',
    category: 'compliance',
    subcategory: 'po_variance',
  },
]

// Mock Datasets
export const mockDatasets: Dataset[] = [
  {
    id: 'dataset-1',
    name: 'AP Emails Q1 2024',
    rows: 150,
    createdAt: '2024-01-15T10:30:00Z',
    status: 'active',
  },
  {
    id: 'dataset-2',
    name: 'Invoice Discrepancies',
    rows: 45,
    createdAt: '2024-02-01T14:20:00Z',
    status: 'active',
  },
  {
    id: 'dataset-3',
    name: 'Tax-Related Cases',
    rows: 28,
    createdAt: '2024-02-05T09:15:00Z',
    status: 'active',
  },
  {
    id: 'dataset-4',
    name: 'Historical Test Set',
    rows: 200,
    createdAt: '2024-01-01T00:00:00Z',
    status: 'inactive',
  },
]

// Mock Dataset Rows
export const mockDatasetRows: DatasetRow[] = [
  {
    id: 'row-1',
    text: 'We noticed a VCC charge that appears to be overcharged. Please review.',
    category: 'payment.virtual_card',
    status: 'pending_review',
    timestamp: '2024-02-08T10:30:00Z',
  },
  {
    id: 'row-2',
    text: 'Duplicate invoice received for invoice #INV-2024-001',
    category: 'billing.duplicate',
    status: 'resolved',
    timestamp: '2024-02-07T15:45:00Z',
  },
  {
    id: 'row-3',
    text: 'Tax calculation appears incorrect on this AP document.',
    category: 'tax.tax_compliance',
    status: 'pending_review',
    timestamp: '2024-02-06T11:20:00Z',
  },
  {
    id: 'row-4',
    text: 'PO amount does not match invoice amount - variance of 10%',
    category: 'compliance.po_variance',
    status: 'flagged',
    timestamp: '2024-02-05T09:00:00Z',
  },
  {
    id: 'row-5',
    text: 'Standard invoice processing. No issues detected.',
    category: 'billing.standard',
    status: 'approved',
    timestamp: '2024-02-04T16:30:00Z',
  },
]

// Mock evaluation result
export const getMockEvaluationResult = (text: string): EvaluationResult => {
  const hasVCC = text.toLowerCase().includes('vcc')
  const hasOvercharge = text.toLowerCase().includes('overcharge') || text.toLowerCase().includes('over-charge')
  const hasDuplicate = text.toLowerCase().includes('duplicate')

  let matched_category = 'unknown'
  if (hasVCC) matched_category = 'payment.virtual_card'
  else if (hasOvercharge) matched_category = 'billing.overcharge'
  else if (hasDuplicate) matched_category = 'billing.duplicate'

  return {
    matched_category,
    rule_results: {
      vcc_rule: { final_decision: hasVCC ? 'match' : 'no_match' },
      overcharge_rule: { final_decision: hasOvercharge ? 'match' : 'no_match' },
      duplicate_rule: { final_decision: hasDuplicate ? 'match' : 'no_match' },
    },
    final_decision: matched_category !== 'unknown' ? 'match' : 'no_match',
  }
}

export const mockDataService = {
  getRules: (): Promise<Rule[]> => Promise.resolve(mockRules),
  
  getDatasets: (): Promise<Dataset[]> => Promise.resolve(mockDatasets),
  
  getDatasetRows: (_datasetId: string): Promise<DatasetRow[]> => {
    // Return different rows based on dataset ID
    return Promise.resolve(mockDatasetRows)
  },
  
  evaluateText: (text: string): Promise<EvaluationResult> => {
    return Promise.resolve(getMockEvaluationResult(text))
  },
}

export default mockDataService
