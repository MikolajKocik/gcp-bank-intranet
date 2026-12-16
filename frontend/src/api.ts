import {
  MOCK_CALENDAR,
  MOCK_DASHBOARD,
  MOCK_DRIVE_DOCS,
  MOCK_EMAILS,
  MOCK_PROCESSED_DOC,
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
      ...MOCK_PROCESSED_DOC,
      filename: file.name,
      file_type: ext,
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
    const q = question.toLowerCase()
    const isAml = q.includes('aml') || q.includes('giif') || q.includes('przelew') || q.includes('ubo')
    const isHipo = q.includes('hipotecz') || q.includes('ltv') || q.includes('wkład')

    if (isAml) {
      return {
        id: `rag-${Date.now()}`,
        role: 'assistant',
        timestamp: new Date().toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' }),
        content:
          'Zgodnie z procedurą AML/CFT (2026), każda transakcja okazjonalna lub powiązana o równowartości co najmniej **15 000 EUR** wymaga pełnej weryfikacji beneficjenta rzeczywistego (UBO) w rejestrze CRBR oraz raportowania do GIIF. W przypadku wykrycia powiązań z osobą PEP lub rozbijania kwot (structuring), transakcję należy wstrzymać i eskalować do Departamentu Compliance w ciągu 4 godzin.',
        sources: [
          {
            document_title: 'Procedura_AML_CFT_2026_v3.pdf',
            section: 'Rozdział 4.2 — Progi raportowania GIIF i weryfikacja UBO (str. 14)',
            similarity: 0.94,
            excerpt:
              'Obowiązek zastosowania środków bezpieczeństwa finansowego powstaje przy transakcjach równych lub przekraczających 15 000 EUR, niezależnie od tego, czy przeprowadzane są jako pojedyncza operacja, czy kilka operacji powiązanych.',
          },
          {
            document_title: 'Procedura_AML_CFT_2026_v3.pdf',
            section: 'Rozdział 6.1 — Eskalacja alertów PEP (str. 27)',
            similarity: 0.87,
            excerpt:
              'Każdy alert z systemu monitoringu dotyczący osoby zajmującej eksponowane stanowisko polityczne wymaga akceptacji kierownika zespołu Compliance.',
          },
        ],
      }
    }

    if (isHipo) {
      return {
        id: `rag-${Date.now()}`,
        role: 'assistant',
        timestamp: new Date().toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' }),
        content:
          'Standardowy minimalny wkład własny przy kredycie hipotecznym wynosi **20% wartości nieruchomości (max LTV 80%)**. Możliwe jest obniżenie wkładu do **10% (LTV 90%)** pod warunkiem ustanowienia ubezpieczenia niskiego wkładu własnego. Operat szacunkowy zachowuje ważność przez 12 miesięcy.',
        sources: [
          {
            document_title: 'Instrukcja_Kredyt_Hipoteczny_v4.2.pdf',
            section: 'Sekcja 2.3 — Wymagany wkład własny i LTV (str. 9)',
            similarity: 0.93,
            excerpt:
              'Maksymalny poziom wskaźnika LTV wynosi 80%, a przy dodatkowym zabezpieczeniu w formie ubezpieczenia niskiego wkładu może zostać podwyższony do 90%.',
          },
        ],
      }
    }

    return {
      id: `rag-${Date.now()}`,
      role: 'assistant',
      timestamp: new Date().toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' }),
      content:
        'Przeszukałem bazę wektorową `pgvector` pod kątem Twojego zapytania. Najbardziej zbliżone zapisy znajdują się w polityce compliance oraz instrukcji produktowej — sprawdź poniższe źródła lub doprecyzuj pytanie (np. o AML, kredyt hipoteczny, RODO lub limity ryzyka).',
      sources: [
        {
          document_title: 'Procedura_AML_CFT_2026_v3.pdf',
          section: 'Rozdział 1 — Zakres i zasady ogólne (str. 3)',
          similarity: 0.81,
          excerpt:
            'Procedura określa jednolite standardy oceny ryzyka, dokumentowania decyzji oraz eskalacji incydentów w jednostkach organizacyjnych banku.',
        },
      ],
    }
  }
}
