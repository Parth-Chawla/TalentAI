'use client'
import { ExternalLink, MapPin, Briefcase, Clock, Zap, CheckCircle } from 'lucide-react'
import type { Candidate } from '@/lib/api'

const SOURCE_COLORS: Record<string, string> = {
  LinkedIn: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
  GitHub: 'bg-gray-500/10 text-gray-300 border-gray-500/20',
  Wellfound: 'bg-orange-500/10 text-orange-400 border-orange-500/20',
  Web: 'bg-slate-500/10 text-slate-400 border-slate-500/20',
}

function ScoreRing({ score }: { score: number }) {
  const pct = Math.round(score * 100)
  const color = pct >= 80 ? '#22c55e' : pct >= 60 ? '#eab308' : pct >= 40 ? '#f97316' : '#ef4444'
  const radius = 20
  const circ = 2 * Math.PI * radius
  const dash = (pct / 100) * circ

  return (
    <div className="relative w-14 h-14 shrink-0">
      <svg viewBox="0 0 48 48" className="w-full h-full -rotate-90">
        <circle cx="24" cy="24" r={radius} fill="none" stroke="#2a2a35" strokeWidth="4" />
        <circle
          cx="24" cy="24" r={radius} fill="none"
          stroke={color} strokeWidth="4"
          strokeDasharray={`${dash} ${circ - dash}`}
          strokeLinecap="round"
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-xs font-bold" style={{ color }}>{pct}%</span>
      </div>
    </div>
  )
}

interface Props {
  candidate: Candidate
  index: number
}

export default function CandidateCard({ candidate, index }: Props) {
  const primaryLink = Object.values(candidate.profile_links || {})[0]

  return (
    <div
      className="fade-in group relative rounded-xl border border-[#2a2a35] bg-[#18181f] hover:border-violet-500/40 hover:bg-[#1c1c25] transition-all duration-200 p-5"
      style={{ animationDelay: `${index * 40}ms` }}
    >
      {/* Top row */}
      <div className="flex items-start justify-between gap-4 mb-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-0.5">
            <h3 className="text-[#f1f5f9] font-semibold text-base truncate">{candidate.name}</h3>
            {candidate.is_open_to_work && (
              <span className="shrink-0 flex items-center gap-1 px-2 py-0.5 rounded-full bg-green-500/10 text-green-400 text-[10px] font-medium border border-green-500/20">
                <CheckCircle size={9} /> Open
              </span>
            )}
          </div>
          <div className="flex items-center gap-3 text-sm text-[#6b7280] flex-wrap">
            {candidate.current_role && (
              <span className="flex items-center gap-1">
                <Briefcase size={12} />
                {candidate.current_role}
                {candidate.company ? ` · ${candidate.company}` : ''}
              </span>
            )}
            {candidate.location && (
              <span className="flex items-center gap-1">
                <MapPin size={12} />
                {candidate.location}
              </span>
            )}
            {candidate.experience_years != null && candidate.experience_years > 0 && (
              <span className="flex items-center gap-1">
                <Clock size={12} />
                {candidate.experience_years}y exp
              </span>
            )}
          </div>
        </div>
        <ScoreRing score={candidate.match_score} />
      </div>

      {/* Skills */}
      {candidate.skills.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mb-3">
          {candidate.skills.slice(0, 8).map((s) => (
            <span key={s} className="px-2 py-0.5 rounded-md bg-violet-500/10 text-violet-300 text-[11px] font-medium border border-violet-500/20">
              {s}
            </span>
          ))}
          {candidate.skills.length > 8 && (
            <span className="px-2 py-0.5 rounded-md bg-[#2a2a35] text-[#6b7280] text-[11px]">
              +{candidate.skills.length - 8} more
            </span>
          )}
        </div>
      )}

      {/* Match reason */}
      {candidate.match_reason && (
        <div className="flex items-start gap-2 mb-3 p-3 rounded-lg bg-violet-500/5 border border-violet-500/10">
          <Zap size={13} className="text-violet-400 mt-0.5 shrink-0" />
          <p className="text-xs text-[#9ca3af] leading-relaxed">{candidate.match_reason}</p>
        </div>
      )}

      {/* Recent activity */}
      {candidate.recent_activity && (
        <p className="text-xs text-[#6b7280] mb-3 italic truncate">↳ {candidate.recent_activity}</p>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 flex-wrap">
          {candidate.sources.map((src) => (
            <span key={src} className={`px-2 py-0.5 rounded-full text-[10px] font-medium border ${SOURCE_COLORS[src] || SOURCE_COLORS.Web}`}>
              {src}
            </span>
          ))}
        </div>
        {primaryLink && (
          <a
            href={primaryLink}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 text-xs text-[#6b7280] hover:text-violet-400 transition-colors"
          >
            View profile <ExternalLink size={11} />
          </a>
        )}
      </div>
    </div>
  )
}
