export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  toolUsed?: boolean
  toolName?: string | null
  toolArgs?: Record<string, unknown> | null
  toolResults?: string[] | null
  model?: string | null
  timestamp: number
}

export interface ChatResponse {
  answer: string
  toolUsed: boolean
  toolName: string | null
  toolArgs: Record<string, unknown> | null
  toolResults: string[] | null
  requestId: string
  model: string | null
  error?: string
}

export interface HealthResponse {
  status: string
  records_loaded: number
  service: string
}
