import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Phone, MapPin, Clock, AlertTriangle, CheckCircle, User } from 'lucide-react'
import { Client } from '../types'
import EmotionMeter from './EmotionMeter'
import { formatDistanceToNow } from 'date-fns'

interface Props {
  client: Client
}

const STATUS_CONFIG = {
  pending: { label: 'Pending Call', color: 'text-slate-400', bg: 'bg-slate-800' },
  processing: { label: 'Processing', color: 'text-yellow-400', bg: 'bg-yellow-900/30' },
  complete: { label: 'Complete', color: 'text-emerald-400', bg: 'bg-emerald-900/30' },
}

const URGENCY_BORDER = (score: number | null) => {
  if (!score) return 'border-slate-700'
  if (score >= 0.75) return 'border-red-600'
  if (score >= 0.5) return 'border-orange-600'
  return 'border-slate-700'
}

export default function ClientWidget({ client }: Props) {
  const navigate = useNavigate()
  const statusCfg = STATUS_CONFIG[client.status] || STATUS_CONFIG.pending
  const eligibleCount = client.eligibility_scores
    ? Object.values(client.eligibility_scores).filter((e: any) => e.eligible).length
    : null

  return (
    <div
      onClick={() => navigate(`/clients/${client.id}`)}
      className={`bg-slate-900 border-2 ${URGENCY_BORDER(client.urgency_score)} rounded-xl p-4 cursor-pointer hover:border-brand-600 transition-all hover:-translate-y-0.5 hover:shadow-xl hover:shadow-brand-900/20`}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-full bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center text-white font-semibold text-sm shrink-0">
            {(client.name || client.phone_number)[0].toUpperCase()}
          </div>
          <div>
            <p className="font-semibold text-white text-sm">{client.name || 'Unknown'}</p>
            <p className="text-xs text-slate-400 flex items-center gap-1">
              <Phone className="w-3 h-3" />
              {client.phone_number}
            </p>
          </div>
        </div>
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${statusCfg.bg} ${statusCfg.color}`}>
          {statusCfg.label}
        </span>
      </div>

      {/* Location & Duration */}
      <div className="flex flex-wrap gap-2 mb-3 text-xs text-slate-400">
        {client.location && (
          <span className="flex items-center gap-1">
            <MapPin className="w-3 h-3" />{client.location}
          </span>
        )}
        {client.length_of_homelessness && (
          <span className="flex items-center gap-1">
            <Clock className="w-3 h-3" />{client.length_of_homelessness}
          </span>
        )}
      </div>

      {/* Urgency score */}
      {client.urgency_score != null && client.urgency_score > 0 && (
        <div className="mb-3">
          <EmotionMeter emotion={client.emotion_summary} compact />
        </div>
      )}

      {/* Quick stats */}
      <div className="flex items-center gap-3 pt-3 border-t border-slate-800 text-xs">
        {client.urgency_score != null && client.urgency_score >= 0.7 && (
          <span className="flex items-center gap-1 text-red-400">
            <AlertTriangle className="w-3 h-3" />
            High Urgency
          </span>
        )}
        {eligibleCount != null && (
          <span className="flex items-center gap-1 text-emerald-400">
            <CheckCircle className="w-3 h-3" />
            {eligibleCount} programs
          </span>
        )}
        {client.veteran_status === 'yes' && (
          <span className="text-brand-400 font-medium">Veteran</span>
        )}
        <span className="ml-auto text-slate-500">
          {formatDistanceToNow(new Date(client.created_at), { addSuffix: true })}
        </span>
      </div>
    </div>
  )
}
