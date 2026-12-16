export function GmailIcon({ className = 'h-9 w-9' }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <rect x="4" y="10" width="40" height="28" rx="4" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="1.5" />
      <path d="M6 13.5L24 26.5L42 13.5" fill="none" stroke="#EA4335" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M8 36V16L17 22.5V36H8Z" fill="#4285F4" />
      <path d="M40 36V16L31 22.5V36H40Z" fill="#34A853" />
      <path d="M31 22.5L40 16V13.5C40 11.6 38.4 10 36.5 10H35L24 18.2L13 10H11.5C9.6 10 8 11.6 8 13.5V16L17 22.5L24 27.5L31 22.5Z" fill="#EA4335" />
    </svg>
  )
}

export function DriveIcon({ className = 'h-9 w-9' }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <polygon points="18,8 30,8 43,31 31,31" fill="#FBBC05" />
      <polygon points="11,39 5,29 18,8 24,18" fill="#34A853" />
      <polygon points="11,39 37,39 43,31 17,31" fill="#4285F4" />
    </svg>
  )
}

export function CalendarIcon({ className = 'h-9 w-9' }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <rect x="7" y="9" width="34" height="32" rx="4" fill="#4285F4" />
      <rect x="13" y="15" width="22" height="20" rx="2" fill="#FFFFFF" />
      <rect x="31" y="31" width="10" height="10" rx="1" fill="#EA4335" />
      <rect x="7" y="31" width="10" height="10" rx="1" fill="#34A853" />
      <rect x="31" y="9" width="10" height="10" rx="1" fill="#FBBC05" />
      <text
        x="24"
        y="30"
        textAnchor="middle"
        fill="#1A73E8"
        fontSize="14"
        fontWeight="700"
        fontFamily="Roboto, sans-serif"
      >
        16
      </text>
    </svg>
  )
}

export function DocsIcon({ className = 'h-9 w-9' }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <path d="M12 6H29L38 15V40C38 41.7 36.7 43 35 43H12C10.3 43 9 41.7 9 40V9C9 7.3 10.3 6 12 6Z" fill="#4285F4" />
      <path d="M29 6V15H38L29 6Z" fill="#A1C2FA" />
      <rect x="15" y="21" width="18" height="2.6" rx="1" fill="#FFFFFF" />
      <rect x="15" y="27" width="18" height="2.6" rx="1" fill="#FFFFFF" />
      <rect x="15" y="33" width="12" height="2.6" rx="1" fill="#FFFFFF" />
    </svg>
  )
}

export function SheetsIcon({ className = 'h-9 w-9' }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <path d="M12 6H29L38 15V40C38 41.7 36.7 43 35 43H12C10.3 43 9 41.7 9 40V9C9 7.3 10.3 6 12 6Z" fill="#34A853" />
      <path d="M29 6V15H38L29 6Z" fill="#A8DAB5" />
      <rect x="15" y="21" width="18" height="14" fill="none" stroke="#FFFFFF" strokeWidth="2" />
      <line x1="15" y1="26" x2="33" y2="26" stroke="#FFFFFF" strokeWidth="2" />
      <line x1="15" y1="30.5" x2="33" y2="30.5" stroke="#FFFFFF" strokeWidth="2" />
      <line x1="23" y1="21" x2="23" y2="35" stroke="#FFFFFF" strokeWidth="2" />
    </svg>
  )
}

export function KnowledgeIcon({ className = 'h-9 w-9' }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 48" className={className} aria-hidden="true">
      <rect x="7" y="8" width="34" height="32" rx="6" fill="#E8F0FE" />
      <path d="M15 16H24C26.2 16 28 17.8 28 20V33C28 31.3 26.7 30 25 30H15V16Z" fill="#4285F4" />
      <path d="M33 16H24C21.8 16 20 17.8 20 20V33C20 31.3 21.3 30 23 30H33V16Z" fill="#34A853" opacity="0.88" />
    </svg>
  )
}
