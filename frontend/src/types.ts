export type NavSection =
  | 'dashboard'
  | 'gmail'
  | 'drive'
  | 'calendar'
  | 'documents'
  | 'knowledge'

export type PriorityLevel = 'urgent' | 'attention' | 'info'

export interface DashboardSummary {
  employee_name: string
  department: string
  urgent_emails: number
  meetings_today: number
  open_tasks: number
  indexed_documents: number
  notifications: {
    id: string
    source: 'Gmail AI' | 'Google Drive' | 'Calendar' | 'Knowledge Base'
    title: string
    detail: string
    time: string
    priority: PriorityLevel
  }[]
  announcements: {
    id: string
    title: string
    category: string
    date: string
  }[]
}

export interface EmailTask {
  id: string
  title: string
  due: string
  done: boolean
}

export interface EmailItem {
  id: string
  sender: string
  sender_email: string
  subject: string
  received_at: string
  priority: PriorityLevel
  category: string
  snippet: string
  ai_summary: string
  requires_action: boolean
  extracted_tasks: EmailTask[]
}

export interface DriveDocument {
  id: string
  name: string
  mime_type: 'PDF' | 'XLSX' | 'DOCX' | 'CSV'
  category: string
  owner: string
  modified_at: string
  size: string
  indexed_status: 'indexed' | 'processing' | 'pending'
  ai_summary: string
  extracted_entities: string[]
}

export interface CalendarMeeting {
  id: string
  title: string
  start_time: string
  end_time: string
  date_label: string
  organizer: string
  attendees: string[]
  location: string
  ai_briefing: string
  suggested_tasks: {
    id: string
    title: string
    added: boolean
  }[]
}

export interface ProcessedDocumentResult {
  filename: string
  file_type: string
  rows_total: number
  rows_cleaned: number
  anomalies_found: number
  gemini_summary: string
  key_metrics: { label: string; value: string }[]
  anomalies: string[]
  columns: string[]
  preview_rows: Record<string, string | number>[]
}

export interface RagSource {
  document_title: string
  section: string
  similarity: number
  excerpt: string
}

export interface RagMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  sources?: RagSource[]
}
