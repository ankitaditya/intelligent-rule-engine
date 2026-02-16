export interface RuleTemplate {
  id: string
  name: string
  description: string
  classCategory: string
  rule: any
  exampleInputs: string[]
  keywords: string[]
}

export const RULE_TEMPLATES: RuleTemplate[] = [
  {
    id: 'vcc_overcharge',
    name: 'VCC Overcharge',
    description: 'Detect virtual card overcharge scenarios using keywords, regex, and semantic analysis',
    classCategory: 'disputes_chargebacks',
    exampleInputs: [
      'VCC overcharge detected on corporate card',
      'Virtual card charging excessive amounts',
      'Over-charge found on virtual payment card',
    ],
    keywords: ['vcc', 'virtual card', 'overcharge', 'charge'],
    rule: {
      op: 'OR',
      left: {
        op: 'AND',
        left: {
          op: 'OR',
          left: { keyword: 'vcc' },
          right: { regex: 'virtual.?card' },
        },
        right: {
          op: 'OR',
          left: { keyword: 'overcharge' },
          right: { regex: 'over.?charg' },
        },
      },
      right: {
        genai: {
          model: 'gpt-4.1',
          temperature: 0.3,
          top_p: 0.1,
          system_prompt: 'You are an AP case classifier. Identify if the text refers to a VCC overcharge scenario.',
          query:
            'Does this description indicate a virtual card overcharge issue? Respond true or false., Text: {{input}}',
        },
      },
    },
  },
  {
    id: 'hotel_booking',
    name: 'Hotel Booking Confirmation',
    description: 'Detect hotel booking confirmation emails',
    classCategory: 'hospitality',
    exampleInputs: [
      'Your hotel booking is confirmed',
      'Thank you for your reservation at the Marriott',
      'Check-in details for your stay',
    ],
    keywords: ['booking', 'confirmation', 'hotel', 'reservation', 'check-in'],
    rule: {
      op: 'OR',
      left: {
        op: 'OR',
        left: { keyword: 'booking' },
        right: { keyword: 'reservation' },
      },
      right: {
        genai: {
          model: 'gpt-4.1',
          temperature: 0.3,
          top_p: 0.1,
          system_prompt: 'Determine if this email is a hotel booking confirmation.',
          query: 'Is this email a hotel booking confirmation? Respond true or false., Text: {{input}}',
        },
      },
    },
  },
  {
    id: 'invoice_receipt',
    name: 'Invoice or Receipt',
    description: 'Detect invoices and receipt documents',
    classCategory: 'financial_documents',
    exampleInputs: [
      'Invoice #12345 - Total due: $500',
      'Receipt for purchase on 2024-02-11',
      'Invoice from vendor XYZ',
    ],
    keywords: ['invoice', 'receipt', 'bill', 'statement'],
    rule: {
      op: 'OR',
      left: {
        op: 'OR',
        left: { keyword: 'invoice' },
        right: { keyword: 'receipt' },
      },
      right: {
        op: 'OR',
        left: { regex: '#\\d+' },
        right: { regex: 'total.*\\$' },
      },
    },
  },
  {
    id: 'payment_notification',
    name: 'Payment Notification',
    description: 'Detect payment status notifications',
    classCategory: 'payments',
    exampleInputs: [
      'Payment processed successfully',
      'Your payment of $1000 has been received',
      'Transaction failed - please retry',
    ],
    keywords: ['payment', 'paid', 'transaction', 'successful'],
    rule: {
      op: 'OR',
      left: {
        op: 'OR',
        left: { keyword: 'payment' },
        right: { keyword: 'transaction' },
      },
      right: {
        genai: {
          model: 'gpt-4.1',
          temperature: 0.3,
          top_p: 0.1,
          system_prompt: 'Identify if this is a payment status notification.',
          query: 'Is this a payment transaction notification? Respond true or false., Text: {{input}}',
        },
      },
    },
  },
]

export function getTemplateById(id: string): RuleTemplate | undefined {
  return RULE_TEMPLATES.find((t) => t.id === id)
}

export function getTemplatesByCategory(category: string): RuleTemplate[] {
  return RULE_TEMPLATES.filter((t) => t.classCategory === category)
}

export function searchTemplates(query: string): RuleTemplate[] {
  const lowerQuery = query.toLowerCase()
  return RULE_TEMPLATES.filter(
    (t) =>
      t.name.toLowerCase().includes(lowerQuery) ||
      t.description.toLowerCase().includes(lowerQuery) ||
      t.keywords.some((k) => k.toLowerCase().includes(lowerQuery))
  )
}
