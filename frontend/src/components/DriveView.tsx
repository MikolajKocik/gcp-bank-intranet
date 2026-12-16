import { ExternalLink, FileSpreadsheet, FileText } from 'lucide-react'
import { useState } from 'react'
import type { DriveDocument } from '../types'
import { DocsIcon, SheetsIcon } from './GoogleIcons'

interface DriveViewProps {
  documents: DriveDocument[]
  searchQuery: string
}

export function DriveView({ documents, searchQuery }: DriveViewProps) {
  const [category, setCategory] = useState<string>('Wszystkie')
  const [selectedId, setSelectedId] = useState<string>(documents[0]?.id ?? '')

  const categories = ['Wszystkie', ...Array.from(new Set(documents.map((d) => d.category)))]

  const filtered = documents.filter((d) => {
    const matchesCat = category === 'Wszystkie' || d.category === category
    const q = searchQuery.trim().toLowerCase()
    const matchesQuery =
      !q ||
      d.name.toLowerCase().includes(q) ||
      d.category.toLowerCase().includes(q) ||
      d.ai_summary.toLowerCase().includes(q)
    return matchesCat && matchesQuery
  })

  const selected = filtered.find((d) => d.id === selectedId) ?? filtered[0] ?? null

  return (
    <div className="space-y-5">
      {/* Pinned / Quick Access Files Strip */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {documents.slice(0, 4).map((doc) => {
          const isSheet = doc.mime_type === 'XLSX' || doc.mime_type === 'CSV'
          const isSelected = selected?.id === doc.id
          return (
            <button
              key={doc.id}
              onClick={() => setSelectedId(doc.id)}
              className={`flex items-center gap-3.5 rounded-none border bg-white p-4 text-left shadow-[0_1px_3px_rgba(15,23,42,0.06)] transition-all cursor-pointer ${
                isSelected
                  ? 'border-[#4285F4] bg-[#F8FAFE]'
                  : 'border-slate-200/70 hover:border-slate-300'
              }`}
            >
              {isSheet ? <SheetsIcon className="h-9 w-9 shrink-0" /> : <DocsIcon className="h-9 w-9 shrink-0" />}
              <div className="min-w-0">
                <p className="text-xs font-semibold text-slate-800 truncate">{doc.name}</p>
                <p className="mt-0.5 text-[11px] text-slate-400">
                  {doc.category} · {doc.size}
                </p>
              </div>
            </button>
          )
        })}
      </section>

      {/* Main Unified Drive Workspace */}
      <section className="overflow-hidden rounded-none border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
        {/* Underline Category Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 px-5">
          <div className="flex flex-wrap items-center gap-5">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`border-b-2 py-3.5 text-[13px] font-medium transition-colors cursor-pointer ${
                  category === cat
                    ? 'border-[#4285F4] text-[#1A73E8]'
                    : 'border-transparent text-slate-500 hover:text-slate-800'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs text-slate-400">Pliki: {filtered.length}</span>
            <a
              href="https://drive.google.com"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-none border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:border-[#4285F4] hover:text-[#1A73E8] transition-colors"
            >
              Otwórz w Google Drive
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 divide-y lg:divide-y-0 lg:divide-x divide-slate-200/80">
          {/* File table */}
          <div className="lg:col-span-8 overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-slate-100 bg-[#FAFBFD] text-xs font-medium text-slate-500">
                <tr>
                  <th className="px-5 py-3">Nazwa</th>
                  <th className="px-4 py-3">Właściciel</th>
                  <th className="px-4 py-3">Zmodyfikowano</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((doc) => {
                  const isSelected = selected?.id === doc.id
                  const isSheet = doc.mime_type === 'XLSX' || doc.mime_type === 'CSV'
                  return (
                    <tr
                      key={doc.id}
                      onClick={() => setSelectedId(doc.id)}
                      className={`cursor-pointer transition-colors ${
                        isSelected ? 'bg-[#F0F6FF]' : 'hover:bg-slate-50'
                      }`}
                    >
                      <td className="px-5 py-3">
                        <div className="flex items-center gap-2.5">
                          {isSheet ? (
                            <FileSpreadsheet className="h-4 w-4 text-[#34A853] shrink-0" />
                          ) : (
                            <FileText className="h-4 w-4 text-[#EA4335] shrink-0" />
                          )}
                          <span className="font-medium text-slate-800">{doc.name}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500">{doc.owner}</td>
                      <td className="px-4 py-3 text-xs text-slate-500">{doc.modified_at}</td>
                      <td className="px-4 py-3 text-xs">
                        {doc.indexed_status === 'indexed' ? (
                          <span className="font-medium text-[#188038]">Zindeksowany</span>
                        ) : (
                          <span className="font-medium text-[#B06000]">Przetwarzanie…</span>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {/* Clean Inspector Panel */}
          <div className="lg:col-span-4 p-5 bg-[#FAFBFD]/60 space-y-5">
            {selected ? (
              <>
                <div className="border-b border-slate-200/70 pb-3.5">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-[#4285F4]">
                    {selected.mime_type} · {selected.size}
                  </span>
                  <h3 className="mt-1 text-sm font-semibold text-slate-900 break-all">
                    {selected.name}
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">Właściciel: {selected.owner}</p>
                </div>

                <div>
                  <p className="text-xs font-semibold text-slate-700">Opis dokumentu</p>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                    {selected.ai_summary}
                  </p>
                </div>

                <div>
                  <p className="text-xs font-semibold text-slate-700 mb-2">Kluczowe informacje</p>
                  <ul className="space-y-1.5">
                    {selected.extracted_entities.map((entity) => (
                      <li
                        key={entity}
                        className="rounded-none border border-slate-200/80 bg-white px-3 py-2 text-xs text-slate-700"
                      >
                        {entity}
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            ) : null}
          </div>
        </div>
      </section>
    </div>
  )
}
