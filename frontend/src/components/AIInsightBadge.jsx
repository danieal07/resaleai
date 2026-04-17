import { HiOutlineSparkles } from 'react-icons/hi2'

export default function AIInsightBadge({ score, label = 'AI Verified' }) {
  const color = score >= 0.7 ? 'text-error' : score >= 0.4 ? 'text-yellow-400' : 'text-tertiary'
  const bgColor = score >= 0.7 ? 'bg-error/10' : score >= 0.4 ? 'bg-yellow-400/10' : 'bg-tertiary/10'

  return (
    <div className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full ${bgColor} glass`}>
      <HiOutlineSparkles className={`text-sm ${color}`} />
      <span className={`text-xs font-medium tracking-wide uppercase ${color}`}>
        {label}
      </span>
    </div>
  )
}
