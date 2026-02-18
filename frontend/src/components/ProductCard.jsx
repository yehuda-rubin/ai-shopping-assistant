import { useState } from 'react'
import { Star, ShoppingCart, BarChart2, ExternalLink, ChevronDown, ChevronUp } from 'lucide-react'
import BestValueBadge from './BestValueBadge'
import useStore from '../store/useShoppingStore'

const RING_MAP = {
  best_overall: 'ring-2 ring-accent/60',
  cheapest_good: 'ring-2 ring-accent-warm/60',
  best_quality: 'ring-2 ring-accent-blue/60',
}

function ScoreBar({ label, value, color = 'bg-accent' }) {
  return (
    <div className="flex items-center gap-2 text-xs">
      <span className="text-text-muted w-16 shrink-0">{label}</span>
      <div className="flex-1 h-1.5 bg-surface rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-700 ${color}`}
          style={{ width: `${Math.round(value * 100)}%` }}
        />
      </div>
      <span className="text-text-secondary font-mono w-8 text-right">{Math.round(value * 100)}%</span>
    </div>
  )
}

function StarRating({ rating }) {
  return (
    <div className="flex items-center gap-1">
      {[1, 2, 3, 4, 5].map((n) => (
        <Star
          key={n}
          className={`w-3 h-3 ${n <= Math.round(rating) ? 'fill-accent-warm text-accent-warm' : 'text-text-muted'}`}
        />
      ))}
      <span className="text-xs text-text-secondary ml-1">{rating.toFixed(1)}</span>
    </div>
  )
}

export default function ProductCard({ product, delay = 0 }) {
  const { openCompare } = useStore()
  const [showScores, setShowScores] = useState(false)
  const [imgError, setImgError] = useState(false)

  const ringClass = RING_MAP[product.value_label] || ''
  const isHighlighted = !!product.value_label

  return (
    <div
      className={`animate-slide-up rounded-2xl bg-surface-card border border-text-muted/10 overflow-hidden
        transition-all duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-black/30
        ${isHighlighted ? ringClass : 'hover:border-text-muted/30'}
        flex flex-col`}
      style={{ animationDelay: `${delay}ms` }}
    >
      {/* Image */}
      <div className="relative h-44 overflow-hidden bg-surface-elevated">
        {!imgError ? (
          <img
            src={product.image_url}
            alt={product.name}
            className="w-full h-full object-cover transition-transform duration-500 hover:scale-105"
            onError={() => setImgError(true)}
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-4xl">🛒</div>
        )}

        {/* Badge overlay */}
        {product.value_label && (
          <div className="absolute top-3 left-3">
            <BestValueBadge label={product.value_label} />
          </div>
        )}

        {/* Stock badge */}
        {!product.in_stock && (
          <div className="absolute top-3 right-3 px-2 py-0.5 rounded-full bg-accent-red text-white text-xs font-semibold">
            Out of stock
          </div>
        )}
      </div>

      {/* Content */}
      <div className="p-4 flex flex-col flex-1 gap-3">
        {/* Title row */}
        <div>
          <p className="text-xs text-text-muted font-body uppercase tracking-wider">{product.brand}</p>
          <h3 className="text-text-primary font-display font-semibold text-base leading-snug mt-0.5">
            {product.name}
          </h3>
          <StarRating rating={product.rating} />
          <p className="text-text-muted text-xs mt-0.5">{product.review_count?.toLocaleString()} reviews</p>
        </div>

        {/* Features */}
        {product.features?.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {product.features.slice(0, 4).map((f) => (
              <span
                key={f}
                className="px-2 py-0.5 rounded-full bg-surface text-text-secondary text-xs font-body border border-text-muted/15"
              >
                {f.replace(/_/g, ' ')}
              </span>
            ))}
          </div>
        )}

        {/* Value reason */}
        {product.value_reason && (
          <p className="text-xs text-text-secondary bg-surface rounded-lg p-2.5 border border-text-muted/10 leading-relaxed">
            {product.value_reason}
          </p>
        )}

        {/* Scores toggle */}
        {product.value_score != null && (
          <button
            onClick={() => setShowScores(!showScores)}
            className="flex items-center gap-1.5 text-xs text-text-muted hover:text-text-secondary transition-colors"
          >
            {showScores ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            Value breakdown
            <span className="ml-auto font-mono font-medium text-accent">
              {(product.value_score * 100).toFixed(1)}
            </span>
          </button>
        )}

        {showScores && (
          <div className="space-y-1.5 animate-fade-in">
            <ScoreBar label="Fit" value={product.fit_score || 0} color="bg-accent" />
            <ScoreBar label="Quality" value={product.quality_score || 0} color="bg-accent-blue" />
            <ScoreBar label="Price" value={1 - (product.normalized_price || 0)} color="bg-accent-warm" />
          </div>
        )}

        {/* Footer */}
        <div className="mt-auto pt-2 border-t border-text-muted/10 flex items-center justify-between">
          <div>
            <span className="text-2xl font-display font-bold text-text-primary">
              ₪{product.price.toLocaleString()}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => openCompare(product.name, product.id)}
              title="Compare prices across stores"
              className="p-2 rounded-xl border border-text-muted/20 text-text-secondary
                hover:border-accent/50 hover:text-accent hover:bg-accent/5 transition-all"
            >
              <BarChart2 className="w-4 h-4" />
            </button>

            <a
              href={product.store_url}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1.5 px-3 py-2 rounded-xl
                bg-accent/10 border border-accent/25 text-accent text-sm font-display font-semibold
                hover:bg-accent hover:text-surface transition-all duration-200"
            >
              <ShoppingCart className="w-3.5 h-3.5" />
              Buy
              <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>
      </div>
    </div>
  )
}
