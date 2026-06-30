'use client'
import { Tag, MapPin, Briefcase, Clock, Wifi } from 'lucide-react'
import type { ParsedRequirements } from '@/lib/api'

export default function RequirementsPanel({ req }: { req: ParsedRequirements }) {
  return (
    <div className="rounded-xl border border-[#2a2a35] bg-[#18181f] p-4 mb-6">
      <p className="text-[10px] uppercase tracking-widest text-[#4a4a5a] font-medium mb-3">Parsed Requirements</p>
      <div className="flex flex-wrap gap-3 text-sm">
        <span className="flex items-center gap-1.5 text-violet-300 font-medium">
          <Briefcase size={13} /> {req.job_title}
        </span>
        {req.location && (
          <span className="flex items-center gap-1.5 text-[#9ca3af]">
            <MapPin size={13} /> {req.location}
          </span>
        )}
        {req.experience_min != null && (
          <span className="flex items-center gap-1.5 text-[#9ca3af]">
            <Clock size={13} /> {req.experience_min}+ years
          </span>
        )}
        {req.remote_ok && (
          <span className="flex items-center gap-1.5 text-green-400">
            <Wifi size={13} /> Remote OK
          </span>
        )}
      </div>
      {req.skills.length > 0 && (
        <div className="flex flex-wrap gap-1.5 mt-3">
          {req.skills.map((s) => (
            <span key={s} className="flex items-center gap-1 px-2 py-0.5 rounded-md bg-[#2a2a35] text-[#9ca3af] text-[11px]">
              <Tag size={9} /> {s}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
