interface RowProps {
  label: string
  value: string
}

export function Row({ label, value }: RowProps) {
  return (
    <div className="flex items-baseline justify-between gap-4">
      <dt className="text-sm text-slate-400">{label}</dt>
      <dd className="text-sm font-medium text-slate-100">{value}</dd>
    </div>
  )
}

interface WarningBannerProps {
  text: string
}

export function WarningBanner({ text }: WarningBannerProps) {
  return (
    <p className="mt-3 rounded-md bg-amber-950/40 px-2 py-1.5 text-xs text-amber-300" role="alert">
      ⚠ {text}
    </p>
  )
}
