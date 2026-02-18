import { X, Loader2, ExternalLink, Truck, CheckCircle, AlertCircle, Clock } from 'lucide-react'
import useStore from '../store/useShoppingStore'

const AVAILABILITY_CONFIG = {
  in_stock: { icon: CheckCircle, color: 'text-accent', label: 'In Stock' },
  limited: { icon: AlertCircle, color: 'text-accent-warm', label: 'Limited' },
  out_of_stock: { icon: Clock, color: 'text-accent-red', label: 'Out of Stock' },
}

function OfferRow({ offer, cheapest, index }) {
  const avail = AVAILABILITY_CONFIG[offer.availability] || AVAILABILITY_CONFIG.in_stock
  const AvailIcon = avail.icon
  const isCheapest = offer.store_name === cheapest?.store_name
  const totalPrice = offer.price + offer.shipping_cost

  return (
    <tr
      className={`border-b border-text-muted/10 transition-colors hover:bg-surface-elevated
        ${isCheapest ? 'bg-accent/5' : ''}`}
    >
      {/* Rank */}
      <td className="px-4 py-3 text-center">
        <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-mono mx-auto
          ${index === 0 ? 'bg-accent/20 text-accent' : 'bg-surface text-text-muted'}`}>
          {index + 1}
        </span>
      </td>

      {/* Store */}
      <td className="px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="font-display font-semibold text-text-primary text-sm">{offer.store_name}</span>
          {isCheapest && (
            <span className="px-1.5 py-0.5 rounded-full bg-accent text-surface text-xs font-semibold">Best</span>
          )}
        </div>
      </td>

      {/* Price */}
      <td className="px-4 py-3 font-mono font-semibold text-text-primary text-right">
        ₪{offer.price.toLocaleString()}
      </td>

      {/* Shipping */}
      <td className="px-4 py-3 text-right">
        {offer.shipping_cost === 0 ? (
          <div className="flex items-center justify-end gap-1 text-accent text-sm">
            <Truck className="w-3 h-3" />
            <span>Free</span>
          </div>
        ) : (
          <span className="text-text-secondary text-sm font-mono">₪{offer.shipping_cost}</span>
        )}
      </td>

      {/* Total */}
      <td className="px-4 py-3 font-mono font-bold text-right">
        <span className={isCheapest ? 'text-accent' : 'text-text-primary'}>
          ₪{totalPrice.toLocaleString()}
        </span>
      </td>

      {/* Availability */}
      <td className="px-4 py-3">
        <div className={`flex items-center gap-1 text-sm ${avail.color}`}>
          <AvailIcon className="w-3.5 h-3.5" />
          <span>{avail.label}</span>
        </div>
      </td>

      {/* CTA */}
      <td className="px-4 py-3">
        <a
          href={offer.url}
          target="_blank"
          rel="noopener noreferrer"
          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-display font-semibold
            transition-all duration-200
            ${isCheapest
              ? 'bg-accent text-surface hover:bg-accent-muted'
              : 'border border-text-muted/25 text-text-secondary hover:border-accent/50 hover:text-accent'
            }`}
        >
          Buy <ExternalLink className="w-3 h-3" />
        </a>
      </td>
    </tr>
  )
}

export default function CompareModal() {
  const { showCompareModal, closeCompare, compareData, isComparing, compareProductName } = useStore()

  if (!showCompareModal) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      onClick={(e) => { if (e.target === e.currentTarget) closeCompare() }}
    >
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/70 backdrop-blur-sm animate-fade-in" />

      {/* Modal */}
      <div className="relative w-full max-w-3xl bg-surface-card rounded-2xl border border-text-muted/15 shadow-2xl animate-scale-in overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-text-muted/10">
          <div>
            <h2 className="text-lg font-display font-bold text-text-primary">Price Comparison</h2>
            <p className="text-xs text-text-muted mt-0.5 font-mono">
              Live SERPAPI · {compareProductName}
            </p>
          </div>
          <button
            onClick={closeCompare}
            className="p-2 rounded-xl text-text-muted hover:text-text-primary hover:bg-surface transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6">
          {isComparing && (
            <div className="flex items-center justify-center gap-3 py-12 text-text-secondary">
              <Loader2 className="w-6 h-6 animate-spin text-accent" />
              <span className="font-body">Fetching prices...</span>
            </div>
          )}

          {compareData && !isComparing && (
            <div className="space-y-4">
              {/* Price range summary */}
              <div className="grid grid-cols-3 gap-3">
                <div className="bg-surface rounded-xl p-3 text-center border border-text-muted/10">
                  <p className="text-xs text-text-muted mb-1">Lowest Total</p>
                  <p className="font-display font-bold text-accent text-xl">
                    ₪{compareData.cheapest_store?.total_price?.toLocaleString() || compareData.price_range?.min?.toLocaleString()}
                  </p>
                  <p className="text-xs text-text-secondary">{compareData.cheapest_store?.store_name}</p>
                </div>
                <div className="bg-surface rounded-xl p-3 text-center border border-text-muted/10">
                  <p className="text-xs text-text-muted mb-1">Price Range</p>
                  <p className="font-display font-bold text-text-primary text-xl">
                    ₪{compareData.price_range?.min} – ₪{compareData.price_range?.max}
                  </p>
                  <p className="text-xs text-text-secondary">across {compareData.offers?.length} stores</p>
                </div>
                <div className="bg-surface rounded-xl p-3 text-center border border-text-muted/10">
                  <p className="text-xs text-text-muted mb-1">Data Source</p>
                  <p className="font-display font-bold text-text-primary text-xl capitalize">{compareData.data_source}</p>
                  <p className="text-xs text-text-secondary">SERPAPI-ready schema</p>
                </div>
              </div>

              {/* Offers table */}
              <div className="rounded-xl overflow-hidden border border-text-muted/10">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-surface text-text-muted text-xs uppercase tracking-wider font-body">
                      <th className="px-4 py-3 text-center">#</th>
                      <th className="px-4 py-3 text-left">Store</th>
                      <th className="px-4 py-3 text-right">Price</th>
                      <th className="px-4 py-3 text-right">Shipping</th>
                      <th className="px-4 py-3 text-right">Total</th>
                      <th className="px-4 py-3 text-left">Stock</th>
                      <th className="px-4 py-3"></th>
                    </tr>
                  </thead>
                  <tbody>
                    {compareData.offers?.map((offer, i) => (
                      <OfferRow
                        key={offer.store_name}
                        offer={offer}
                        cheapest={compareData.cheapest_store}
                        index={i}
                      />
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
