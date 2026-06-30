'use client'
import { Database, Globe, Timer, Users } from 'lucide-react'

interface Props {
  total: number
  fromDb: number
  fromRealtime: number
  timeMs: number
}

export default function StatsBar({ total, fromDb, fromRealtime, timeMs }: Props) {
  return (
    <div className="flex flex-wrap items-center gap-4 mb-5 text-sm text-[#6b7280]">
      <span className="flex items-center gap-1.5 text-[#e2e8f0] font-semibold">
        <Users size={14} className="text-violet-400" />
        {total} candidates found
      </span>
      <span className="flex items-center gap-1.5">
        <Database size={13} /> {fromDb} from database
      </span>
      <span className="flex items-center gap-1.5">
        <Globe size={13} /> {fromRealtime} discovered live
      </span>
      <span className="flex items-center gap-1.5 ml-auto">
        <Timer size={13} /> {(timeMs / 1000).toFixed(1)}s
      </span>
    </div>
  )
}
