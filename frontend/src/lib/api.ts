import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: API_URL,
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT if present
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('talent_token')
    if (token) config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// ── Types ──────────────────────────────────────────────────────
export interface Candidate {
  id?: string
  name: string
  current_role?: string
  company?: string
  location?: string
  skills: string[]
  experience_years?: number
  sources: string[]
  profile_links: Record<string, string>
  summary?: string
  recent_activity?: string
  match_score: number
  match_reason?: string
  domain_expertise: string[]
  is_open_to_work?: boolean
}

export interface ParsedRequirements {
  job_title: string
  skills: string[]
  experience_min?: number
  experience_max?: number
  location?: string
  employment_type?: string
  remote_ok: boolean
  additional_notes?: string
}

export interface SearchResponse {
  candidates: Candidate[]
  total_found: number
  from_database: number
  from_realtime: number
  parsed_requirements: ParsedRequirements
  search_time_ms: number
}

// ── Calls ──────────────────────────────────────────────────────
export async function searchCandidates(
  query: string,
  maxResults = 20,
  includeRealtime = true,
): Promise<SearchResponse> {
  const { data } = await api.post('/api/search/', {
    query,
    max_results: maxResults,
    include_realtime: includeRealtime,
  })
  return data
}

export async function listCandidates(skip = 0, limit = 50): Promise<Candidate[]> {
  const { data } = await api.get('/api/candidates/', { params: { skip, limit } })
  return data
}

export async function getCandidateCount(): Promise<number> {
  const { data } = await api.get('/api/candidates/count')
  return data.count
}

export async function register(email: string, password: string, fullName?: string, company?: string) {
  const { data } = await api.post('/api/auth/register', { email, password, full_name: fullName, company })
  return data
}

export async function login(email: string, password: string): Promise<string> {
  const { data } = await api.post('/api/auth/login', { email, password })
  return data.access_token
}
