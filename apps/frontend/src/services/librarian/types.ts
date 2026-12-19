export type ParsedMessage = {
  type: 'reasoning' | 'answer' | 'tool_call' | 'tool_result' | 'system' | 'user'
  content?: unknown
  id?: string | null
  name?: string | null
  tool_call_id?: string | null
  status?: string | null
  index?: number | null
  message_id?: string | null
  node?: string | null
}

export type ParsedStreamEvent = {
  event_type?: 'messages' | 'updates' | 'error' | string
  messages?: ParsedMessage[]
  full_messages?: ParsedMessage[]
  is_streaming?: boolean
  error?: string
  error_type?: string
  message?: string
  token_usage?: {
    input_tokens?: number
    output_tokens?: number
    total_tokens?: number
  }
  context_window_tokens?: number
}

export type ChatTurn = {
  id: string
  question: string
  activity: ParsedMessage[]
  answer: string
  streaming: boolean
  error?: string
}

export type ChatHistoryMessage = {
  role: 'user' | 'assistant'
  content: string
}