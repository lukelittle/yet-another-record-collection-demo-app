const PROMPTS = [
  { emoji: '🎤', text: 'Which artists show up the most?' },
  { emoji: '🏷️', text: 'What labels does Luke buy from?' },
  { emoji: '📊', text: 'Give me a stats summary' },
  { emoji: '🕰️', text: "What's the oldest record?" },
  { emoji: '🎁', text: 'What record should I buy Luke as a gift?' },
  { emoji: '🔍', text: 'Search for Grimes' },
  { emoji: '📅', text: 'What decades does Luke collect from?' },
  { emoji: '🆕', text: 'What was recently added?' },
]

interface Props {
  onSelect: (prompt: string) => void
  disabled: boolean
}

export default function StarterPrompts({ onSelect, disabled }: Props) {
  return (
    <div className="space-y-3">
      <p className="text-xs text-text-muted font-mono uppercase tracking-wider">
        Try asking...
      </p>
      <div className="flex flex-wrap gap-2">
        {PROMPTS.map((p) => (
          <button
            key={p.text}
            onClick={() => onSelect(p.text)}
            disabled={disabled}
            className="bg-bg-card hover:bg-bg-hover border border-white/5 hover:border-accent-cyan/30 rounded-lg px-3 py-2 text-xs text-text-secondary hover:text-accent-cyan transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <span className="mr-1.5">{p.emoji}</span>
            {p.text}
          </button>
        ))}
      </div>
    </div>
  )
}
