'use client'
import { useState, useRef } from 'react'
import { Search, Sparkles, Loader2, ChevronDown } from 'lucide-react'

const EXAMPLE_QUERIES = [
  'Find AI Engineers in India with 2+ years in Python, LangChain, RAG, and Vector Databases',
  'Senior React developers in Bangalore open to remote work with TypeScript experience',
  'ML engineers with TensorFlow and PyTorch, 3+ years, preferably in Mumbai or remote',
  'Full-stack developers with Next.js and FastAPI, startup experience preferred',
]

interface Props {
  onSearch: (query: string, realtime: boolean) => void
  loading: boolean
}

export default function SearchBar({ onSearch, loading }: Props) {
  const [query, setQuery] = useState('')
  const [realtime, setRealtime] = useState(true)
  const [showExamples, setShowExamples] = useState(false)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const handleSubmit = () => {
    if (!query.trim() || loading) return
    onSearch(query.trim(), realtime)
    setShowExamples(false)
  }

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) handleSubmit()
  }

  const pickExample = (q: string) => {
    setQuery(q)
    setShowExamples(false)
    textareaRef.current?.focus()
  }

  return (
    <div className="w-full max-w-3xl mx-auto">
      {/* Main input */}
      <div className="relative rounded-2xl border border-[#2a2a35] bg-[#18181f] shadow-2xl focus-within:border-violet-500 transition-colors duration-200">
        <div className="flex items-start gap-3 p-4">
          <div className="mt-0.5 shrink-0 w-8 h-8 rounded-lg bg-violet-500/10 flex items-center justify-center">
            <Sparkles size={15} className="text-violet-400" />
          </div>
          <textarea
            ref={textareaRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKey}
            rows={3}
            placeholder="Describe who you're looking for in plain English…&#10;e.g. Find AI Engineers in India with 2+ years in Python and LangChain, open to remote"
            className="flex-1 bg-transparent text-[#e2e8f0] placeholder-[#4a4a5a] text-sm leading-relaxed resize-none outline-none"
          />
        </div>

        {/* Footer bar */}
        <div className="flex items-center justify-between px-4 pb-3">
          <div className="flex items-center gap-4">
            {/* Realtime toggle */}
            <label className="flex items-center gap-2 cursor-pointer select-none">
              <div
                onClick={() => setRealtime(!realtime)}
                className={`relative w-9 h-5 rounded-full transition-colors duration-200 ${realtime ? 'bg-violet-600' : 'bg-[#2a2a35]'}`}
              >
                <div className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform duration-200 ${realtime ? 'translate-x-4' : ''}`} />
              </div>
              <span className="text-xs text-[#6b7280]">Live search</span>
            </label>

            {/* Examples dropdown */}
            <button
              onClick={() => setShowExamples(!showExamples)}
              className="flex items-center gap-1 text-xs text-[#6b7280] hover:text-violet-400 transition-colors"
            >
              Examples <ChevronDown size={12} className={`transition-transform ${showExamples ? 'rotate-180' : ''}`} />
            </button>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-[#3a3a4a]">⌘ Enter</span>
            <button
              onClick={handleSubmit}
              disabled={!query.trim() || loading}
              className="flex items-center gap-2 px-4 py-2 rounded-lg bg-violet-600 hover:bg-violet-500 disabled:opacity-40 disabled:cursor-not-allowed text-white text-sm font-medium transition-colors duration-150"
            >
              {loading ? <Loader2 size={14} className="animate-spin" /> : <Search size={14} />}
              {loading ? 'Searching…' : 'Search'}
            </button>
          </div>
        </div>
      </div>

      {/* Example queries */}
      {showExamples && (
        <div className="mt-2 rounded-xl border border-[#2a2a35] bg-[#18181f] overflow-hidden shadow-xl">
          {EXAMPLE_QUERIES.map((q, i) => (
            <button
              key={i}
              onClick={() => pickExample(q)}
              className="w-full text-left px-4 py-3 text-sm text-[#9ca3af] hover:bg-violet-500/10 hover:text-violet-300 transition-colors border-b border-[#2a2a35] last:border-0"
            >
              {q}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
