const BASE = import.meta.env.VITE_API_URL || ''

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!res.ok) {
    const err = await res.text()
    throw new Error(err || `HTTP ${res.status}`)
  }
  return res.json()
}

export const api = {
  // Clients
  getClients: () => request<any[]>('/api/clients'),
  getClient: (id: string) => request<any>(`/api/clients/${id}`),
  createClient: (data: { phone_number: string; name?: string; location?: string }) =>
    request<any>('/api/clients', { method: 'POST', body: JSON.stringify(data) }),
  updateClient: (id: string, data: Record<string, unknown>) =>
    request<any>(`/api/clients/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  // Eligibility & Search
  runEligibility: (clientId: string) =>
    request<any>(`/api/clients/${clientId}/eligibility`, { method: 'POST' }),
  searchHousing: (clientId: string) =>
    request<any>(`/api/clients/${clientId}/search`, { method: 'POST' }),
  applyToProgram: (clientId: string, programId: string) =>
    request<any>(`/api/clients/${clientId}/apply/${programId}`, { method: 'POST' }),
  getClientSummary: (clientId: string) =>
    request<{ summary: string }>(`/api/clients/${clientId}/summary`),

  // Calls
  initiateCall: (clientId: string, phoneNumber: string) =>
    request<any>('/api/calls/initiate', {
      method: 'POST',
      body: JSON.stringify(null),
      headers: { 'Content-Type': 'application/json' },
    }).then(() => fetch(`/api/calls/initiate?phone_number=${encodeURIComponent(phoneNumber)}&client_id=${clientId}`, { method: 'POST' }).then(r => r.json())),

  // Housing
  getPrograms: (clientId?: string) =>
    request<any[]>(`/api/housing/programs${clientId ? `?client_id=${clientId}` : ''}`),
  getApplications: (clientId: string) =>
    request<any[]>(`/api/housing/applications/${clientId}`),

  // Graph
  getGraph: (clientId: string) =>
    request<any>(`/api/graph/${clientId}`),

  // F1 Ground Truth
  setGroundTruth: (clientId: string, labels: Record<string, boolean>) =>
    request<any>(`/api/clients/${clientId}/ground-truth`, {
      method: 'POST',
      body: JSON.stringify(labels),
    }),

  getProgramList: () => request<any[]>('/api/clients/programs/list'),
}
