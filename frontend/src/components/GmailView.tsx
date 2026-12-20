import { CheckSquare, ExternalLink, FileText, Loader2, RefreshCw, Square } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { EmailItem, PriorityLevel } from '../types'

interface GmailViewProps {
  emails: EmailItem[]
  searchQuery: string
  onToggleTask: (emailId: string, taskId: string) => void
  onRefresh: () => Promise<void>
  onAnalyzeEmail: (emailId: string, force?: boolean) => Promise<void>
}

const PRIORITY_META: Record<PriorityLevel, { label: string; dot: string; text: string }> = {
  urgent: { label: 'Pilne', dot: 'bg-[#EA4335]', text: 'text-[#C5221F]' },
  attention: { label: 'Do sprawdzenia', dot: 'bg-[#FBBC05]', text: 'text-[#B06000]' },
  info: { label: 'Informacyjne', dot: 'bg-[#34A853]', text: 'text-[#188038]' },
}

const VALID_FILTERS = ['all', 'urgent', 'attention', 'info'] as const
type MailFilter = (typeof VALID_FILTERS)[number]

function readInitialFilter(): MailFilter {
  const saved = window.sessionStorage.getItem('intranet.gmail.filter')
  if (saved && (VALID_FILTERS as readonly string[]).includes(saved)) {
    return saved as MailFilter
  }
  return 'all'
}

