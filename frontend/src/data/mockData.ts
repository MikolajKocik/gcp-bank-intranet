import type {
  CalendarMeeting,
  DashboardSummary,
  DriveDocument,
  EmailItem,
  ProcessedDocumentResult,
  RagMessage,
} from '../types'

export const MOCK_DASHBOARD: DashboardSummary = {
  employee_name: 'Anna Kowalska',
  department: 'Departament Ryzyka i Compliance',
  urgent_emails: 3,
  meetings_today: 4,
  open_tasks: 7,
  indexed_documents: 142,
  notifications: [
    {
      id: 'n1',
      source: 'Gmail AI',
      title: 'Pilna weryfikacja AML — transakcja korporacyjna #88412',
      detail: 'Vertex AI wykrył termin odpowiedzi dziś do 16:00 oraz 2 zadania do realizacji.',
      time: '12 min temu',
      priority: 'urgent',
    },
    {
      id: 'n2',
      source: 'Google Drive',
      title: 'Nowy dokument: Procedura_Kredytowa_MŚP_v4.2.pdf',
      detail: 'Automatycznie sklasyfikowano jako Procedury Kredytowe i zindeksowano w pgvector.',
      time: '38 min temu',
      priority: 'info',
    },
    {
      id: 'n3',
      source: 'Calendar',
      title: 'Komitet Kredytowy Q4 za 45 minut',
      detail: 'Przygotowano podsumowanie AI z 3 załączonych raportów i sugerowane pytania.',
      time: '1 godz. temu',
      priority: 'attention',
    },
  ],
  announcements: [
    {
      id: 'a1',
      title: 'Aktualizacja polityki AML/CFT — obowiązkowe szkolenie do piątku',
      category: 'Compliance',
      date: 'Dziś, 09:00',
    },
    {
      id: 'a2',
      title: 'Okno serwisowe systemów rozliczeniowych Elixir (niedziela 02:00–04:00)',
      category: 'IT & Operacje',
      date: 'Wczoraj',
    },
  ],
}

export const MOCK_EMAILS: EmailItem[] = [
  {
    id: 'em-1',
    sender: 'Marek Zieliński',
    sender_email: 'm.zielinski@bank-intranet.pl',
    subject: 'PILNE: Weryfikacja AML dla przelewu transgranicznego #88412',
    received_at: '10:42',
    priority: 'urgent',
    category: 'Compliance / AML',
    snippet: 'Proszę o pilną analizę beneficjenta rzeczywistego dla klienta NordTrade Sp. z o.o...',
    ai_summary:
      'Dział Płatności wstrzymał przelew na kwotę 420 000 EUR do czasu potwierdzenia beneficjenta rzeczywistego (UBO) w rejestrze CRBR. Wymagana decyzja compliance dziś do 16:00.',
    requires_action: true,
    extracted_tasks: [
      { id: 't1', title: 'Zweryfikować wpis CRBR dla NordTrade Sp. z o.o.', due: 'Dziś 15:00', done: false },
      { id: 't2', title: 'Przesłać decyzję zwolnienia/blokady do Działu Płatności', due: 'Dziś 16:00', done: false },
    ],
  },
  {
    id: 'em-2',
    sender: 'Katarzyna Nowak',
    sender_email: 'k.nowak@bank-intranet.pl',
    subject: 'Materiały na Komitet Kredytowy — portfel MŚP',
    received_at: '09:15',
    priority: 'attention',
    category: 'Ryzyko Kredytowe',
    snippet: 'W załączeniu raport ekspozycji sektorowej za ostatni kwartał oraz rekomendacje...',
    ai_summary:
      'Przesłano zaktualizowany raport portfela MŚP. Wskaźnik NPL wzrósł o 0,3 p.p. w sektorze transportowym — sugerowana rewizja limitów branżowych podczas dzisiejszego komitetu.',
    requires_action: true,
    extracted_tasks: [
      { id: 't3', title: 'Przejrzeć tabelę ekspozycji sektora transportowego', due: 'Dziś 13:30', done: true },
    ],
  },
  {
    id: 'em-3',
    sender: 'Biuro Bezpieczeństwa IT',
    sender_email: 'security@bank-intranet.pl',
    subject: 'Potwierdzenie aktywacji klucza FIDO2 / Google MFA',
    received_at: 'Wczoraj',
    priority: 'info',
    category: 'Bezpieczeństwo',
    snippet: 'Twoje konto Google Workspace ma poprawnie skonfigurowane uwierzytelnianie MFA...',
    ai_summary:
      'Wiadomość informacyjna potwierdzająca zgodność konta z wymogami polityki bezpieczeństwa MFA. Brak wymaganych działań.',
    requires_action: false,
    extracted_tasks: [],
  },
]

