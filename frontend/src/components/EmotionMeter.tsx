import { EmotionSummary } from '../types'

const EMOTION_COLORS: Record<string, string> = {
  anxious: 'text-yellow-400',
  distressed: 'text-red-400',
  fear: 'text-red-500',
  sadness: 'text-blue-400',
  anger: 'text-orange-500',
  neutral: 'text-slate-400',
  hopeful: 'text-emerald-400',
  unknown: 'text-slate-500',
}

const URGENCY_COLOR = (score: number) => {
  if (score >= 0.75) return 'bg-red-500'
  if (score >= 0.5) return 'bg-orange-500'
  if (score >= 0.25) return 'bg-yellow-500'
  return 'bg-emerald-500'
}

interface Props {
  emotion: EmotionSummary | null
  compact?: boolean
}

export default function EmotionMeter({ emotion, compact = false }: Props) {
  if (!emotion) {
    return (
      <div className="text-slate-500 text-xs italic">No emotion data yet</div>
    )
  }

  const urgency = emotion.urgency ?? 0
  const colorClass = EMOTION_COLORS[emotion.dominant?.toLowerCase()] || 'text-slate-400'

  if (compact) {
    return (
      <div className="flex items-center gap-2">
        <span className={`text-xs font-medium capitalize ${colorClass}`}>{emotion.dominant || 'unknown'}</span>
        <div className="flex-1 bg-slate-700 rounded-full h-1.5">
          <div
            className={`h-1.5 rounded-full transition-all ${URGENCY_COLOR(urgency)}`}
            style={{ width: `${urgency * 100}%` }}
          />
        </div>
        <span className="text-xs text-slate-400">{Math.round(urgency * 100)}%</span>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-xs text-slate-400">Dominant Emotion</span>
        <span className={`text-sm font-semibold capitalize ${colorClass}`}>{emotion.dominant || 'unknown'}</span>
      </div>

      <div>
        <div className="flex justify-between text-xs text-slate-400 mb-1">
          <span>Urgency</span>
          <span>{Math.round(urgency * 100)}%</span>
        </div>
        <div className="bg-slate-700 rounded-full h-2">
          <div
            className={`h-2 rounded-full transition-all ${URGENCY_COLOR(urgency)}`}
            style={{ width: `${urgency * 100}%` }}
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <div>
          <div className="text-xs text-slate-400 mb-1">Valence</div>
          <div className="bg-slate-700 rounded-full h-1.5">
            <div
              className="h-1.5 rounded-full bg-brand-500"
              style={{ width: `${((emotion.valence + 1) / 2) * 100}%` }}
            />
          </div>
          <div className="text-xs text-slate-500 mt-0.5">
            {emotion.valence > 0 ? 'Positive' : 'Negative'} ({emotion.valence?.toFixed(2)})
          </div>
        </div>
        <div>
          <div className="text-xs text-slate-400 mb-1">Arousal</div>
          <div className="bg-slate-700 rounded-full h-1.5">
            <div
              className="h-1.5 rounded-full bg-violet-500"
              style={{ width: `${emotion.arousal * 100}%` }}
            />
          </div>
          <div className="text-xs text-slate-500 mt-0.5">
            {emotion.arousal > 0.5 ? 'High' : 'Low'} ({emotion.arousal?.toFixed(2)})
          </div>
        </div>
      </div>
    </div>
  )
}
