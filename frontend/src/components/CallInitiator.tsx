import { useState } from 'react'
import { Phone, PhoneCall, X } from 'lucide-react'

interface Props {
  clientId: string
  phoneNumber: string
  onCallInitiated: () => void
}

export default function CallInitiator({ clientId, phoneNumber, onCallInitiated }: Props) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<'idle' | 'calling' | 'active'>('idle')

  const handleCall = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(`/api/calls/initiate?phone_number=${encodeURIComponent(phoneNumber)}&client_id=${clientId}`, {
        method: 'POST',
      })
      if (!res.ok) throw new Error(await res.text())
      setStatus('calling')
      onCallInitiated()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  if (status === 'calling') {
    return (
      <div className="flex items-center gap-3 bg-emerald-900/30 border border-emerald-700 rounded-xl p-4">
        <div className="w-8 h-8 rounded-full bg-emerald-500 flex items-center justify-center animate-pulse">
          <PhoneCall className="w-4 h-4 text-white" />
        </div>
        <div>
          <p className="text-sm font-medium text-emerald-400">Call in Progress</p>
          <p className="text-xs text-slate-400">Connecting to {phoneNumber}…</p>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      <button
        onClick={handleCall}
        disabled={loading}
        className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-medium text-sm px-4 py-2.5 rounded-xl transition-colors w-full justify-center"
      >
        <Phone className="w-4 h-4" />
        {loading ? 'Initiating Call…' : `Call ${phoneNumber}`}
      </button>
      {error && (
        <div className="flex items-start gap-2 bg-red-900/30 border border-red-800 rounded-lg p-3">
          <X className="w-3.5 h-3.5 text-red-400 mt-0.5 shrink-0" />
          <p className="text-xs text-red-400">{error}</p>
        </div>
      )}
    </div>
  )
}
