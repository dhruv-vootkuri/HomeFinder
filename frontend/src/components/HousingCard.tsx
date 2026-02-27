import { ExternalLink, Send, CheckCircle, Clock, XCircle } from 'lucide-react'
import { HousingProgram, EligibilityResult } from '../types'

interface Props {
  program: HousingProgram
  eligibility?: EligibilityResult
  onApply: () => void
  applying: boolean
  applied: boolean
  applicationStatus?: string
}

const TYPE_COLORS: Record<string, string> = {
  emergency: 'bg-red-900/40 text-red-300',
  transitional: 'bg-yellow-900/40 text-yellow-300',
  permanent_supportive: 'bg-purple-900/40 text-purple-300',
  rapid_rehousing: 'bg-blue-900/40 text-blue-300',
  voucher: 'bg-green-900/40 text-green-300',
  general: 'bg-slate-700 text-slate-300',
}

const STATUS_ICON = (status: string) => {
  switch (status) {
    case 'submitted': return <CheckCircle className="w-3.5 h-3.5 text-emerald-400" />
    case 'pending': return <Clock className="w-3.5 h-3.5 text-yellow-400" />
    case 'failed': return <XCircle className="w-3.5 h-3.5 text-red-400" />
    default: return null
  }
}

export default function HousingCard({ program, eligibility, onApply, applying, applied, applicationStatus }: Props) {
  const typeClass = TYPE_COLORS[program.program_type || 'general'] || TYPE_COLORS.general

  return (
    <div className="bg-slate-800/50 border border-slate-700 rounded-xl p-4 hover:border-slate-600 transition-colors">
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-white truncate">{program.name}</h3>
          {program.organization && (
            <p className="text-xs text-slate-400">{program.organization}</p>
          )}
        </div>
        {program.relevancy_score != null && (
          <span className="text-xs font-mono text-brand-400 shrink-0">
            {Math.round(program.relevancy_score * 100)}% match
          </span>
        )}
      </div>

      <div className="flex flex-wrap gap-1.5 mb-3">
        {program.program_type && (
          <span className={`text-xs px-2 py-0.5 rounded-full ${typeClass}`}>
            {program.program_type.replace('_', ' ')}
          </span>
        )}
        {program.location && (
          <span className="text-xs px-2 py-0.5 rounded-full bg-slate-700 text-slate-300">
            {program.location}
          </span>
        )}
        {eligibility && (
          <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
            eligibility.eligible
              ? 'bg-emerald-900/40 text-emerald-400 border border-emerald-800'
              : 'bg-red-900/40 text-red-400 border border-red-900'
          }`}>
            {eligibility.eligible ? `Eligible (${Math.round(eligibility.confidence * 100)}%)` : 'Not Eligible'}
          </span>
        )}
      </div>

      {program.description && (
        <p className="text-xs text-slate-400 mb-3 line-clamp-2">{program.description}</p>
      )}

      {eligibility?.barriers && eligibility.barriers.length > 0 && (
        <div className="mb-3">
          <p className="text-xs text-slate-500 mb-1">Barriers:</p>
          <ul className="space-y-0.5">
            {eligibility.barriers.slice(0, 2).map((b, i) => (
              <li key={i} className="text-xs text-red-400/80 flex items-start gap-1">
                <span className="mt-0.5">•</span>{b}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex items-center gap-2 mt-auto pt-2 border-t border-slate-700">
        {program.url && (
          <a
            href={program.url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 text-xs text-brand-400 hover:text-brand-300 transition-colors"
          >
            <ExternalLink className="w-3 h-3" />
            View
          </a>
        )}
        <div className="flex-1" />
        {applied ? (
          <div className="flex items-center gap-1 text-xs text-slate-400">
            {STATUS_ICON(applicationStatus || 'submitted')}
            <span className="capitalize">{applicationStatus || 'Applied'}</span>
          </div>
        ) : (
          <button
            onClick={onApply}
            disabled={applying || !eligibility?.eligible}
            className={`flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg font-medium transition-colors ${
              eligibility?.eligible
                ? applying
                  ? 'bg-brand-700 text-brand-300 cursor-wait'
                  : 'bg-brand-600 hover:bg-brand-500 text-white'
                : 'bg-slate-700 text-slate-500 cursor-not-allowed'
            }`}
          >
            <Send className="w-3 h-3" />
            {applying ? 'Applying...' : 'Apply'}
          </button>
        )}
      </div>
    </div>
  )
}