export const MOCK_DRIVE_DOCS: DriveDocument[] = [
  {
    id: 'd-1',
    name: 'Procedura_AML_CFT_2026_v3.pdf',
    mime_type: 'PDF',
    category: 'Compliance & AML',
    owner: 'Departament Compliance',
    modified_at: '2026-12-16 09:20',
    size: '2.4 MB',
    indexed_status: 'indexed',
    ai_summary:
      'Kompletna procedura przeciwdziałania praniu pieniędzy (AML), obejmująca progi raportowania GIIF (15 000 EUR), ścieżkę eskalacji PEP oraz zasady weryfikacji UBO.',
    extracted_entities: ['Próg GIIF: 15 000 EUR', 'Weryfikacja PEP', 'Retencja danych: 5 lat', 'Rejestr CRBR'],
  },
  {
    id: 'd-2',
    name: 'Raport_Ekspozycji_MSP_Q4.xlsx',
    mime_type: 'XLSX',
    category: 'Raporty Ryzyka',
    owner: 'Katarzyna Nowak',
    modified_at: '2026-12-15 16:45',
    size: '1.1 MB',
    indexed_status: 'indexed',
    ai_summary:
      'Zestawienie portfela kredytowego MŚP w podziale na branże PKD, wskaźniki PD/LGD oraz alerty przekroczenia koncentracji.',
    extracted_entities: ['Portfel: 1,42 mld PLN', 'NPL: 3,1%', 'Sektor podwyższonego ryzyka: Transport'],
  },
  {
    id: 'd-3',
    name: 'Instrukcja_Kredyt_Hipoteczny_v4.2.pdf',
    mime_type: 'PDF',
    category: 'Procedury Kredytowe',
    owner: 'Biuro Produktów Detalicznych',
    modified_at: '2026-12-16 11:05',
    size: '3.8 MB',
    indexed_status: 'processing',
    ai_summary:
      'Zaktualizowane wymogi dotyczące wkładu własnego (min. 20% lub 10% z ubezpieczeniem niskiego wkładu), wyceny operatu szacunkowego oraz badania zdolności (DStI).',
    extracted_entities: ['Max LTV: 80%/90%', 'Limit DStI: 40%/50%', 'Operat ważny 12 mies.'],
  },
  {
    id: 'd-4',
    name: 'Transakcje_Anomalie_Grudzien.csv',
    mime_type: 'CSV',
    category: 'Analityka Danych',
    owner: 'System Monitoringu',
    modified_at: '2026-12-16 07:30',
    size: '480 KB',
    indexed_status: 'indexed',
    ai_summary:
      'Eksport 1 240 transakcji oznaczonych przez reguły scoringowe do dalszego czyszczenia w Pandas i analizy Gemini.',
    extracted_entities: ['1 240 rekordów', '14 potencjalnych duplikatów', '3 alerty wysokiego ryzyka'],
  },
]

export const MOCK_CALENDAR: CalendarMeeting[] = [
  {
    id: 'cal-1',
    title: 'Komitet Kredytowy Q4 — przegląd portfela MŚP',
    start_time: '14:00',
    end_time: '15:00',
    date_label: 'Dziś',
    organizer: 'Katarzyna Nowak',
    attendees: ['Anna Kowalska', 'Katarzyna Nowak', 'Piotr Wiśniewski', 'Dyrektor Ryzyka'],
    location: 'Google Meet / Sala 4B',
    ai_briefing:
      'Główny temat: wzrost wskaźnika NPL w transporcie (+0,3 p.p.) oraz akceptacja 2 wniosków powyżej 5 mln PLN. Gemini połączył wątek mailowy od K. Nowak z raportem Raport_Ekspozycji_MSP_Q4.xlsx.',
    suggested_tasks: [
      { id: 'ct-1', title: 'Przygotować rekomendację limitu koncentracji dla sektora TSL', added: false },
      { id: 'ct-2', title: 'Sprawdzić zabezpieczenia hipoteczne wniosku #K-204', added: true },
    ],
  },
  {
    id: 'cal-2',
    title: 'Sync AML & Operacje Płatnicze',
    start_time: '16:15',
    end_time: '16:45',
    date_label: 'Dziś',
    organizer: 'Marek Zieliński',
    attendees: ['Anna Kowalska', 'Marek Zieliński', 'Zespół AML'],
    location: 'Google Meet',
    ai_briefing:
      'Omówienie wstrzymanego przelewu transgranicznego #88412 (NordTrade Sp. z o.o.) oraz kalibracja reguł alertów powyżej 15 000 EUR.',
    suggested_tasks: [
      { id: 'ct-3', title: 'Załączyć wynik weryfikacji CRBR do notatki ze spotkania', added: false },
    ],
  },
  {
    id: 'cal-3',
    title: 'Przegląd procedur RODO i retencji dokumentów',
    start_time: '10:00',
    end_time: '11:00',
    date_label: 'Jutro',
    organizer: 'Inspektor Ochrony Danych',
    attendees: ['Anna Kowalska', 'IOD', 'Dział Prawny'],
    location: 'Sala Konferencyjna 2A',
    ai_briefing:
      'Kwartalny audyt zgodności okresów przechowywania dokumentacji kredytowej w Google Cloud Storage oraz reguł anonimizacji logów.',
    suggested_tasks: [
      { id: 'ct-4', title: 'Wyeksportować raport polityk retencji bucketu GCS', added: false },
    ],
  },
]

