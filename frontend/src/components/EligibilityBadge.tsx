interface Props {
  eligible: boolean
  confidence: number
  label?: string
  size?: 'sm' | 'md'
}

export default function EligibilityBadge({ eligible, confidence, label, size = 'md' }: Props) {
  const base = size === 'sm' ? 'text-xs px-2 py-0.5' : 'text-xs px-2.5 py-1'
  const color = eligible
    ? confidence >= 0.8
      ? 'bg-emerald-900/50 text-emerald-400 border border-emerald-700'
      : 'bg-yellow-900/50 text-yellow-400 border border-yellow-700'
    : 'bg-red-900/50 text-red-400 border border-red-800'

  return (
    <span className={`inline-flex items-center gap-1 rounded-full font-medium ${base} ${color}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${eligible ? (confidence >= 0.8 ? 'bg-emerald-400' : 'bg-yellow-400') : 'bg-red-400'}`} />
      {label && <span>{label}</span>}
      {eligible ? `Eligible ${Math.round(confidence * 100)}%` : 'Not Eligible'}
    </span>
  )
}
