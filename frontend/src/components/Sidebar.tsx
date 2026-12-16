import {
  BookOpen,
  Calendar,
  FileSpreadsheet,
  FolderOpen,
  Home,
  Mail,
} from 'lucide-react'
import type { NavSection } from '../types'

interface SidebarProps {
  active: NavSection
  onSelect: (section: NavSection) => void
  urgentEmailsCount: number
}

const NAV_ITEMS: {
  id: NavSection
  label: string
  icon: typeof Home
  badge?: boolean
}[] = [
  { id: 'dashboard', label: 'Strona główna', icon: Home },
  { id: 'gmail', label: 'Poczta', icon: Mail, badge: true },
  { id: 'drive', label: 'Dysk', icon: FolderOpen },
  { id: 'calendar', label: 'Kalendarz', icon: Calendar },
  { id: 'documents', label: 'Analiza plików', icon: FileSpreadsheet },
  { id: 'knowledge', label: 'Centrum wiedzy', icon: BookOpen },
]

export function Sidebar({ active, onSelect, urgentEmailsCount }: SidebarProps) {
  return (
    <aside className="flex h-screen w-56 shrink-0 flex-col bg-white border-r border-slate-200/80 select-none">
      {/* Custom Bank Intranet Logo */}
      <div className="flex h-16 items-center gap-3 px-4 border-b border-slate-100">
        <img
          src="/logo.webp"
          alt="Meridian Bank Logo"
          className="h-11 w-11 object-contain shrink-0"
        />
        <div className="leading-tight">
          <span className="block text-[15px] font-semibold tracking-tight text-slate-900">
            Meridian Bank
          </span>
          <span className="block text-[10px] font-medium uppercase tracking-wider text-slate-400">
            Intranet
          </span>
        </div>
      </div>

      {/* Slim navigation with sharp active bar */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const isActive = active === item.id
          return (
            <button
              key={item.id}
              onClick={() => onSelect(item.id)}
              className={`flex w-full items-center justify-between rounded-none border-l-2 px-3 py-2 text-[13px] transition-colors cursor-pointer ${
                isActive
                  ? 'border-l-[#4285F4] bg-[#E8F0FE]/70 font-semibold text-[#1A73E8]'
                  : 'border-l-transparent text-slate-600 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <span className="flex items-center gap-3">
                <Icon
                  className={`h-4 w-4 shrink-0 ${isActive ? 'text-[#4285F4]' : 'text-slate-400'}`}
                  strokeWidth={1.75}
                />
                <span>{item.label}</span>
              </span>
              {item.badge && urgentEmailsCount > 0 && (
                <span className="rounded-none bg-[#FCE8E6] px-1.5 py-0.5 text-[10px] font-semibold text-[#EA4335]">
                  {urgentEmailsCount}
                </span>
              )}
            </button>
          )
        })}
      </nav>
    </aside>
  )
}
