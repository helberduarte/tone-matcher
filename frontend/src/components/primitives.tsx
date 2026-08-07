interface RowProps {
  label: string
  value: string
}

export function Row({ label, value }: RowProps) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-border-subtle/60 py-1.5 last:border-b-0">
      <dt className="font-mono text-[11px] tracking-wider text-slate-500 uppercase">{label}</dt>
      <dd className="text-sm font-medium text-slate-100">{value}</dd>
    </div>
  )
}

interface WarningBannerProps {
  text: string
}

export function WarningBanner({ text }: WarningBannerProps) {
  return (
    <p
      className="mt-3 flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-300"
      role="alert"
    >
      <span aria-hidden="true">⚠</span>
      <span>{text}</span>
    </p>
  )
}
