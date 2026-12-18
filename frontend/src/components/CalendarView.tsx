import { CheckSquare, ChevronLeft, ChevronRight, Clock, ExternalLink, MapPin, Square, Users } from 'lucide-react'
import { useState } from 'react'
import type { CalendarMeeting } from '../types'

interface CalendarViewProps {
  meetings: CalendarMeeting[]
  onToggleSuggestedTask: (meetingId: string, taskId: string) => void
}

const DAY_NAMES = ['Pon', 'Wt', 'Śr', 'Czw', 'Pt', 'Sob', 'Nd']

const MONTH_NAMES = [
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

function parseMeetingDate(dateLabel: string, today: Date): { year: number; month: number; day: number } | null {
  const label = dateLabel.trim()
  if (label === 'Dziś') {
    return { year: today.getFullYear(), month: today.getMonth(), day: today.getDate() }
  }
  if (label === 'Jutro') {
    const tomorrow = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 1)
    return { year: tomorrow.getFullYear(), month: tomorrow.getMonth(), day: tomorrow.getDate() }
  }
  const dmy = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(label)
  if (dmy) {
    return {
      year: Number(dmy[3]),
      month: Number(dmy[2]) - 1,
      day: Number(dmy[1]),
    }
  }
  return null
}

export function CalendarView({ meetings, onToggleSuggestedTask }: CalendarViewProps) {
  const now = new Date()
  const todayYear = now.getFullYear()
  const todayMonth = now.getMonth()
  const todayDay = now.getDate()

  const [viewYear, setViewYear] = useState<number>(todayYear)
  const [viewMonth, setViewMonth] = useState<number>(todayMonth)
  const [selectedDay, setSelectedDay] = useState<number>(todayDay)
  const [selectedMeetingId, setSelectedMeetingId] = useState<string>(meetings[0]?.id ?? '')

  const monthLabel = `${MONTH_NAMES[viewMonth]} ${viewYear}`
  const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate()
  // JS getDay(): 0=Sun..6=Sat -> convert to Monday-first offset 0..6
  const startOffset = (new Date(viewYear, viewMonth, 1).getDay() + 6) % 7
  const todayInView = viewYear === todayYear && viewMonth === todayMonth ? todayDay : -1

  const totalSlots = Math.ceil((startOffset + daysInMonth) / 7) * 7
  const cells = Array.from({ length: totalSlots }, (_, idx) => {
    const dayNum = idx - startOffset + 1
    return dayNum >= 1 && dayNum <= daysInMonth ? dayNum : null
  })

  const meetingsByDay = new Map<number, CalendarMeeting[]>()
  meetings.forEach((m) => {
    const parsed = parseMeetingDate(m.date_label, now)
    if (parsed && parsed.year === viewYear && parsed.month === viewMonth) {
      const list = meetingsByDay.get(parsed.day) ?? []
      list.push(m)
      meetingsByDay.set(parsed.day, list)
    }
  })

  const goToPrevMonth = () => {
    if (viewMonth === 0) {
      setViewYear((y) => y - 1)
      setViewMonth(11)
    } else {
      setViewMonth((m) => m - 1)
    }
    setSelectedDay(1)
  }

  const goToNextMonth = () => {
    if (viewMonth === 11) {
      setViewYear((y) => y + 1)
      setViewMonth(0)
    } else {
      setViewMonth((m) => m + 1)
    }
    setSelectedDay(1)
  }

  const dayMeetings = meetingsByDay.get(selectedDay) ?? []
  const selectedMeeting =
    meetings.find((m) => m.id === selectedMeetingId) ?? dayMeetings[0] ?? meetings[0] ?? null

  const handleSelectDay = (day: number) => {
    setSelectedDay(day)
    const list = meetingsByDay.get(day)
    if (list && list.length > 0) {
      setSelectedMeetingId(list[0].id)
    }
  }

  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-12 items-start">
      {/* LEFT (8 cols): Full Monthly Calendar Grid */}
      <section className="xl:col-span-8 rounded-none border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
        {/* Calendar Header Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 px-5 py-3.5">
          <div className="flex items-center gap-3">
            <h1 className="text-base font-semibold text-slate-900">{monthLabel}</h1>
            <button
              onClick={() => {
                setViewYear(todayYear)
                setViewMonth(todayMonth)
                setSelectedDay(todayDay)
              }}
              className="rounded-none border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:border-[#4285F4] hover:text-[#4285F4] transition-colors cursor-pointer"
            >
              Dziś
            </button>
          </div>

          <div className="flex items-center gap-2">
            <a
              href="https://calendar.google.com"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-none border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:border-[#4285F4] hover:text-[#1A73E8] transition-colors"
            >
              Otwórz w Kalendarzu Google
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
            <div className="flex items-center gap-1">
              <button
                onClick={goToPrevMonth}
                className="flex h-8 w-8 items-center justify-center rounded-none border border-slate-200 text-slate-600 hover:bg-slate-50 cursor-pointer"
                title="Poprzedni miesiąc"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <button
                onClick={goToNextMonth}
                className="flex h-8 w-8 items-center justify-center rounded-none border border-slate-200 text-slate-600 hover:bg-slate-50 cursor-pointer"
                title="Następny miesiąc"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>

        {/* Day of week headers */}
        <div className="grid grid-cols-7 border-b border-slate-200/80 bg-[#FAFBFD] text-center text-xs font-semibold text-slate-500">
          {DAY_NAMES.map((name) => (
            <div key={name} className="py-2.5 border-r last:border-r-0 border-slate-100">
              {name}
            </div>
          ))}
        </div>

        {/* Month Grid */}
        <div className="grid grid-cols-7 bg-slate-200/80 gap-[1px]">
          {cells.map((day, idx) => {
            if (!day) {
              return <div key={idx} className="min-h-[96px] bg-[#FAFBFD]" />
            }
            const isToday = day === todayInView
            const isSelected = day === selectedDay
            const events = meetingsByDay.get(day) ?? []

            return (
              <div
                key={idx}
                onClick={() => handleSelectDay(day)}
                className={`min-h-[96px] p-2 cursor-pointer transition-colors ${isSelected ? 'bg-[#F0F6FF]' : 'bg-white hover:bg-slate-50'
                  }`}
              >
                <div className="flex items-center justify-between">
                  <span
                    className={`inline-flex h-6 w-6 items-center justify-center rounded-none text-xs font-semibold ${isToday
                        ? 'bg-[#4285F4] text-white'
                        : isSelected
                          ? 'text-[#1A73E8]'
                          : 'text-slate-700'
                      }`}
                  >
                    {day}
                  </span>
                </div>

                {/* Event Bars directly inside calendar day */}
                <div className="mt-1.5 space-y-1">
                  {events.map((ev) => (
                    <button
                      key={ev.id}
                      onClick={(e) => {
                        e.stopPropagation()
                        setSelectedDay(day)
                        setSelectedMeetingId(ev.id)
                      }}
                      className={`block w-full truncate rounded-none border-l-2 px-1.5 py-0.5 text-left text-[11px] font-medium transition-colors cursor-pointer ${selectedMeeting?.id === ev.id
                          ? 'border-l-[#1967D2] bg-[#4285F4] text-white'
                          : 'border-l-[#4285F4] bg-[#E8F0FE] text-[#1967D2] hover:bg-[#D2E3FC]'
                        }`}
                    >
                      {ev.start_time} {ev.title}
                    </button>
                  ))}
                </div>
              </div>
            )
          })}
        </div>
      </section>

      {/* RIGHT (4 cols): Selected Day Events & Event Details */}
      <aside className="xl:col-span-4 space-y-5">
        {/* Selected Day Agenda */}
        <section className="rounded-none border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <h2 className="text-sm font-semibold text-slate-800">
              Wydarzenia: {selectedDay} {monthLabel.toLowerCase()}
            </h2>
            <span className="text-xs text-slate-400">{dayMeetings.length}</span>
          </div>

          {dayMeetings.length > 0 ? (
            <div className="mt-3 space-y-2">
              {dayMeetings.map((m) => (
                <button
                  key={m.id}
                  onClick={() => setSelectedMeetingId(m.id)}
                  className={`w-full rounded-none border-l-2 p-3 text-left transition-colors cursor-pointer ${selectedMeeting?.id === m.id
                      ? 'border-l-[#4285F4] bg-[#F0F6FF]'
                      : 'border-l-slate-200 bg-[#FAFBFD] hover:bg-slate-50'
                    }`}
                >
                  <p className="text-xs font-semibold text-slate-800">{m.title}</p>
                  <p className="mt-1 text-[11px] text-slate-500">
                    {m.start_time}–{m.end_time} · {m.location}
                  </p>
                </button>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-400">Brak zaplanowanych wydarzeń w tym dniu.</p>
          )}
        </section>

        {/* Event Detail Card */}
        {selectedMeeting && (
          <section className="rounded-none border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)] space-y-4">
            <div className="border-b border-slate-100 pb-3">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-[#4285F4]">
                Szczegóły spotkania
              </p>
              <h3 className="mt-1 text-sm font-semibold text-slate-900">{selectedMeeting.title}</h3>
              <div className="mt-2 space-y-1 text-xs text-slate-500">
                <p className="flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5 text-[#4285F4]" />
                  {selectedMeeting.date_label}, {selectedMeeting.start_time}–{selectedMeeting.end_time}
                </p>
                <p className="flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5 text-slate-400" />
                  {selectedMeeting.location}
                </p>
                <p className="flex items-center gap-1.5">
                  <Users className="h-3.5 w-3.5 text-slate-400" />
                  {selectedMeeting.attendees.join(', ')}
                </p>
              </div>
            </div>

            <div className="border-l-2 border-l-[#4285F4] bg-[#FAFBFD] p-3">
              <p className="text-xs font-semibold text-slate-700">Notatka do spotkania</p>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                {selectedMeeting.ai_briefing}
              </p>
            </div>

            <div>
              <p className="text-xs font-semibold text-slate-700 mb-2">Zadania do spotkania</p>
              <div className="divide-y divide-slate-100 border border-slate-200/80">
                {selectedMeeting.suggested_tasks.map((task) => (
                  <button
                    key={task.id}
                    onClick={() => onToggleSuggestedTask(selectedMeeting.id, task.id)}
                    className="flex w-full items-center gap-2.5 px-3 py-2.5 text-left hover:bg-slate-50 cursor-pointer"
                  >
                    {task.added ? (
                      <CheckSquare className="h-4 w-4 text-[#34A853] shrink-0" />
                    ) : (
                      <Square className="h-4 w-4 text-slate-400 shrink-0" />
                    )}
                    <span
                      className={`text-xs ${task.added ? 'line-through text-slate-400' : 'text-slate-700'
                        }`}
                    >
                      {task.title}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </section>
        )}
      </aside>
    </div>
  )
}
