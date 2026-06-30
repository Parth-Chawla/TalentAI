export default function SkeletonCard() {
  return (
    <div className="rounded-xl border border-[#2a2a35] bg-[#18181f] p-5 space-y-3">
      <div className="flex items-start justify-between">
        <div className="space-y-2 flex-1">
          <div className="skeleton h-5 w-40" />
          <div className="skeleton h-3.5 w-64" />
        </div>
        <div className="skeleton w-14 h-14 rounded-full" />
      </div>
      <div className="flex gap-2">
        {[60, 72, 48, 80].map((w, i) => (
          <div key={i} className="skeleton h-5 rounded-md" style={{ width: w }} />
        ))}
      </div>
      <div className="skeleton h-16 w-full rounded-lg" />
      <div className="flex justify-between">
        <div className="flex gap-2">
          <div className="skeleton h-4 w-16 rounded-full" />
          <div className="skeleton h-4 w-14 rounded-full" />
        </div>
        <div className="skeleton h-4 w-20" />
      </div>
    </div>
  )
}
