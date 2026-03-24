import { useState, useRef, useEffect, useCallback } from 'react'
import Header from './components/Header'
import ChatMessage from './components/ChatMessage'
import ChatInput from './components/ChatInput'
import EmptyState from './components/EmptyState'
import StarterPrompts from './components/StarterPrompts'
import { sendChat, healthCheck } from './api'
import type { ChatMessage as ChatMessageType } from './types'

// Persist chat history in localStorage
const STORAGE_KEY = 'lukes-records-chat-history'

function loadHistory(): ChatMessageType[] {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    return stored ? JSON.parse(stored) : []
  } catch {
    return []
  }
}

function saveHistory(messages: ChatMessageType[]) {
  try {
    // Keep last 100 messages
    localStorage.setItem(STORAGE_KEY, JSON.stringify(messages.slice(-100)))
  } catch {
    // localStorage full or unavailable
  }
}

export default function App() {
  const [messages, setMessages] = useState<ChatMessageType[]>(loadHistory)
  const [loading, setLoading] = useState(false)
  const [recordCount, setRecordCount] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)
  const chatEndRef = useRef<HTMLDivElement>(null)

  // Health check on mount
  useEffect(() => {
    healthCheck()
      .then((data) => setRecordCount(data.records_loaded))
      .catch(() => setError('Backend not reachable. Is the API running?'))
  }, [])

  // Scroll to bottom on new messages
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  // Persist messages
  useEffect(() => {
    saveHistory(messages)
  }, [messages])

  const handleSend = useCallback(async (text: string) => {
    setError(null)

    const userMessage: ChatMessageType = {
      id: crypto.randomUUID(),
      role: 'user',
      content: text,
      timestamp: Date.now(),
    }

    setMessages((prev) => [...prev, userMessage])
    setLoading(true)

    try {
      const response = await sendChat(text)

      const assistantMessage: ChatMessageType = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: response.answer,
        toolUsed: response.toolUsed,
        toolName: response.toolName,
        toolArgs: response.toolArgs,
        toolResults: response.toolResults,
        model: response.model,
        timestamp: Date.now(),
      }

      setMessages((prev) => [...prev, assistantMessage])
    } catch (err) {
      const errorMessage: ChatMessageType = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: `Sorry, something went wrong. ${err instanceof Error ? err.message : 'Unknown error'}`,
        timestamp: Date.now(),
      }
      setMessages((prev) => [...prev, errorMessage])
      setError('Request failed. Check the console for details.')
    } finally {
      setLoading(false)
    }
  }, [])

  const handleClear = () => {
    setMessages([])
    localStorage.removeItem(STORAGE_KEY)
  }

  return (
    <div className="h-screen flex flex-col bg-bg-primary text-text-primary">
      <Header recordCount={recordCount} />

      {/* Error banner */}
      {error && (
        <div className="bg-accent-pink/10 border-b border-accent-pink/20 px-4 py-2 text-xs text-accent-pink font-mono text-center">
          {error}
        </div>
      )}

      {/* Chat area */}
      <div className="flex-1 overflow-y-auto chat-scroll">
        {messages.length === 0 ? (
          <EmptyState onPromptSelect={handleSend} disabled={loading} />
        ) : (
          <div className="max-w-4xl mx-auto px-4 py-6">
            {messages.map((msg) => (
              <ChatMessage key={msg.id} message={msg} />
            ))}

            {loading && (
              <div className="flex justify-start mb-4 animate-fade-in">
                <div className="bg-bg-card border border-white/5 rounded-2xl px-4 py-3">
                  <div className="flex items-center gap-2 text-sm text-text-muted">
                    <span className="vinyl-spin inline-block">&#127926;</span>
                    <span className="typing-cursor">Digging through the crates</span>
                  </div>
                </div>
              </div>
            )}

            <div ref={chatEndRef} />

            {/* Starter prompts after conversation */}
            {!loading && messages.length > 0 && messages.length < 6 && (
              <div className="mt-6 pb-2">
                <StarterPrompts onSelect={handleSend} disabled={loading} />
              </div>
            )}
          </div>
        )}
      </div>

      {/* Clear button */}
      {messages.length > 0 && (
        <div className="flex justify-center py-1">
          <button
            onClick={handleClear}
            className="text-[10px] text-text-muted hover:text-accent-pink font-mono transition-colors"
          >
            clear history
          </button>
        </div>
      )}

      <ChatInput onSend={handleSend} disabled={loading} />
    </div>
  )
}
