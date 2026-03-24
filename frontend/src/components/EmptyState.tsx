interface Props {
  onPromptSelect: (prompt: string) => void
  disabled: boolean
}

export default function EmptyState({ onPromptSelect, disabled }: Props) {
  return (
    <div className="flex-1 flex items-center justify-center p-8">
      <div className="text-center max-w-md space-y-6">
        <div className="text-6xl mb-2">&#128218;</div>
        <h2 className="text-xl font-semibold text-text-primary">
          Welcome to the crate
        </h2>
        <p className="text-sm text-text-secondary leading-relaxed">
          Dig through Luke's vinyl collection using natural language.
          Ask about artists, labels, decades, formats, stats — or just
          see what's in the stacks.
        </p>
        <div className="pt-2">
          <p className="text-xs text-text-muted font-mono mb-3 uppercase tracking-wider">
            Start digging
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {[
              { emoji: '🎤', text: 'Which artists show up the most?' },
              { emoji: '📊', text: 'Summarize Luke\'s taste in music' },
              { emoji: '🎁', text: 'What record should I buy Luke?' },
              { emoji: '🎲', text: 'Surprise me with something cool' },
            ].map((p) => (
              <button
                key={p.text}
                onClick={() => onPromptSelect(p.text)}
                disabled={disabled}
                className="bg-bg-card hover:bg-bg-hover border border-white/5 hover:border-accent-cyan/30 rounded-xl px-4 py-3 text-sm text-text-secondary hover:text-accent-cyan transition-all text-left disabled:opacity-50"
              >
                <span className="mr-2">{p.emoji}</span>
                {p.text}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