export function GmailView({
  emails,
  searchQuery,
  onToggleTask,
  onRefresh,
  onAnalyzeEmail,
}: GmailViewProps) {
  const [filter, setFilter] = useState<MailFilter>(readInitialFilter)
  const [selectedId, setSelectedId] = useState<string>(
    () => window.sessionStorage.getItem('intranet.gmail.selectedId') ?? emails[0]?.id ?? '',
  )
  const [refreshing, setRefreshing] = useState(false)
  const [analyzingId, setAnalyzingId] = useState<string | null>(null)

  useEffect(() => {
    window.sessionStorage.setItem('intranet.gmail.filter', filter)
  }, [filter])

  useEffect(() => {
    if (selectedId) {
      window.sessionStorage.setItem('intranet.gmail.selectedId', selectedId)
    }
  }, [selectedId])

  const filtered = emails.filter((e) => {
    const matchesFilter = filter === 'all' || e.priority === filter
    const q = searchQuery.trim().toLowerCase()
    const matchesQuery =
      !q ||
      e.subject.toLowerCase().includes(q) ||
      e.sender.toLowerCase().includes(q) ||
      e.ai_summary.toLowerCase().includes(q)
    return matchesFilter && matchesQuery
  })

  const selected = filtered.find((e) => e.id === selectedId) ?? filtered[0] ?? null
  const isAnalyzingSelected = selected !== null && analyzingId === selected.id

  const handleRefresh = async () => {
    setRefreshing(true)
    try {
      await onRefresh()
    } finally {
      setRefreshing(false)
    }
  }

  const handleAnalyze = async (emailId: string, force = false) => {
    setAnalyzingId(emailId)
    try {
      await onAnalyzeEmail(emailId, force)
    } finally {
      setAnalyzingId(null)
    }
  }

  return (
    <div className="flex h-[calc(100vh-5.5rem)] flex-col overflow-hidden rounded-none border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
      {/* Unified Inbox Header with underline tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 px-5">
        <div className="flex items-center gap-6">
          {(
            [
              ['all', 'Wszystkie'],
              ['urgent', 'Pilne'],
              ['attention', 'Do sprawdzenia'],
              ['info', 'Informacyjne'],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              onClick={() => setFilter(id)}
              className={`border-b-2 py-3.5 text-[13px] font-medium transition-colors cursor-pointer ${
                filter === id
                  ? 'border-[#4285F4] text-[#1A73E8]'
                  : 'border-transparent text-slate-500 hover:text-slate-800'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => void handleRefresh()}
            disabled={refreshing}
            className="inline-flex items-center gap-1.5 rounded-none px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 disabled:opacity-60 transition-colors cursor-pointer"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
            Odśwież
          </button>
          <a
            href="https://mail.google.com"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-none border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:border-[#4285F4] hover:text-[#1A73E8] transition-colors"
          >
            Otwórz w Gmail
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      {/* Unified Split Workspace */}
      <div className="grid flex-1 min-h-0 grid-cols-1 lg:grid-cols-12 divide-y lg:divide-y-0 lg:divide-x divide-slate-200/80 overflow-hidden">
        {/* Left: Clean message list */}
        <div className="lg:col-span-5 overflow-y-auto divide-y divide-slate-100">
          {filtered.map((email) => {
            const isSelected = selected?.id === email.id
            const meta = PRIORITY_META[email.priority]
            return (
              <button
                key={email.id}
                onClick={() => setSelectedId(email.id)}
                className={`w-full px-5 py-4 text-left transition-colors cursor-pointer ${
                  isSelected ? 'bg-[#F0F6FF]' : 'bg-white hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-2 min-w-0">
                    <span className={`h-2 w-2 shrink-0 rounded-full ${meta.dot}`} />
                    <span className="text-xs font-semibold text-slate-800 truncate">
                      {email.sender}
                    </span>
                  </span>
                  <span className="text-[11px] text-slate-400 shrink-0">{email.received_at}</span>
                </div>
                <p className="mt-1.5 text-[13px] font-semibold text-slate-900 truncate">
                  {email.subject}
                </p>
                <p className="mt-0.5 text-xs text-slate-500 line-clamp-1">{email.snippet}</p>
                <div className="mt-2 flex items-center gap-2 text-[11px]">
                  <span className={`font-medium ${meta.text}`}>{meta.label}</span>
                  <span className="text-slate-300">·</span>
                  <span className="text-slate-400">{email.category}</span>
                </div>
              </button>
            )
          })}
          {filtered.length === 0 && (
            <div className="p-8 text-center text-xs text-slate-400">
              Brak wiadomości w tej kategorii.
            </div>
          )}
        </div>

        {/* Right: Clean reading pane */}
        <div className="lg:col-span-7 overflow-y-auto p-6 space-y-6 bg-[#FAFBFD]/50">
          {selected ? (
            <>
              <div className="border-b border-slate-200/70 pb-4">
                <div className="flex items-center gap-2 text-xs">
                  <span
                    className={`h-2 w-2 rounded-full ${PRIORITY_META[selected.priority].dot}`}
                  />
                  <span className={`font-semibold ${PRIORITY_META[selected.priority].text}`}>
                    {PRIORITY_META[selected.priority].label}
                  </span>
                  <span className="text-slate-300">·</span>
                  <span className="text-slate-500">{selected.category}</span>
                </div>
                <h2 className="mt-2 text-lg font-semibold text-slate-900">{selected.subject}</h2>
                <p className="mt-1 text-xs text-slate-500">
                  Od: <span className="font-medium text-slate-700">{selected.sender}</span> (
                  {selected.sender_email}) · {selected.received_at}
                </p>
              </div>

              {/* Clean editorial summary note with on-demand trigger */}
              <div className="rounded-none border border-slate-200/80 border-l-3 border-l-[#4285F4] bg-white p-4">
                <div className="flex items-center justify-between gap-3">
                  <p className="text-xs font-semibold text-slate-700">Kluczowe ustalenia</p>
                  {selected.ai_summary && (
                    <button
                      type="button"
                      onClick={() => void handleAnalyze(selected.id, true)}
                      disabled={isAnalyzingSelected}
                      className="inline-flex items-center gap-1.5 rounded-none border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-600 hover:border-[#4285F4] hover:text-[#1A73E8] disabled:opacity-60 transition-colors cursor-pointer"
                    >
                      {isAnalyzingSelected ? (
                        <Loader2 className="h-3 w-3 animate-spin" />
                      ) : (
                        <RefreshCw className="h-3 w-3" />
                      )}
                      Przelicz ponownie
                    </button>
                  )}
                </div>

                {selected.ai_summary ? (
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {selected.ai_summary}
                  </p>
                ) : (
                  <div className="mt-2.5 flex flex-wrap items-center justify-between gap-3">
                    <p className="text-xs text-slate-500">
                      Ta wiadomość nie została jeszcze podsumowana.
                    </p>
                    <button
                      type="button"
                      onClick={() => void handleAnalyze(selected.id, false)}
                      disabled={isAnalyzingSelected}
                      className="inline-flex items-center gap-1.5 rounded-none bg-[#4285F4] hover:bg-[#1967D2] px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-60 transition-colors cursor-pointer"
                    >
                      {isAnalyzingSelected ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <FileText className="h-3.5 w-3.5" />
                      )}
                      Przygotuj podsumowanie
                    </button>
                  </div>
                )}
              </div>

              {/* Action items */}
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
                  Zadania wynikające z wiadomości ({selected.extracted_tasks.length})
                </h3>
                {selected.extracted_tasks.length > 0 ? (
                  <div className="divide-y divide-slate-100 rounded-none border border-slate-200/80 bg-white">
                    {selected.extracted_tasks.map((task) => (
                      <button
                        key={task.id}
                        onClick={() => onToggleTask(selected.id, task.id)}
                        className="flex w-full items-center justify-between px-4 py-3 text-left hover:bg-slate-50 transition-colors cursor-pointer"
                      >
                        <span className="flex items-center gap-3 min-w-0">
                          {task.done ? (
                            <CheckSquare className="h-4 w-4 text-[#34A853] shrink-0" />
                          ) : (
                            <Square className="h-4 w-4 text-slate-400 shrink-0" />
                          )}
                          <span
                            className={`text-[13px] truncate ${
                              task.done ? 'line-through text-slate-400' : 'text-slate-800'
                            }`}
                          >
                            {task.title}
                          </span>
                        </span>
                        <span className="text-xs text-slate-400 shrink-0 ml-3">{task.due}</span>
                      </button>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">Brak wymaganych działań.</p>
                )}
              </div>
            </>
          ) : null}
        </div>
      </div>
    </div>
  )
}
