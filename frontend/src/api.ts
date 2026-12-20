import {
  MOCK_CALENDAR,
  MOCK_DASHBOARD,
  MOCK_DRIVE_DOCS,
  MOCK_EMAILS,
} from './data/mockData'
import type {
  CalendarMeeting,
  DashboardSummary,
  DriveDocument,
  EmailItem,
  ProcessedDocumentResult,
  RagMessage,
} from './types'

async function fetchJson<T>(url: string, fallback: T, init?: RequestInit): Promise<T> {
  try {
    const res = await fetch(url, init)
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return (await res.json()) as T
  } catch {
    return fallback
  }
}

export async function checkBackendHealth(): Promise<boolean> {
  try {
    const res = await fetch('/health')
    return res.ok
  } catch {
    return false
  }
}

export const getDashboardSummary = () =>
  fetchJson<DashboardSummary>('/api/v1/dashboard', MOCK_DASHBOARD)

export const getEmails = () => fetchJson<EmailItem[]>('/api/v1/gmail/messages', MOCK_EMAILS)

export async function analyzeEmailMessage(
  messageId: string,
  force = false,
): Promise<EmailItem | null> {
  try {
    const res = await fetch(
      `/api/v1/gmail/messages/${encodeURIComponent(messageId)}/analyze?force=${force}`,
      { method: 'POST' },
    )
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return (await res.json()) as EmailItem
  } catch {
    return null
  }
}

export const getDriveDocuments = () =>
  fetchJson<DriveDocument[]>('/api/v1/drive/documents', MOCK_DRIVE_DOCS)

export const getCalendarMeetings = () =>
  fetchJson<CalendarMeeting[]>('/api/v1/calendar/events', MOCK_CALENDAR)

export async function processDocumentFile(file: File): Promise<ProcessedDocumentResult> {
  const formData = new FormData()
  formData.append('file', file)

  try {
    const res = await fetch('/api/v1/documents/process', {
      method: 'POST',
      body: formData,
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return (await res.json()) as ProcessedDocumentResult
  } catch {
    const ext = file.name.split('.').pop()?.toUpperCase() || 'FILE'
    return {
      filename: file.name,
      file_type: ext,
      rows_total: 0,
      rows_cleaned: 0,
      anomalies_found: 0,
      gemini_summary: 'Not implemented',
      key_metrics: [
        { label: 'Format', value: ext },
        { label: 'Status', value: 'Not implemented' },
      ],
      anomalies: [],
      columns: [],
      preview_rows: [],
    }
  }
}

export async function queryKnowledgeBase(question: string): Promise<RagMessage> {
  try {
    const res = await fetch('/api/v1/knowledge/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return (await res.json()) as RagMessage
  } catch {
    return {
      id: `rag-${Date.now()}`,
      role: 'assistant',
      timestamp: new Date().toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' }),
      content: 'Not implemented',
      sources: [],
    }
  }
}
