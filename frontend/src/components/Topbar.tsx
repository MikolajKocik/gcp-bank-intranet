import { Bell, ChevronDown, Grip, Mail, Search } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { NavSection } from '../types'
import { CalendarIcon, DocsIcon, DriveIcon, GmailIcon, SheetsIcon } from './GoogleIcons'

interface TopbarProps {
  searchQuery: string
  onSearchChange: (q: string) => void
  employeeName: string
  urgentCount: number
  onNavigate: (section: NavSection) => void
}

const GOOGLE_LAUNCHER = [
  { name: 'Gmail', url: 'https://mail.google.com', icon: GmailIcon },
  { name: 'Drive', url: 'https://drive.google.com', icon: DriveIcon },
  { name: 'Calendar', url: 'https://calendar.google.com', icon: CalendarIcon },
  { name: 'Docs', url: 'https://docs.google.com', icon: DocsIcon },
  { name: 'Sheets', url: 'https://sheets.google.com', icon: SheetsIcon },
]

export function Topbar({
  searchQuery,
  onSearchChange,
  employeeName,
  urgentCount,
  onNavigate,
}: TopbarProps) {
  const [appsOpen, setAppsOpen] = useState(false)
  const appsMenuRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!appsOpen) return
    const handlePointerDown = (event: MouseEvent) => {
      if (appsMenuRef.current && !appsMenuRef.current.contains(event.target as Node)) {
        setAppsOpen(false)
      }
    }
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setAppsOpen(false)
      }
    }
    document.addEventListener('mousedown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('mousedown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [appsOpen])
  const initials = employeeName
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)

  return (
    <header className="flex h-16 shrink-0 items-center justify-between gap-4 bg-white border-b border-slate-200/80 px-6">
      <div className="relative flex-1 max-w-md">
        <Search className="pointer-events-none absolute left-0 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Szukaj w intranecie..."
          className="h-9 w-full bg-transparent pl-7 pr-3 text-[13px] text-slate-700 placeholder:text-slate-400 focus:outline-none"
        />
      </div>

      <div className="flex items-center gap-1.5 relative">
        <button
          type="button"
          onClick={() => onNavigate('gmail')}
          title="Poczta"
          className="flex h-9 w-9 items-center justify-center rounded-none text-slate-500 hover:bg-slate-100 transition-colors cursor-pointer"
        >
          <Mail className="h-[17px] w-[17px]" strokeWidth={1.75} />
        </button>

        <button
          type="button"
          onClick={() => onNavigate('gmail')}
          title="Powiadomienia"
          className="relative flex h-9 w-9 items-center justify-center rounded-none text-slate-500 hover:bg-slate-100 transition-colors cursor-pointer"
        >
          <Bell className="h-[17px] w-[17px]" strokeWidth={1.75} />
          {urgentCount > 0 && (
            <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-none bg-[#EA4335]" />
          )}
        </button>

        <div ref={appsMenuRef} className="relative">
          <button
            type="button"
            onClick={() => setAppsOpen((v) => !v)}
            title="Aplikacje Google"
            className="flex h-9 w-9 items-center justify-center rounded-none text-slate-500 hover:bg-slate-100 transition-colors cursor-pointer"
          >
            <Grip className="h-[17px] w-[17px]" strokeWidth={1.75} />
          </button>

          {appsOpen && (
            <div className="absolute right-0 top-11 z-30 w-68 rounded-none border border-slate-200 bg-white p-3.5 shadow-md">
              <p className="mb-2.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Google Workspace
              </p>
              <div className="grid grid-cols-3 gap-1.5">
                {GOOGLE_LAUNCHER.map((app) => {
                  const Icon = app.icon
                  return (
                    <a
                      key={app.name}
                      href={app.url}
                      target="_blank"
                      rel="noreferrer"
                      onClick={() => setAppsOpen(false)}
                      className="flex flex-col items-center rounded-none p-2 text-xs font-medium text-slate-700 hover:bg-[#F3F6FA]"
                    >
                      <Icon className="h-7 w-7 mb-1" />
                      {app.name}
                    </a>
                  )
                })}
              </div>
            </div>
          )}
        </div>

        <div className="ml-2 flex items-center gap-2 pl-3 border-l border-slate-200/80">
          <span className="hidden sm:inline text-[13px] font-medium text-slate-700">
            {employeeName}
          </span>
          <div className="flex h-8 w-8 items-center justify-center rounded-none bg-[#4285F4] text-xs font-semibold text-white">
            {initials}
          </div>
          <ChevronDown className="h-3.5 w-3.5 text-slate-400 hidden sm:block" />
        </div>
      </div>
    </header>
  )
}
