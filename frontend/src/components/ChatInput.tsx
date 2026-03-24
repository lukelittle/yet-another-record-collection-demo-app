import { useState, useRef, useEffect } from 'react'

interface Props {
  onSend: (message: string) => void
  disabled: boolean
}

export default function ChatInput({ onSend, disabled }: Props) {
  const [input, setInput] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    if (!disabled && textareaRef.current) {
      textareaRef.current.focus()
    }
  }, [disabled])

  const handleSubmit = () => {
    const trimmed = input.trim()
    if (!trimmed || disabled) return
    onSend(trimmed)
    setInput('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const handleInput = () => {
    const el = textareaRef.current
    if (el) {
      el.style.height = 'auto'
      el.style.height = Math.min(el.scrollHeight, 120) + 'px'
    }
  }

  return (
    <div className="flex items-end gap-3 p-4 bg-bg-secondary/80 backdrop-blur border-t border-white/5">
      <textarea
        ref={textareaRef}
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={handleKeyDown}
        onInput={handleInput}
        placeholder={disabled ? 'Thinking...' : 'Ask about Luke\'s records...'}
        disabled={disabled}
        rows={1}
        className="flex-1 bg-bg-card border border-white/10 rounded-xl px-4 py-3 text-sm text-text-primary placeholder-text-muted resize-none glow-focus focus:outline-none focus:border-accent-cyan/50 transition-colors disabled:opacity-50 font-sans"
      />
      <button
        onClick={handleSubmit}
        disabled={disabled || !input.trim()}
        className="bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan rounded-xl px-4 py-3 text-sm font-medium transition-all disabled:opacity-30 disabled:cursor-not-allowed active:scale-95"
      >
        {disabled ? (
          <span className="vinyl-spin inline-block">&#127926;</span>
        ) : (
          'Send'
        )}
      </button>
    </div>
  )
}
