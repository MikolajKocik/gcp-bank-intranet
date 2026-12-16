import { BookOpen, ChevronRight, FileText, Loader2, Search } from 'lucide-react'
import { useState } from 'react'
import { queryKnowledgeBase } from '../api'
import { MOCK_DRIVE_DOCS } from '../data/mockData'
import type { RagMessage } from '../types'

const POPULAR_QUESTIONS = [
  'Jaki jest próg raportowania AML do GIIF i kiedy weryfikujemy UBO?',
  'Jaki jest wymagany wkład własny przy kredycie hipotecznym?',
  'Jak długo przechowujemy dokumentację kredytową zgodnie z RODO?',
]

export function KnowledgeBaseView() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [results, setResults] = useState<{ question: string; answer: RagMessage }[]>([])

  const runSearch = async (text?: string) => {
    const q = (text ?? query).trim()
    if (!q || loading) return
    setQuery(q)
    setLoading(true)
    try {
      const answer = await queryKnowledgeBase(q)
      setResults((prev) => [{ question: q, answer }, ...prev])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-5">
      {/* Search Header Card — Knowledge Center style */}
      <section className="rounded-none border border-slate-200/80 bg-white p-6 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
        <div className="max-w-2xl">
          <h1 className="text-lg font-semibold text-slate-900">Centrum wiedzy i procedur</h1>
          <p className="mt-1 text-xs text-slate-500">
            Przeszukuj zindeksowane procedury bankowe, instrukcje kredytowe i polityki AML ze
            wskazaniem dokładnych źródeł.
          </p>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              void runSearch()
            }}
            className="mt-4 flex items-center gap-2"
          >
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Wpisz pytanie lub nazwę procedury..."
                className="h-10 w-full rounded-none border border-slate-200 bg-[#FAFBFD] pl-10 pr-4 text-sm text-slate-800 placeholder:text-slate-400 focus:border-[#4285F4] focus:bg-white focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="h-10 rounded-none bg-[#4285F4] hover:bg-[#1967D2] px-5 text-xs font-semibold text-white disabled:opacity-50 transition-colors cursor-pointer"
            >
              Szukaj
            </button>
          </form>
        </div>
      </section>

      {/* 2-Column Knowledge Portal Layout */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12 items-start">
        {/* Left (8 cols): Search Results / Editorial Answers */}
        <div className="xl:col-span-8 space-y-4">
          {loading && (
            <div className="flex items-center gap-2.5 rounded-none border border-slate-200/80 bg-white p-5 text-xs text-slate-500 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
              <Loader2 className="h-4 w-4 animate-spin text-[#4285F4]" />
              Przeszukiwanie zindeksowanych procedur bankowych…
            </div>
          )}

          {results.map((item) => (
            <article
              key={item.answer.id}
              className="rounded-none border border-slate-200/80 bg-white p-6 shadow-[0_1px_3px_rgba(15,23,42,0.06)] space-y-4"
            >
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h2 className="text-sm font-semibold text-slate-900">{item.question}</h2>
                <span className="text-[11px] text-slate-400">{item.answer.timestamp}</span>
              </div>

              <p className="text-sm leading-relaxed text-slate-700 whitespace-pre-line">
                {item.answer.content}
              </p>

              {item.answer.sources && item.answer.sources.length > 0 && (
                <div className="pt-3 border-t border-slate-100 space-y-2">
                  <p className="text-xs font-semibold text-slate-500">Źródła w dokumentacji</p>
                  {item.answer.sources.map((src, idx) => (
                    <div
                      key={idx}
                      className="rounded-none border border-slate-200/80 bg-[#FAFBFD] p-3.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="flex items-center gap-1.5 font-semibold text-[#1A73E8]">
                          <FileText className="h-3.5 w-3.5" />
                          {src.document_title}
                        </span>
                        <span className="font-medium text-[#188038]">
                          Trafność {Math.round(src.similarity * 100)}%
                        </span>
                      </div>
                      <p className="mt-1 font-medium text-slate-700">{src.section}</p>
                      <p className="mt-1 text-slate-500">„{src.excerpt}”</p>
                    </div>
                  ))}
                </div>
              )}
            </article>
          ))}

          {results.length === 0 && !loading && (
            <section className="rounded-none border border-slate-200/80 bg-white p-6 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
              <h2 className="text-sm font-semibold text-slate-800 mb-3">
                Najczęściej wyszukiwane zagadnienia
              </h2>
              <div className="divide-y divide-slate-100">
                {POPULAR_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    onClick={() => void runSearch(q)}
                    className="flex w-full items-center justify-between py-3.5 text-left text-[13px] text-slate-700 hover:text-[#1A73E8] transition-colors cursor-pointer"
                  >
                    <span>{q}</span>
                    <ChevronRight className="h-4 w-4 text-slate-400 shrink-0" />
                  </button>
                ))}
              </div>
            </section>
          )}
        </div>

        {/* Right (4 cols): Indexed Procedures Catalog */}
        <aside className="xl:col-span-4 space-y-5">
          <div className="rounded-none border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-800">Katalog procedur</h2>
              <span className="text-xs font-medium text-[#188038]">142 dokumenty</span>
            </div>
            <div className="divide-y divide-slate-100">
              {MOCK_DRIVE_DOCS.map((doc) => (
                <button
                  key={doc.id}
                  onClick={() => void runSearch(`Podsumuj dokument ${doc.name}`)}
                  className="flex w-full items-start gap-2.5 py-3 text-left hover:text-[#1A73E8] transition-colors cursor-pointer"
                >
                  <BookOpen className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-slate-800 truncate">{doc.name}</p>
                    <p className="text-[11px] text-slate-400">{doc.category}</p>
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-none border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.06)]">
            <h2 className="mb-3 text-sm font-semibold text-slate-800">Szybkie pytania</h2>
            <div className="space-y-1.5">
              {POPULAR_QUESTIONS.map((q) => (
                <button
                  key={q}
                  onClick={() => void runSearch(q)}
                  className="block w-full rounded-none px-2.5 py-2 text-left text-xs text-slate-600 hover:bg-[#F3F6FA] hover:text-[#1A73E8] transition-colors cursor-pointer"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  )
}
