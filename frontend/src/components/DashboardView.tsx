import {
  ArrowRight,
  BookOpen,
  Calendar,
  Clock,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  Mail,
  MapPin,
  ShieldCheck,
  Upload,
} from 'lucide-react'
import { useState } from 'react'
import type {
  CalendarMeeting,
  DashboardSummary,
  DriveDocument,
  EmailItem,
  NavSection,
  PriorityLevel,
} from '../types'
import {
  CalendarIcon,
  DocsIcon,
  DriveIcon,
  GmailIcon,
  KnowledgeIcon,
  SheetsIcon,
} from './GoogleIcons'

interface DashboardViewProps {
  summary: DashboardSummary
  meetings: CalendarMeeting[]
  emails: EmailItem[]
  documents: DriveDocument[]
  onNavigate: (section: NavSection) => void
}

const WEEK_LABELS = ['Pn', 'Wt', 'Śr', 'Cz', 'Pt', 'So', 'Nd']

const SHORT_MONTHS = ['Sty', 'Lut', 'Mar', 'Kwi', 'Maj', 'Cze', 'Lip', 'Sie', 'Wrz', 'Paź', 'Lis', 'Gru']

const FULL_MONTHS = [
  'Styczeń',
  'Luty',
  'Marzec',
  'Kwiecień',
  'Maj',
  'Czerwiec',
  'Lipiec',
  'Sierpień',
  'Wrzesień',
  'Październik',
  'Listopad',
  'Grudzień',
]

function buildCurrentWeek(today: Date) {
  const mondayOffset = (today.getDay() + 6) % 7
  const monday = new Date(today.getFullYear(), today.getMonth(), today.getDate() - mondayOffset)
  return WEEK_LABELS.map((label, idx) => {
    const d = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + idx)
    return {
      label,
      num: d.getDate(),
      active:
        d.getFullYear() === today.getFullYear() &&
        d.getMonth() === today.getMonth() &&
        d.getDate() === today.getDate(),
    }
  })
}

function getMeetingBadgeDate(dateLabel: string, today: Date): { monthShort: string; day: number } {
  const label = dateLabel.trim()
  if (label === 'Dziś') {
    return { monthShort: SHORT_MONTHS[today.getMonth()], day: today.getDate() }
  }
  if (label === 'Jutro') {
    const tomorrow = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 1)
    return { monthShort: SHORT_MONTHS[tomorrow.getMonth()], day: tomorrow.getDate() }
  }
  const dmy = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(label)
  if (dmy) {
    return { monthShort: SHORT_MONTHS[Number(dmy[2]) - 1] ?? '', day: Number(dmy[1]) }
  }
  return { monthShort: SHORT_MONTHS[today.getMonth()], day: today.getDate() }
}

const BADGE_MAP: Record<PriorityLevel, { label: string; cls: string }> = {
  urgent: { label: 'Pilne', cls: 'bg-[#FCE8E6] text-[#C5221F]' },
  attention: { label: 'Wymaga uwagi', cls: 'bg-[#FEF7E0] text-[#B06000]' },
  info: { label: 'Aktualizacja', cls: 'bg-[#E6F4EA] text-[#188038]' },
}

