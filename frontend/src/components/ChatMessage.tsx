import { useState } from 'react'
import type { ChatMessage as ChatMessageType } from '../types'

interface Props {
  message: ChatMessageType
}

export default function ChatMessage({ message }: Props) {
  const [showTools, setShowTools] = useState(false)
  const isUser = message.role === 'user'

  return (
    <div className={`animate-fade-in flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}>
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-3 ${
          isUser
            ? 'bg-accent-cyan/20 text-text-primary border border-accent-cyan/30'
            : 'bg-bg-card text-text-primary border border-white/5'
        }`}
      >
        {/* Message content */}
        <div className="whitespace-pre-wrap text-sm leading-relaxed">
          {message.content}
        </div>

        {/* Tool indicator */}
        {!isUser && message.toolUsed && message.toolName && (
          <div className="mt-3 pt-2 border-t border-white/10">
            <button
              onClick={() => setShowTools(!showTools)}
              className="flex items-center gap-2 text-xs text-accent-green hover:text-accent-cyan transition-colors"
            >
              <span className="font-mono bg-accent-green/10 px-2 py-0.5 rounded">
                {message.toolName}
              </span>
              <span className="text-text-muted">
                {showTools ? 'Hide details' : 'Show details'}
              </span>
              <svg
                className={`w-3 h-3 transition-transform ${showTools ? 'rotate-180' : ''}`}
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>

            {showTools && (
              <div className="mt-2 space-y-2 animate-fade-in">
                {message.toolArgs && (
                  <div>
                    <span className="text-xs text-text-muted font-mono">args:</span>
                    <pre className="mt-1 text-xs font-mono bg-bg-primary/50 rounded p-2 overflow-x-auto text-accent-purple">
                      {JSON.stringify(message.toolArgs, null, 2)}
                    </pre>
                  </div>
                )}
                {message.toolResults && message.toolResults.length > 0 && (
                  <div>
                    <span className="text-xs text-text-muted font-mono">result:</span>
                    <pre className="mt-1 text-xs font-mono bg-bg-primary/50 rounded p-2 overflow-x-auto text-accent-orange max-h-48 overflow-y-auto chat-scroll">
                      {message.toolResults.map((r, i) => {
                        try {
                          return JSON.stringify(JSON.parse(r), null, 2)
                        } catch {
                          return r
                        }
                      }).join('\n')}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Model indicator */}
        {!isUser && message.model && (
          <div className="mt-2 text-[10px] text-text-muted font-mono">
            via {message.model}
          </div>
        )}
      </div>
    </div>
  )
}
