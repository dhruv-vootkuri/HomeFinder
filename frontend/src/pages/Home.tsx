import { useState, useEffect, useCallback } from 'react'
import { Plus, RefreshCw, Search, Users, AlertTriangle, CheckCircle } from 'lucide-react'
import { Client } from '../types'
import ClientWidget from '../components/ClientWidget'
import { api } from '../api/client'

export default function Home() {
  const [clients, setClients] = useState<Client[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [showAdd, setShowAdd] = useState(false)
  const [newPhone, setNewPhone] = useState('')
  const [newName, setNewName] = useState('')
  const [newLocation, setNewLocation] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchClients = useCallback(async () => {
    setLoading(true)
    try {
      const data = await api.getClients()
      setClients(data)
    } catch (e: any) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchClients()
    const interval = setInterval(fetchClients, 10000)
    return () => clearInterval(interval)
  }, [fetchClients])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newPhone.trim()) return
    setCreating(true)
    try {
      await api.createClient({ phone_number: newPhone.trim(), name: newName.trim() || undefined, location: newLocation.trim() || undefined })
      setNewPhone('')
      setNewName('')
      setNewLocation('')
      setShowAdd(false)
      await fetchClients()
    } catch (e: any) {
      setError(e.message)
    } finally {
      setCreating(false)
    }
  }

  const filtered = clients.filter(c =>
    !search ||
    (c.name || '').toLowerCase().includes(search.toLowerCase()) ||
    c.phone_number.includes(search) ||
    (c.location || '').toLowerCase().includes(search.toLowerCase())
  )

  const urgent = clients.filter(c => (c.urgency_score || 0) >= 0.7).length
  const complete = clients.filter(c => c.status === 'complete').length
  const eligible = clients.filter(c => c.eligibility_scores && Object.values(c.eligibility_scores).some((e: any) => e.eligible)).length

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">Caseworker Dashboard</h1>
          <p className="text-sm text-slate-400 mt-0.5">HomeFinder Housing Assistance Platform</p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={fetchClients} className="p-2 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition-colors">
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
          <button
            onClick={() => setShowAdd(!showAdd)}
            className="flex items-center gap-2 bg-brand-600 hover:bg-brand-500 text-white text-sm font-medium px-4 py-2 rounded-xl transition-colors"
          >
            <Plus className="w-4 h-4" />
            Add Client
          </button>
        </div>
      </div>

      {/* Add Client Form */}
      {showAdd && (
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 mb-6">
          <h3 className="text-sm font-semibold text-white mb-3">Register New Client</h3>
          <form onSubmit={handleCreate} className="flex flex-wrap gap-3">
            <input
              value={newPhone}
              onChange={e => setNewPhone(e.target.value)}
              placeholder="Phone number (required)"
              required
              className="flex-1 min-w-48 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-brand-500"
            />
            <input
              value={newName}
              onChange={e => setNewName(e.target.value)}
              placeholder="Name (optional)"
              className="flex-1 min-w-32 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-brand-500"
            />
            <input
              value={newLocation}
              onChange={e => setNewLocation(e.target.value)}
              placeholder="City, State (optional)"
              className="flex-1 min-w-32 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-brand-500"
            />
            <button
              type="submit"
              disabled={creating}
              className="bg-brand-600 hover:bg-brand-500 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors disabled:opacity-50"
            >
              {creating ? 'Adding…' : 'Add'}
            </button>
          </form>
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
        {[
          { label: 'Total Clients', value: clients.length, icon: Users, color: 'text-brand-400' },
          { label: 'High Urgency', value: urgent, icon: AlertTriangle, color: 'text-red-400' },
          { label: 'Processed', value: complete, icon: CheckCircle, color: 'text-emerald-400' },
          { label: 'Eligible (any)', value: eligible, icon: CheckCircle, color: 'text-yellow-400' },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="flex items-center justify-between mb-1">
              <span className="text-xs text-slate-400">{label}</span>
              <Icon className={`w-4 h-4 ${color}`} />
            </div>
            <p className="text-2xl font-bold text-white">{value}</p>
          </div>
        ))}
      </div>

      {/* Search */}
      <div className="relative mb-5">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
        <input
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Search by name, phone, or location…"
          className="w-full bg-slate-900 border border-slate-800 rounded-xl pl-9 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-brand-500"
        />
      </div>

      {error && (
        <div className="bg-red-900/30 border border-red-800 rounded-lg p-3 mb-4 text-sm text-red-400">{error}</div>
      )}

      {loading && !clients.length ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="bg-slate-900 border border-slate-800 rounded-xl h-48 animate-pulse" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-16 text-slate-500">
          <Users className="w-8 h-8 mx-auto mb-3 opacity-50" />
          <p>{search ? 'No clients match your search.' : 'No clients yet. Add one to get started.'}</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {filtered
            .sort((a, b) => (b.urgency_score || 0) - (a.urgency_score || 0))
            .map(client => (
              <ClientWidget key={client.id} client={client} />
            ))}
        </div>
      )}
    </div>
  )
}
