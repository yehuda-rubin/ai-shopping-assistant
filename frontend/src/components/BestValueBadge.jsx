const BADGE_CONFIG = {
  best_overall: {
    label: 'Best Value',
    labelHe: 'ערך מיטבי',
    color: 'bg-accent text-surface',
    ring: 'ring-2 ring-accent/50',
    icon: '⭐',
  },
  cheapest_good: {
    label: 'Best Budget',
    labelHe: 'הכי זול',
    color: 'bg-accent-warm text-surface',
    ring: 'ring-2 ring-accent-warm/50',
    icon: '💰',
  },
  best_quality: {
    label: 'Top Quality',
    labelHe: 'איכות מיטבית',
    color: 'bg-accent-blue text-surface',
    ring: 'ring-2 ring-accent-blue/50',
    icon: '🏆',
  },
}

export default function BestValueBadge({ label, compact = false }) {
  const config = BADGE_CONFIG[label]
  if (!config) return null

  if (compact) {
    return (
      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-display font-semibold ${config.color}`}>
        {config.icon} {config.label}
      </span>
    )
  }

  return (
    <div className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-display font-semibold ${config.color} shadow-md`}>
      <span>{config.icon}</span>
      <span>{config.label}</span>
      <span className="opacity-75 text-xs">· {config.labelHe}</span>
    </div>
  )
}

export { BADGE_CONFIG }
