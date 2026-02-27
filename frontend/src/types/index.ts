export interface Client {
  id: string
  phone_number: string
  name: string | null
  location: string | null
  age: number | null
  family_size: number | null
  veteran_status: string | null
  disability_status: string | null
  monthly_income: number | null
  current_situation: string | null
  length_of_homelessness: string | null
  has_children: string | null
  has_id: string | null
  urgency_score: number | null
  emotion_summary: EmotionSummary | null
  eligibility_scores: Record<string, EligibilityResult> | null
  status: 'pending' | 'processing' | 'complete'
  created_at: string
  updated_at: string
}

export interface EmotionSummary {
  dominant: string
  urgency: number
  valence: number
  arousal: number
}

export interface EligibilityResult {
  eligible: boolean
  confidence: number
  reasons: string[]
  barriers: string[]
  recommended_actions: string[]
  program_name: string
}

export interface HousingProgram {
  id: string
  name: string
  organization: string | null
  description: string | null
  url: string | null
  program_type: string | null
  location: string | null
  relevancy_score: number | null
  capacity: string | null
  application_url: string | null
}

export interface Application {
  id: string
  status: string
  submitted_at: string
  yutori_job_id: string | null
  yutori_status: string | null
  program: {
    id: string
    name: string
    url: string | null
  }
}

export interface GraphNode {
  id: string
  label: string
  properties: Record<string, unknown>
}

export interface GraphLink {
  source: string
  target: string
  type: string
  properties: Record<string, unknown>
}

export interface GraphData {
  nodes: GraphNode[]
  links: GraphLink[]
}

export interface CallSession {
  id: string
  client_id: string
  status: string
  transcript: string | null
  extracted_data: Record<string, unknown>
  emotion_segments: EmotionSegment[]
  dominant_emotion: string | null
  urgency_score: number | null
  sentiment_scores: SentimentScore[]
  duration_seconds: number | null
  started_at: string
  ended_at: string | null
}

export interface EmotionSegment {
  start: number
  end: number
  emotion: string
  confidence: number
  valence: number
  arousal: number
}

export interface SentimentScore {
  turn_index: number
  text: string
  sentiment_score: number
  label: string
  urgency: number
}

export interface F1Metrics {
  macro_f1: number | null
  precision: number
  recall: number
  tp: number
  fp: number
  fn: number
  per_program: Record<string, number>
  note?: string
}
