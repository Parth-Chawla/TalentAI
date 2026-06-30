'use client'
import { useState, useEffect } from 'react'
import { Sparkles, Database, AlertCircle, RefreshCw } from 'lucide-react'
import SearchBar from '@/components/SearchBar'
import CandidateCard from '@/components/CandidateCard'
import RequirementsPanel from '@/components/RequirementsPanel'
import StatsBar from '@/components/StatsBar'
import SkeletonCard from '@/components/SkeletonCard'
import { searchCandidates, getCandidateCount, type SearchResponse } from '@/lib/api'

type State = 'idle' | 'loading' | 'results' | 'error'

export default function HomePage() {
  const [state, setState] = useState<State>('idle')
  const [results, setResults] = useState<SearchResponse | null>(null)
  const [error, setError] = useState('')
  const [dbCount, setDbCount] = useState<number | null>(null)
  const [sortBy, setSortBy] = useState<'score' | 'experience'>('score')

  useEffect(() => {
    getCandidateCount().then(setDbCount).catch(() => {})
  }, [])

  const handleSearch = async (query: string, realtime: boolean) => {
    setState('loading')
    setError('')
    setResults(null)
    try {
      const data = await searchCandidates(query, 20, realtime)
      setResults(data)
      setState('results')
      // Refresh DB count after a search (new candidates may have been saved)
      getCandidateCount().then(setDbCount).catch(() => {})
    } catch (e: any) {
      setError(e?.response?.data?.detail || e?.message || 'Search failed. Is the backend running?')
      setState('error')
    }
  }

  const sorted = results
    ? [...results.candidates].sort((a, b) =>
        sortBy === 'score'
          ? b.match_score - a.match_score
          : (b.experience_years ?? 0) - (a.experience_years ?? 0),
      )
    : []

  return (
    <div className="min-h-screen bg-[#0f0f13]">
      {/* Nav */}
      <nav className="border-b border-[#2a2a35] bg-[#0f0f13]/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-violet-600 flex items-center justify-center">
              <Sparkles size={14} className="text-white" />
            </div>
            <span className="font-semibold text-[#f1f5f9] text-sm">TalentAI</span>
          </div>
          {dbCount !== null && (
            <div className="flex items-center gap-1.5 text-xs text-[#4a4a5a]">
              <Database size={11} />
              <span>{dbCount.toLocaleString()} in knowledge base</span>
            </div>
          )}
        </div>
      </nav>

      <main className="max-w-6xl mx-auto px-6 py-12">
        {/* Hero */}
        {state === 'idle' && (
          <div className="text-center mb-12">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-violet-500/10 border border-violet-500/20 text-violet-400 text-xs font-medium mb-6">
              <span className="w-1.5 h-1.5 rounded-full bg-violet-400 pulse-ring" />
              AI-Powered · Real-Time Discovery · Semantic Matching
            </div>
            <h1 className="text-4xl md:text-5xl font-bold text-[#f1f5f9] mb-4 leading-tight">
              Find the right talent,<br />
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-violet-400 to-fuchsia-400">
                not just a profile
              </span>
            </h1>
            <p className="text-[#6b7280] text-lg max-w-xl mx-auto mb-10">
              Describe who you need in plain English. Our AI searches LinkedIn, GitHub, Wellfound,
              and the open web — then ranks results by match quality.
            </p>
          </div>
        )}

        {/* Search */}
        <div className={state !== 'idle' ? 'mb-8' : 'mb-4'}>
          <SearchBar onSearch={handleSearch} loading={state === 'loading'} />
        </div>

        {/* Loading skeletons */}
        {state === 'loading' && (
          <div className="space-y-4 mt-8">
            <div className="flex items-center gap-2 text-sm text-[#6b7280] mb-6">
              <RefreshCw size={13} className="animate-spin text-violet-400" />
              Parsing requirements, searching database, discovering candidates live…
            </div>
            {Array.from({ length: 5 }).map((_, i) => <SkeletonCard key={i} />)}
          </div>
        )}

        {/* Error */}
        {state === 'error' && (
          <div className="flex items-start gap-3 p-5 rounded-xl border border-red-500/20 bg-red-500/5 mt-6">
            <AlertCircle size={18} className="text-red-400 shrink-0 mt-0.5" />
            <div>
              <p className="text-red-300 font-medium mb-1">Search failed</p>
              <p className="text-sm text-red-400/70">{error}</p>
            </div>
          </div>
        )}

        {/* Results */}
        {state === 'results' && results && (
          <div>
            <RequirementsPanel req={results.parsed_requirements} />
            <div className="flex items-center justify-between mb-4">
              <StatsBar
                total={results.total_found}
                fromDb={results.from_database}
                fromRealtime={results.from_realtime}
                timeMs={results.search_time_ms}
              />
              <div className="flex items-center gap-1.5 ml-6 shrink-0">
                <span className="text-xs text-[#4a4a5a]">Sort:</span>
                {(['score', 'experience'] as const).map((s) => (
                  <button
                    key={s}
                    onClick={() => setSortBy(s)}
                    className={`px-3 py-1 rounded-lg text-xs font-medium transition-colors ${
                      sortBy === s
                        ? 'bg-violet-600 text-white'
                        : 'bg-[#18181f] text-[#6b7280] hover:text-[#9ca3af] border border-[#2a2a35]'
                    }`}
                  >
                    {s === 'score' ? 'Match %' : 'Experience'}
                  </button>
                ))}
              </div>
            </div>

            {sorted.length === 0 ? (
              <div className="text-center py-20 text-[#4a4a5a]">
                <p className="text-4xl mb-4">🔍</p>
                <p className="font-medium text-[#6b7280]">No candidates found</p>
                <p className="text-sm mt-1">Try broader search terms or enable live search</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {sorted.map((c, i) => (
                  <CandidateCard key={c.id || `${c.name}-${i}`} candidate={c} index={i} />
                ))}
              </div>
            )}
          </div>
        )}

        {/* Idle feature grid */}
        {state === 'idle' && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-16">
            {[
              { icon: '🌐', title: 'Multi-source discovery', desc: 'Searches LinkedIn, GitHub, Wellfound, personal portfolios, and the open web simultaneously.' },
              { icon: '🧠', title: 'AI requirement parsing', desc: 'Natural language → structured requirements. No form-filling, just describe the role.' },
              { icon: '📊', title: 'Semantic ranking', desc: 'Vector similarity + GPT scoring gives each candidate a transparent match percentage with reasoning.' },
            ].map((f) => (
              <div key={f.title} className="rounded-xl border border-[#2a2a35] bg-[#18181f] p-5">
                <div className="text-2xl mb-3">{f.icon}</div>
                <h3 className="text-[#e2e8f0] font-semibold text-sm mb-2">{f.title}</h3>
                <p className="text-xs text-[#6b7280] leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
