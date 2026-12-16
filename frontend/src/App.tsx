import { useEffect, useState } from 'react'
import {
  getCalendarMeetings,
  getDashboardSummary,
  getDriveDocuments,
  getEmails,
} from './api'
import { CalendarView } from './components/CalendarView'
import { DashboardView } from './components/DashboardView'
import { DocumentsView } from './components/DocumentsView'
import { DriveView } from './components/DriveView'
import { GmailView } from './components/GmailView'
import { KnowledgeBaseView } from './components/KnowledgeBaseView'
import { Sidebar } from './components/Sidebar'
import { Topbar } from './components/Topbar'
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
  NavSection,
} from './types'

export default function App() {
  const [activeSection, setActiveSection] = useState<NavSection>('dashboard')
  const [searchQuery, setSearchQuery] = useState('')

  const [dashboard, setDashboard] = useState<DashboardSummary>(MOCK_DASHBOARD)
  const [emails, setEmails] = useState<EmailItem[]>(MOCK_EMAILS)
  const [documents, setDocuments] = useState<DriveDocument[]>(MOCK_DRIVE_DOCS)
  const [meetings, setMeetings] = useState<CalendarMeeting[]>(MOCK_CALENDAR)

  useEffect(() => {
    void (async () => {
      const [dashData, emailData, docData, calData] = await Promise.all([
        getDashboardSummary(),
        getEmails(),
        getDriveDocuments(),
        getCalendarMeetings(),
      ])
      setDashboard(dashData)
      setEmails(emailData)
      setDocuments(docData)
      setMeetings(calData)
    })()
  }, [])

  const handleToggleEmailTask = (emailId: string, taskId: string) => {
    setEmails((prev) =>
      prev.map((email) =>
        email.id !== emailId
          ? email
          : {
              ...email,
              extracted_tasks: email.extracted_tasks.map((t) =>
                t.id === taskId ? { ...t, done: !t.done } : t,
              ),
            },
      ),
    )
  }

  const handleToggleMeetingTask = (meetingId: string, taskId: string) => {
    setMeetings((prev) =>
      prev.map((meeting) =>
        meeting.id !== meetingId
          ? meeting
          : {
              ...meeting,
              suggested_tasks: meeting.suggested_tasks.map((t) =>
                t.id === taskId ? { ...t, added: !t.added } : t,
              ),
            },
      ),
    )
  }

  const urgentCount = emails.filter((e) => e.priority === 'urgent').length

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#F3F6FA] text-slate-800">
      <Sidebar
        active={activeSection}
        onSelect={setActiveSection}
        urgentEmailsCount={urgentCount}
      />

      <div className="flex flex-1 flex-col min-w-0 overflow-hidden">
        <Topbar
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          employeeName={dashboard.employee_name}
          urgentCount={urgentCount}
          onNavigate={setActiveSection}
        />

        <main className="flex-1 overflow-y-auto p-5">
          {activeSection === 'dashboard' && (
            <DashboardView
              summary={dashboard}
              meetings={meetings}
              emails={emails}
              documents={documents}
              onNavigate={setActiveSection}
            />
          )}
          {activeSection === 'gmail' && (
            <GmailView
              emails={emails}
              searchQuery={searchQuery}
              onToggleTask={handleToggleEmailTask}
            />
          )}
          {activeSection === 'drive' && (
            <DriveView documents={documents} searchQuery={searchQuery} />
          )}
          {activeSection === 'calendar' && (
            <CalendarView
              meetings={meetings}
              onToggleSuggestedTask={handleToggleMeetingTask}
            />
          )}
          {activeSection === 'documents' && <DocumentsView />}
          {activeSection === 'knowledge' && <KnowledgeBaseView />}
        </main>
      </div>
    </div>
  )
}
