interface Props {
  recordCount: number | null
}

export default function Header({ recordCount }: Props) {
  return (
    <header className="border-b border-white/5 bg-bg-secondary/50 backdrop-blur-sm">
      <div className="max-w-4xl mx-auto px-4 py-4 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="text-2xl">&#127926;</div>
          <div>
            <h1 className="text-lg font-semibold text-text-primary tracking-tight">
              Luke's Record Collection
            </h1>
            <p className="text-xs text-text-muted font-mono">
              powered by FastMCP + Amazon Nova Lite
            </p>
          </div>
        </div>
        {recordCount !== null && (
          <div className="text-xs font-mono text-text-muted bg-bg-card px-3 py-1.5 rounded-lg border border-white/5">
            <span className="text-accent-cyan">{recordCount}</span> records loaded
          </div>
        )}
      </div>
    </header>
  )
}
