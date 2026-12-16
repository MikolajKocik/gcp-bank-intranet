import { Download, Loader2, Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import { processDocumentFile } from '../api'
import { MOCK_PROCESSED_DOC } from '../data/mockData'
import type { ProcessedDocumentResult } from '../types'

export function DocumentsView() {
  const [result, setResult] = useState<ProcessedDocumentResult>(MOCK_PROCESSED_DOC)
  const [loading, setLoading] = useState(false)
  const [tableFilter, setTableFilter] = useState('')
  const inputRef = useRef<HTMLInputElement | null>(null)

  const handleFile = async (file: File | undefined) => {
    if (!file) return
    setLoading(true)
    try {
      const processed = await processDocumentFile(file)
      setResult(processed)
    } finally {
      setLoading(false)
    }
  }

  const filteredRows = result.preview_rows.filter((row) => {
    const q = tableFilter.trim().toLowerCase()
    if (!q) return true
    return Object.values(row).some((v) => String(v).toLowerCase().includes(q))
  })

  const exportJsonReport = () => {
    const blob = new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `raport-${result.filename}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault()
        void handleFile(e.dataTransfer.files[0])
      }}
      className="space-y-5"
    >
      {/* Clean Top Action Bar */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-none border border-slate-200/80 bg-white px-5 py-4 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
        <div>
          <h1 className="text-base font-semibold text-slate-800">Analiza plików i raportów</h1>
          <p className="mt-0.5 text-xs text-slate-500">
            Aktywny plik: <span className="font-medium text-slate-700">{result.filename}</span> ·
            Przeciągnij plik PDF, Excel (.xlsx) lub CSV w dowolne miejsce lub wybierz z dysku.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.xlsx,.xls,.csv"
            className="hidden"
            onChange={(e) => void handleFile(e.target.files?.[0])}
          />
          <button
            onClick={() => inputRef.current?.click()}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-none bg-[#4285F4] hover:bg-[#1967D2] px-4 py-2 text-xs font-semibold text-white disabled:opacity-60 transition-colors cursor-pointer"
          >
            {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
            Wgraj plik
          </button>
          <button
            onClick={exportJsonReport}
            className="inline-flex items-center gap-1.5 rounded-none border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 transition-colors cursor-pointer"
          >
            <Download className="h-3.5 w-3.5" />
            Eksportuj raport
          </button>
        </div>
      </section>

      {/* Main 2-column Workspace: Spreadsheet Table (8 cols) + Report Sidebar (4 cols) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12 items-start">
        {/* Data Table */}
        <section className="xl:col-span-8 overflow-hidden rounded-none border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 bg-[#FAFBFD] px-5 py-3">
            <span className="text-xs font-semibold text-slate-700">
              Oczyszczone dane ({filteredRows.length} z {result.rows_cleaned} wierszy)
            </span>
            <input
              type="text"
              value={tableFilter}
              onChange={(e) => setTableFilter(e.target.value)}
              placeholder="Filtruj wiersze..."
              className="rounded-none border border-slate-200 bg-white px-3 py-1 text-xs text-slate-700 focus:border-[#4285F4] focus:outline-none"
            />
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="border-b border-slate-200/80 bg-[#FAFBFD] text-slate-500">
                <tr>
                  {result.columns.map((col) => (
                    <th
                      key={col}
                      className="border-r last:border-r-0 border-slate-100 px-4 py-2.5 font-semibold"
                    >
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredRows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-[#F0F6FF]/50">
                    {result.columns.map((col) => (
                      <td
                        key={col}
                        className="border-r last:border-r-0 border-slate-100 px-4 py-2.5 text-slate-700"
                      >
                        {String(row[col] ?? '—')}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {/* Report & Anomalies Sidebar */}
        <aside className="xl:col-span-4 space-y-5">
          <div className="rounded-none border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
            <h2 className="text-sm font-semibold text-slate-800 mb-3">Podsumowanie pliku</h2>
            <p className="text-xs leading-relaxed text-slate-600">{result.gemini_summary}</p>
            <div className="mt-4 grid grid-cols-2 gap-3 pt-4 border-t border-slate-100">
              {result.key_metrics.map((m) => (
                <div key={m.label}>
                  <p className="text-[11px] text-slate-400">{m.label}</p>
                  <p className="mt-0.5 text-sm font-semibold text-slate-800">{m.value}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-none border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
            <h2 className="text-sm font-semibold text-[#C5221F] mb-3">
              Wykryte niezgodności ({result.anomalies.length})
            </h2>
            <ul className="space-y-2.5 text-xs text-slate-600">
              {result.anomalies.map((item, idx) => (
                <li key={idx} className="border-l-2 border-[#EA4335] pl-3 leading-relaxed">
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </aside>
      </div>
    </div>
  )
}