export function DashboardView({
  summary,
  meetings,
  emails,
  documents,
  onNavigate,
}: DashboardViewProps) {
  const [quickPrompt, setQuickPrompt] = useState('')
  const now = new Date()
  const weekDays = buildCurrentWeek(now)
  const todayFormatted = now
    .toLocaleDateString('pl-PL', { weekday: 'long', day: 'numeric', month: 'long' })
    .replace(/^\w/, (c) => c.toUpperCase())
  const currentMonthTitle = `${FULL_MONTHS[now.getMonth()]} ${now.getFullYear()}`
  const nextMeeting = meetings[0]
  const nextMeetingBadge = nextMeeting ? getMeetingBadgeDate(nextMeeting.date_label, now) : null
  const initials = summary.employee_name
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)

  const openTasksCount = emails
    .flatMap((e) => e.extracted_tasks)
    .filter((t) => !t.done).length
  const todayMeetingsCount = meetings.filter((m) => m.date_label === 'Dziś').length

  const workspaceApps = [
    { name: 'Gmail', icon: GmailIcon, onClick: () => onNavigate('gmail') },
    { name: 'Drive', icon: DriveIcon, onClick: () => onNavigate('drive') },
    { name: 'Kalendarz', icon: CalendarIcon, onClick: () => onNavigate('calendar') },
    { name: 'Analiza plików', icon: SheetsIcon, onClick: () => onNavigate('documents') },
    { name: 'Procedury', icon: KnowledgeIcon, onClick: () => onNavigate('knowledge') },
    { name: 'Docs', icon: DocsIcon, href: 'https://docs.google.com' },
  ]

  const quickLinks = [
    { label: 'Procedura AML / CFT 2026', icon: ShieldCheck, onClick: () => onNavigate('knowledge') },
    { label: 'Prześlij plik PDF / Excel / CSV', icon: Upload, onClick: () => onNavigate('documents') },
    { label: 'Wiadomości wymagające uwagi', icon: Mail, onClick: () => onNavigate('gmail') },
    { label: 'Repozytorium Google Drive', icon: FolderOpen, onClick: () => onNavigate('drive') },
    { label: 'Harmonogram spotkań', icon: Calendar, onClick: () => onNavigate('calendar') },
    { label: 'Baza wiedzy i procedur', icon: BookOpen, onClick: () => onNavigate('knowledge') },
  ]

  return (
    <div className="space-y-5">
      {/* HERO BANNER — sharp corners */}
      <section
        className="relative overflow-hidden rounded-none bg-gradient-to-r from-[#D9EEF9] via-[#E9F5FC] to-[#CFE6F7] border border-slate-200/80 min-h-[176px] flex items-center"
        style={{
          backgroundImage: 'url(/hero-bank.jpg)',
          backgroundSize: 'cover',
          backgroundPosition: 'right center',
        }}
      >
        <div className="absolute inset-0 bg-gradient-to-r from-[#E6F3FB]/95 via-[#E6F3FB]/80 to-transparent" />
        <div className="relative z-10 max-w-xl px-7 py-6">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#1A73E8]">
            {summary.department}
          </p>
          <h1 className="mt-1.5 text-2xl sm:text-[26px] font-bold tracking-tight text-slate-900">
            Aktualizacja procedur AML i portalu pracownika
          </h1>
          <p className="mt-1.5 text-sm text-slate-600">
            Nowa wersja procedury kredytowej MŚP oraz podsumowania spotkań są już dostępne w Twojej
            przestrzeni Google Workspace.
          </p>
        </div>

        <div className="relative z-10 ml-auto hidden sm:flex flex-col gap-1.5 pr-5">
          <span className="h-2 w-2 rounded-none bg-[#4285F4]" />
          <span className="h-2 w-2 rounded-none bg-slate-400/50" />
          <span className="h-2 w-2 rounded-none bg-slate-400/50" />
        </div>
      </section>

      {/* MAIN 3-COLUMN LAYOUT (6 + 3 + 3) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12 items-start">
        {/* COLUMN 1 (6 cols) */}
        <div className="xl:col-span-6 space-y-5">
          {/* Quick Search Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault()
              onNavigate('knowledge')
            }}
            className="flex items-center gap-3 rounded-none bg-white px-4 py-3 shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80"
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-none bg-[#4285F4] text-xs font-semibold text-white">
              {initials}
            </div>
            <input
              type="text"
              value={quickPrompt}
              onChange={(e) => setQuickPrompt(e.target.value)}
              placeholder="Zapytaj bazę procedur lub wyszukaj dokument..."
              className="flex-1 bg-transparent text-sm text-slate-700 placeholder:text-slate-400 focus:outline-none"
            />
            <button
              type="submit"
              className="shrink-0 rounded-none bg-[#4285F4] hover:bg-[#1967D2] px-4 py-2 text-xs font-semibold text-white transition-colors cursor-pointer"
            >
              Szukaj
            </button>
          </form>

          {/* Google Workspace App Tiles — sharp corners */}
          <section className="rounded-none bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80">
            <div className="mb-3.5 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">Aplikacje Google Workspace</h2>
              <span className="text-[11px] font-medium text-[#4285F4]">Szybkie uruchomienie</span>
            </div>
            <div className="grid grid-cols-3 gap-3 sm:grid-cols-6">
              {workspaceApps.map((app) => {
                const Icon = app.icon
                const cls =
                  'flex flex-col items-center justify-center rounded-none border border-slate-200/80 bg-[#FAFBFD] py-3 px-2 hover:border-[#4285F4] hover:bg-[#E8F0FE]/40 transition-all cursor-pointer'
                if (app.href) {
                  return (
                    <a
                      key={app.name}
                      href={app.href}
                      target="_blank"
                      rel="noreferrer"
                      className={cls}
                    >
                      <Icon className="h-8 w-8 mb-1.5" />
                      <span className="text-[11px] font-medium text-slate-700 truncate max-w-full">
                        {app.name}
                      </span>
                    </a>
                  )
                }
                return (
                  <button key={app.name} onClick={app.onClick} className={cls}>
                    <Icon className="h-8 w-8 mb-1.5" />
                    <span className="text-[11px] font-medium text-slate-700 truncate max-w-full">
                      {app.name}
                    </span>
                  </button>
                )
              })}
            </div>
          </section>

          {/* Notifications & Recent Activity */}
          <section className="rounded-none bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">
                Powiadomienia i ostatnia aktywność
              </h2>
              <button
                onClick={() => onNavigate('gmail')}
                className="text-xs font-medium text-[#4285F4] hover:underline cursor-pointer"
              >
                Otwórz pocztę
              </button>
            </div>

            <div className="divide-y divide-slate-100">
              {summary.notifications.map((n) => {
                const badge = BADGE_MAP[n.priority]
                return (
                  <div
                    key={n.id}
                    onClick={() =>
                      onNavigate(
                        n.source === 'Google Drive'
                          ? 'drive'
                          : n.source === 'Calendar'
                            ? 'calendar'
                            : 'gmail',
                      )
                    }
                    className="py-3.5 first:pt-0 last:pb-0 cursor-pointer group"
                  >
                    <div className="flex items-center gap-2 text-xs">
                      <span className={`rounded-none px-2 py-0.5 text-[11px] font-semibold ${badge.cls}`}>
                        {badge.label}
                      </span>
                      <span className="text-slate-400">·</span>
                      <span className="text-slate-500 font-medium">{n.source}</span>
                      <span className="ml-auto text-[11px] text-slate-400">{n.time}</span>
                    </div>
                    <h3 className="mt-1.5 text-sm font-semibold text-slate-800 group-hover:text-[#1A73E8] transition-colors">
                      {n.title}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-slate-500">{n.detail}</p>
                  </div>
                )
              })}
            </div>

            <div className="pt-3 border-t border-slate-100">
              <div className="mb-2.5 flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-600">
                  Ostatnio dodane dokumenty
                </span>
                <button
                  onClick={() => onNavigate('drive')}
                  className="text-xs font-medium text-[#4285F4] hover:underline cursor-pointer"
                >
                  Dysk
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {documents.slice(0, 2).map((doc) => {
                  const isSheet = doc.mime_type === 'XLSX' || doc.mime_type === 'CSV'
                  return (
                    <button
                      key={doc.id}
                      onClick={() => onNavigate('drive')}
                      className="flex items-center gap-2.5 rounded-none border border-slate-200/80 bg-[#FAFBFD] px-3 py-2 text-left hover:border-[#4285F4] transition-colors cursor-pointer"
                    >
                      {isSheet ? (
                        <FileSpreadsheet className="h-4 w-4 shrink-0 text-[#34A853]" />
                      ) : (
                        <FileText className="h-4 w-4 shrink-0 text-[#EA4335]" />
                      )}
                      <div className="min-w-0">
                        <p className="text-xs font-medium text-slate-800 truncate">{doc.name}</p>
                        <p className="text-[11px] text-slate-400">{doc.category}</p>
                      </div>
                    </button>
                  )
                })}
              </div>
            </div>
          </section>
        </div>

        {/* COLUMN 2 (3 cols) */}
        <div className="xl:col-span-3 space-y-5">
          {/* Next Event Card — sharp corners */}
          {nextMeeting && (
            <section className="overflow-hidden rounded-none bg-white shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80">
              <div className="h-24 bg-gradient-to-br from-[#E8F0FE] via-[#D2E3FC] to-[#E6F4EA] relative">
                <div className="absolute right-3 top-3 flex gap-1">
                  <span className="h-2 w-2 rounded-none bg-[#4285F4]" />
                  <span className="h-2 w-2 rounded-none bg-[#EA4335]" />
                  <span className="h-2 w-2 rounded-none bg-[#FBBC05]" />
                  <span className="h-2 w-2 rounded-none bg-[#34A853]" />
                </div>
              </div>
              <div className="px-4 pb-5">
                <div className="-mt-7 mb-3 inline-flex flex-col items-center overflow-hidden rounded-none border border-slate-200 bg-white shadow-xs w-12">
                  <span className="w-full bg-[#EA4335] py-0.5 text-center text-[10px] font-bold uppercase text-white">
                    {nextMeetingBadge?.monthShort}
                  </span>
                  <span className="py-1 text-sm font-bold text-slate-800">
                    {nextMeetingBadge?.day}
                  </span>
                </div>

                <h3 className="text-sm font-semibold text-slate-800">{nextMeeting.title}</h3>
                <p className="mt-1 text-xs text-slate-400">
                  {nextMeeting.start_time}–{nextMeeting.end_time} · {nextMeeting.location}
                </p>
                <p className="mt-2.5 text-xs leading-relaxed text-slate-600 line-clamp-3">
                  {nextMeeting.ai_briefing}
                </p>
                <button
                  onClick={() => onNavigate('calendar')}
                  className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[#4285F4] hover:underline cursor-pointer"
                >
                  Zobacz w kalendarzu <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </section>
          )}

          {/* Office-focused Daily Summary Card — NO MFA/developer metrics */}
          <section className="rounded-none bg-gradient-to-br from-[#2B9FD9] to-[#4285F4] p-5 text-white shadow-[0_2px_6px_rgba(66,133,244,0.22)]">
            <p className="text-xs font-semibold uppercase tracking-wider text-blue-100">
              Podsumowanie dnia
            </p>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <button
                onClick={() => onNavigate('gmail')}
                className="rounded-none bg-white/15 p-3 text-left hover:bg-white/25 transition-colors cursor-pointer"
              >
                <p className="text-2xl font-bold">{emails.length}</p>
                <p className="text-[11px] text-blue-50">Wiadomości</p>
              </button>
              <button
                onClick={() => onNavigate('calendar')}
                className="rounded-none bg-white/15 p-3 text-left hover:bg-white/25 transition-colors cursor-pointer"
              >
                <p className="text-2xl font-bold">{todayMeetingsCount}</p>
                <p className="text-[11px] text-blue-50">Spotkania dziś</p>
              </button>
              <button
                onClick={() => onNavigate('gmail')}
                className="rounded-none bg-white/15 p-3 text-left hover:bg-white/25 transition-colors cursor-pointer"
              >
                <p className="text-2xl font-bold">{openTasksCount}</p>
                <p className="text-[11px] text-blue-50">Do zrobienia</p>
              </button>
              <div className="rounded-none bg-white/15 p-3 text-left">
                <p className="text-2xl font-bold">18</p>
                <p className="text-[11px] text-blue-50">Dni urlopu</p>
              </div>
            </div>
            <div className="mt-4 pt-3 border-t border-white/20 flex items-center justify-between text-xs text-blue-50">
              <span>{todayFormatted}</span>
              <span className="font-medium text-white">Centrala · Warszawa</span>
            </div>
          </section>

          {/* Bank Announcements */}
          <section className="rounded-none bg-white p-4 shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
              Komunikaty
            </h3>
            <div className="space-y-3">
              {summary.announcements.map((a) => (
                <div key={a.id} className="border-l-2 border-[#FBBC05] pl-3">
                  <p className="text-xs font-semibold text-slate-800">{a.title}</p>
                  <p className="mt-0.5 text-[11px] text-slate-400">
                    {a.category} · {a.date}
                  </p>
                </div>
              ))}
            </div>
          </section>
        </div>

        {/* COLUMN 3 (3 cols) */}
        <div className="xl:col-span-3 space-y-5">
          {/* Quick Link Card — kept as requested, sharp corners */}
          <section className="rounded-none bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80">
            <h2 className="mb-3 text-sm font-semibold text-slate-800">Szybki dostęp</h2>
            <div className="space-y-1">
              {quickLinks.map((item) => {
                const Icon = item.icon
                return (
                  <button
                    key={item.label}
                    onClick={item.onClick}
                    className="flex w-full items-center gap-3 rounded-none px-2 py-2 text-left text-[13px] text-slate-600 hover:bg-[#F3F6FA] hover:text-[#1A73E8] transition-colors cursor-pointer"
                  >
                    <Icon className="h-4 w-4 shrink-0 text-slate-400" strokeWidth={1.75} />
                    <span className="truncate">{item.label}</span>
                  </button>
                )
              })}
            </div>
          </section>

          {/* Mini Calendar & Meetings Card */}
          <section className="rounded-none bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">{currentMonthTitle}</h2>
              <button
                onClick={() => onNavigate('calendar')}
                className="text-[11px] font-medium text-[#4285F4] hover:underline cursor-pointer"
              >
                Pełny kalendarz
              </button>
            </div>

            <div className="grid grid-cols-7 gap-1 text-center pb-4 border-b border-slate-100">
              {weekDays.map((d) => (
                <div
                  key={d.label}
                  className={`flex flex-col items-center rounded-none py-1.5 ${
                    d.active ? 'bg-[#4285F4] text-white' : 'text-slate-600'
                  }`}
                >
                  <span className={`text-[10px] ${d.active ? 'text-blue-100' : 'text-slate-400'}`}>
                    {d.label}
                  </span>
                  <span className="mt-1 text-xs font-semibold">{d.num}</span>
                </div>
              ))}
            </div>

            <div className="mt-4 space-y-3.5">
              {meetings.map((m) => (
                <button
                  key={m.id}
                  onClick={() => onNavigate('calendar')}
                  className="block w-full text-left group cursor-pointer"
                >
                  <p className="text-xs font-semibold text-slate-800 group-hover:text-[#1A73E8] transition-colors">
                    {m.title}
                  </p>
                  <p className="mt-1 flex items-center gap-1.5 text-[11px] text-slate-400">
                    <MapPin className="h-3 w-3 shrink-0" />
                    <span className="truncate">{m.location}</span>
                  </p>
                  <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-slate-400">
                    <Clock className="h-3 w-3 shrink-0" />
                    {m.start_time} – {m.end_time}
                  </p>
                </button>
              ))}
            </div>

            <button
              onClick={() => onNavigate('calendar')}
              className="mt-4 text-xs font-semibold text-[#4285F4] hover:underline cursor-pointer"
            >
              Zobacz wszystkie
            </button>
          </section>

          {/* Compact Tasks from Gmail */}
          <section className="rounded-none bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)] border border-slate-200/80">
            <h2 className="mb-3 text-sm font-semibold text-slate-800">Zadania na dziś</h2>
            <div className="space-y-2.5">
              {emails
                .flatMap((e) => e.extracted_tasks)
                .slice(0, 3)
                .map((task) => (
                  <button
                    key={task.id}
                    onClick={() => onNavigate('gmail')}
                    className="flex w-full items-start justify-between gap-2 text-left text-xs hover:text-[#1A73E8] cursor-pointer"
                  >
                    <span
                      className={
                        task.done ? 'line-through text-slate-400' : 'text-slate-700 font-medium'
                      }
                    >
                      {task.title}
                    </span>
                    <span className="shrink-0 text-[11px] text-slate-400">{task.due}</span>
                  </button>
                ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  )
}
