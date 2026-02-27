import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft, Phone, MapPin, RefreshCw, Search, Brain, Target,
  FileText, Activity, BarChart2, CheckCircle, XCircle
} from 'lucide-react'
import { Client, HousingProgram, Application, GraphData, CallSession, F1Metrics } from '../types'
import EmotionMeter from '../components/EmotionMeter'
import EligibilityBadge from '../components/EligibilityBadge'
import HousingCard from '../components/HousingCard'
import CallInitiator from '../components/CallInitiator'
import ReferralGraph from '../components/ReferralGraph'
import { api } from '../api/client'
import { format } from 'date-fns'

type Tab = 'overview' | 'eligibility' | 'housing' | 'graph' | 'transcript'

export default function ClientDetail() {
  const { clientId } = useParams<{ clientId: string }>()
  const navigate = useNavigate()

  const [client, setClient] = useState<Client | null>(null)
  const [programs, setPrograms] = useState<HousingProgram[]>([])
  const [applications, setApplications] = useState<Application[]>([])
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] })
  const [callSession, setCallSession] = useState<CallSession | null>(null)
  const [summary, setSummary] = useState<string>('')
  const [f1Metrics, setF1Metrics] = useState<F1Metrics | null>(null)

  const [tab, setTab] = useState<Tab>('overview')
  const [loading, setLoading] = useState(true)
  const [runningEligibility, setRunningEligibility] = useState(false)
  const [searchingHousing, setSearchingHousing] = useState(false)
  const [applyingTo, setApplyingTo] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const fetchClient = useCallback(async () => {
    if (!clientId) return
    try {
      const [c, progs, apps, graph] = await Promise.all([
        api.getClient(clientId),
        api.getPrograms(clientId),
        api.getApplications(clientId),
        api.getGraph(clientId).catch(() => ({ nodes: [], links: [] })),
      ])
      setClient(c)
      setPrograms(progs)
      setApplications(apps)
      setGraphData(graph)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [clientId])

  useEffect(() => {
    fetchClient()
    const iv = setInterval(fetchClient, 8000)
    return () => clearInterval(iv)
  }, [fetchClient])

  useEffect(() => {
    if (client && !summary) {
      api.getClientSummary(clientId!).then(r => setSummary(r.summary)).catch(() => {})
    }
  }, [client, clientId, summary])

  const runEligibility = async () => {
    if (!clientId) return
    setRunningEligibility(true)
    setError(null)
    try {
      const result = await api.runEligibility(clientId)
      setF1Metrics(result.f1_metrics)
      await fetchClient()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setRunningEligibility(false)
    }
  }

  const searchHousing = async () => {
    if (!clientId) return
    setSearchingHousing(true)
    setError(null)
    try {
      await api.searchHousing(clientId)
      await fetchClient()
      setTab('housing')
    } catch (e: any) {
      setError(e.message)
    } finally {
      setSearchingHousing(false)
    }
  }

  const handleApply = async (programId: string) => {
    if (!clientId) return
    setApplyingTo(programId)
    try {
      await api.applyToProgram(clientId, programId)
      await fetchClient()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setApplyingTo(null)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="text-slate-400 text-sm animate-pulse">Loading client…</div>
      </div>
    )
  }

  if (!client) {
    return (
      <div className="flex flex-col items-center justify-center h-screen gap-3">
        <p className="text-slate-400">Client not found.</p>
        <button onClick={() => navigate('/')} className="text-brand-400 text-sm">Go back</button>
      </div>
    )
  }

  const tabs: { id: Tab; label: string; icon: React.FC<any> }[] = [
    { id: 'overview', label: 'Overview', icon: Activity },
    { id: 'eligibility', label: 'Eligibility', icon: Target },
    { id: 'housing', label: `Housing (${programs.length})`, icon: Search },
    { id: 'graph', label: 'Referral Graph', icon: BarChart2 },
    { id: 'transcript', label: 'Transcript', icon: FileText },
  ]

  const eligiblePrograms = client.eligibility_scores
    ? Object.entries(client.eligibility_scores).filter(([, v]) => (v as any).eligible)
    : []

  return (
    <div className="max-w-6xl mx-auto p-6">
      {/* Back + Header */}
      <div className="flex items-start justify-between mb-6">
        <div className="flex items-start gap-3">
          <button onClick={() => navigate('/')} className="mt-1 text-slate-400 hover:text-white transition-colors">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <div className="flex items-center gap-2 mb-1">
              <h1 className="text-2xl font-bold text-white">{client.name || 'Unknown Client'}</h1>
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                client.status === 'complete' ? 'bg-emerald-900/40 text-emerald-400' :
                client.status === 'processing' ? 'bg-yellow-900/40 text-yellow-400' :
                'bg-slate-700 text-slate-400'
              }`}>{client.status}</span>
            </div>
            <div className="flex flex-wrap items-center gap-3 text-sm text-slate-400">
              <span className="flex items-center gap-1"><Phone className="w-3.5 h-3.5" />{client.phone_number}</span>
              {client.location && <span className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5" />{client.location}</span>}
              {client.age && <span>{client.age} years old</span>}
              {client.veteran_status === 'yes' && <span className="text-brand-400 font-medium">Veteran</span>}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={fetchClient} className="p-2 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors">
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-900/30 border border-red-800 rounded-lg p-3 mb-4 text-sm text-red-400">{error}</div>
      )}

      {/* Action Bar */}
      <div className="flex flex-wrap gap-2 mb-6">
        <CallInitiator clientId={client.id} phoneNumber={client.phone_number} onCallInitiated={fetchClient} />
        <button
          onClick={runEligibility}
          disabled={runningEligibility}
          className="flex items-center gap-2 bg-violet-700 hover:bg-violet-600 disabled:opacity-50 text-white text-sm font-medium px-4 py-2.5 rounded-xl transition-colors"
        >
          <Brain className="w-4 h-4" />
          {runningEligibility ? 'Classifying…' : 'Run Eligibility (Fastino)'}
        </button>
        <button
          onClick={searchHousing}
          disabled={searchingHousing}
          className="flex items-center gap-2 bg-brand-700 hover:bg-brand-600 disabled:opacity-50 text-white text-sm font-medium px-4 py-2.5 rounded-xl transition-colors"
        >
          <Search className="w-4 h-4" />
          {searchingHousing ? 'Searching…' : 'Search Housing (Tavily)'}
        </button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-slate-900 rounded-xl p-1 mb-6 overflow-x-auto">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${
              tab === id ? 'bg-brand-600 text-white' : 'text-slate-400 hover:text-white hover:bg-slate-800'
            }`}
          >
            <Icon className="w-3.5 h-3.5" />
            {label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {tab === 'overview' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Summary */}
          <div className="lg:col-span-2 space-y-4">
            {summary && (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">AI Summary</h3>
                <p className="text-sm text-slate-300 leading-relaxed">{summary}</p>
              </div>
            )}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Profile</h3>
              <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm">
                {[
                  ['Age', client.age],
                  ['Family Size', client.family_size],
                  ['Children', client.has_children],
                  ['Veteran', client.veteran_status],
                  ['Disability', client.disability_status],
                  ['Monthly Income', client.monthly_income ? `$${client.monthly_income}` : null],
                  ['Homelessness Duration', client.length_of_homelessness],
                  ['Has ID', client.has_id],
                ].filter(([, v]) => v != null).map(([label, value]) => (
                  <div key={label as string} className="flex justify-between border-b border-slate-800 pb-1">
                    <dt className="text-slate-400">{label}</dt>
                    <dd className="text-white font-medium capitalize">{String(value)}</dd>
                  </div>
                ))}
              </dl>
            </div>

            {client.current_situation && (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Current Situation</h3>
                <p className="text-sm text-slate-300">{client.current_situation}</p>
              </div>
            )}
          </div>

          {/* Right panel */}
          <div className="space-y-4">
            {/* Emotion */}
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5" /> Voice Emotion
              </h3>
              <EmotionMeter emotion={client.emotion_summary} />
            </div>

            {/* Eligibility snapshot */}
            {client.eligibility_scores && (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3 flex items-center gap-1.5">
                  <Target className="w-3.5 h-3.5" /> Eligibility Snapshot
                </h3>
                <div className="space-y-2">
                  {Object.entries(client.eligibility_scores).slice(0, 5).map(([id, result]: any) => (
                    <div key={id} className="flex items-center justify-between">
                      <span className="text-xs text-slate-300 truncate flex-1">{result.program_name}</span>
                      <EligibilityBadge eligible={result.eligible} confidence={result.confidence} size="sm" />
                    </div>
                  ))}
                </div>
                {f1Metrics?.macro_f1 != null && (
                  <div className="mt-3 pt-3 border-t border-slate-800">
                    <p className="text-xs text-slate-400">F1 Score: <span className="text-white font-mono font-semibold">{f1Metrics.macro_f1.toFixed(3)}</span></p>
                    <p className="text-xs text-slate-500">P: {f1Metrics.precision?.toFixed(3)} | R: {f1Metrics.recall?.toFixed(3)}</p>
                  </div>
                )}
              </div>
            )}

            {/* Applications */}
            {applications.length > 0 && (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">Applications</h3>
                <div className="space-y-2">
                  {applications.map(app => (
                    <div key={app.id} className="flex items-center justify-between text-xs">
                      <span className="text-slate-300 truncate">{app.program.name}</span>
                      <span className={`ml-2 font-medium ${
                        app.status === 'submitted' ? 'text-emerald-400' :
                        app.status === 'failed' ? 'text-red-400' : 'text-yellow-400'
                      }`}>{app.status}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'eligibility' && (
        <div className="space-y-4">
          {f1Metrics && f1Metrics.macro_f1 != null && (
            <div className="bg-slate-900 border border-brand-800 rounded-xl p-4">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <BarChart2 className="w-4 h-4 text-brand-400" /> F1 Score Metrics
              </h3>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-center">
                {[
                  { label: 'F1 Score', value: f1Metrics.macro_f1.toFixed(3), color: 'text-brand-400' },
                  { label: 'Precision', value: f1Metrics.precision?.toFixed(3), color: 'text-emerald-400' },
                  { label: 'Recall', value: f1Metrics.recall?.toFixed(3), color: 'text-yellow-400' },
                  { label: 'TP/FP/FN', value: `${f1Metrics.tp}/${f1Metrics.fp}/${f1Metrics.fn}`, color: 'text-slate-300' },
                ].map(({ label, value, color }) => (
                  <div key={label} className="bg-slate-800 rounded-lg p-3">
                    <p className="text-xs text-slate-400 mb-1">{label}</p>
                    <p className={`text-xl font-bold font-mono ${color}`}>{value}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {!client.eligibility_scores ? (
            <div className="text-center py-12 text-slate-500">
              <Brain className="w-8 h-8 mx-auto mb-3 opacity-50" />
              <p>No eligibility data yet. Click "Run Eligibility" to classify this client.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {Object.entries(client.eligibility_scores).map(([id, result]: any) => (
                <div key={id} className={`bg-slate-900 border rounded-xl p-4 ${result.eligible ? 'border-emerald-800' : 'border-slate-800'}`}>
                  <div className="flex items-start justify-between mb-2">
                    <h3 className="text-sm font-semibold text-white">{result.program_name}</h3>
                    <EligibilityBadge eligible={result.eligible} confidence={result.confidence} />
                  </div>
                  {result.reasons?.length > 0 && (
                    <div className="mb-2">
                      <p className="text-xs text-slate-400 mb-1">Reasons:</p>
                      <ul className="space-y-0.5">
                        {result.reasons.map((r: string, i: number) => (
                          <li key={i} className="text-xs text-slate-300 flex items-start gap-1">
                            <CheckCircle className="w-3 h-3 text-slate-500 mt-0.5 shrink-0" />{r}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {result.barriers?.length > 0 && (
                    <div className="mb-2">
                      <p className="text-xs text-slate-400 mb-1">Barriers:</p>
                      <ul className="space-y-0.5">
                        {result.barriers.map((b: string, i: number) => (
                          <li key={i} className="text-xs text-red-400/80 flex items-start gap-1">
                            <XCircle className="w-3 h-3 mt-0.5 shrink-0" />{b}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {result.recommended_actions?.length > 0 && (
                    <div>
                      <p className="text-xs text-slate-400 mb-1">Actions:</p>
                      <ul className="space-y-0.5">
                        {result.recommended_actions.map((a: string, i: number) => (
                          <li key={i} className="text-xs text-brand-400/80">• {a}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'housing' && (
        <div className="space-y-4">
          {programs.length === 0 ? (
            <div className="text-center py-12 text-slate-500">
              <Search className="w-8 h-8 mx-auto mb-3 opacity-50" />
              <p>No housing programs found yet. Click "Search Housing" to find programs.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {programs.map(p => {
                const elig = client.eligibility_scores?.[p.id] as any
                const app = applications.find(a => a.program.id === p.id)
                return (
                  <HousingCard
                    key={p.id}
                    program={p}
                    eligibility={elig}
                    onApply={() => handleApply(p.id)}
                    applying={applyingTo === p.id}
                    applied={!!app}
                    applicationStatus={app?.status}
                  />
                )
              })}
            </div>
          )}
        </div>
      )}

      {tab === 'graph' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden" style={{ height: '500px' }}>
          <ReferralGraph data={graphData} />
        </div>
      )}

      {tab === 'transcript' && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-white mb-3">Voice Call Transcript</h3>
          {callSession?.transcript ? (
            <pre className="text-xs text-slate-300 whitespace-pre-wrap font-mono leading-relaxed">
              {callSession.transcript}
            </pre>
          ) : (
            <p className="text-slate-500 text-sm">No transcript available yet. Complete a voice call to see the transcript.</p>
          )}
        </div>
      )}
    </div>
  )
}
