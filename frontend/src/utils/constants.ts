export const PAYMENT_STATUSES = ['paid', 'unpaid', 'overdue', 'pending'] as const

export const CATEGORIES = [
  'Software', 'Cloud', 'Telecommunications', 'Office Supplies',
  'Travel', 'Marketing', 'Consulting', 'Utilities', 'Other',
] as const

export const CHART_COLORS = [
  '#1A4A38', '#B0714A', '#4A6B8A', '#C4973A',
  '#7A4A6B', '#4A6B4A', '#8A6B4A', '#4A4A8A',
]

export const AI_EXAMPLE_QUESTIONS = [
  'How much did we spend this month?',
  'Which vendor has the highest total spending?',
  'How much VAT did we pay in 2024?',
  'Show unpaid invoices.',
  'What are the top 5 vendors?',
  'How much did we spend on Microsoft in March 2024?',
]