export const MOCK_PROCESSED_DOC: ProcessedDocumentResult = {
  filename: 'Transakcje_Anomalie_Grudzien.csv',
  file_type: 'CSV',
  rows_total: 1240,
  rows_cleaned: 1226,
  anomalies_found: 3,
  gemini_summary:
    'Pandas usunął 14 zduplikowanych wierszy oraz znormalizował format dat i walut. Gemini zidentyfikował 3 transakcje przekraczające próg raportowania AML (15 000 EUR) bez przypisanego numeru weryfikacji KYC.',
  key_metrics: [
    { label: 'Łączna wartość', value: '4 820 450 PLN' },
    { label: 'Wiersze po czyszczeniu', value: '1 226 / 1 240' },
    { label: 'Wykryte anomalie', value: '3 wysokie' },
    { label: 'Czas analizy', value: '1.4 s' },
  ],
  anomalies: [
    'TX-88412: Przelew 420 000 EUR (NordTrade Sp. z o.o.) — brak aktualnego wpisu KYC/UBO.',
    'TX-88390: 4 kolejne przelewy po 14 900 EUR w ciągu 24h — potencjalny structuring (smurfing).',
    'TX-88311: Odbiorca w jurysdykcji podwyższonego ryzyka — wymagana akceptacja Compliance.',
  ],
  columns: ['ID Transakcji', 'Klient', 'Kwota', 'Waluta', 'Ryzyko AI', 'Status KYC'],
  preview_rows: [
    { 'ID Transakcji': 'TX-88412', Klient: 'NordTrade Sp. z o.o.', Kwota: '420 000', Waluta: 'EUR', 'Ryzyko AI': 'Wysokie', 'Status KYC': 'Do weryfikacji' },
    { 'ID Transakcji': 'TX-88390', Klient: 'Baltic Logistik S.A.', Kwota: '59 600', Waluta: 'EUR', 'Ryzyko AI': 'Wysokie', 'Status KYC': 'Alert structuring' },
    { 'ID Transakcji': 'TX-88311', Klient: 'Global Parts Ltd.', Kwota: '82 500', Waluta: 'USD', 'Ryzyko AI': 'Średnie', 'Status KYC': 'Wymaga akceptacji' },
    { 'ID Transakcji': 'TX-88284', Klient: 'PolBud Inwestycje', Kwota: '145 000', Waluta: 'PLN', 'Ryzyko AI': 'Niskie', 'Status KYC': 'Zweryfikowany' },
    { 'ID Transakcji': 'TX-88271', Klient: 'TechCore Polska', Kwota: '68 200', Waluta: 'PLN', 'Ryzyko AI': 'Niskie', 'Status KYC': 'Zweryfikowany' },
  ],
}

export const INITIAL_RAG_MESSAGES: RagMessage[] = [
  {
    id: 'rag-welcome',
    role: 'assistant',
    content:
      'Cześć! Jestem asystentem Bazy Wiedzy Banku (Vertex AI + pgvector). Zapytaj mnie o procedury AML, kredyty hipoteczne, limity DStI lub politykę RODO — każdą odpowiedź oprę na zindeksowanych dokumentach i wskażę źródła.',
    timestamp: 'Teraz',
  },
]
