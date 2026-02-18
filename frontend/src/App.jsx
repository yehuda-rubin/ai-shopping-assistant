import { useState } from 'react'
import {
  Search, MessageSquare, Camera, Sparkles, Zap, Brain, ShoppingBag,
  AlertCircle, ChevronRight, Info
} from 'lucide-react'
import SearchBar from './components/SearchBar'
import ProductCard from './components/ProductCard'
import ClarifyChat from './components/ClarifyChat'
import ImageUpload from './components/ImageUpload'
import CompareModal from './components/CompareModal'
import BestValueBadge from './components/BestValueBadge'
import useStore from './store/useShoppingStore'

// ── Tabs ─────────────────────────────────────────────────────────────────────
const TABS = [
  { id: 'search', label: 'Search', labelHe: 'חיפוש', icon: Search },
  { id: 'clarify', label: 'Guided Chat', labelHe: 'שאלון', icon: MessageSquare },
  { id: 'visual', label: 'Visual Search', labelHe: 'חיפוש תמונה', icon: Camera },
]

// ── Loading skeleton ──────────────────────────────────────────────────────────
function ProductSkeleton() {
  return (
    <div className="rounded-2xl bg-surface-card border border-text-muted/10 overflow-hidden animate-pulse">
      <div className="h-44 bg-surface-elevated" />
      <div className="p-4 space-y-3">
        <div className="h-3 bg-surface-elevated rounded w-1/3" />
        <div className="h-5 bg-surface-elevated rounded w-3/4" />
        <div className="h-3 bg-surface-elevated rounded w-1/2" />
        <div className="flex gap-2">
          {[1, 2, 3].map((i) => <div key={i} className="h-5 bg-surface-elevated rounded-full w-16" />)}
        </div>
        <div className="h-px bg-surface-elevated mt-auto" />
        <div className="flex justify-between items-center pt-1">
          <div className="h-7 bg-surface-elevated rounded w-20" />
          <div className="h-8 bg-surface-elevated rounded-xl w-24" />
        </div>
      </div>
    </div>
  )
}

// ── Recommendations banner ────────────────────────────────────────────────────
function RecommendationBanner({ result }) {
  const picks = [
    { key: 'best_overall', product: result.best_overall },
    { key: 'cheapest_good', product: result.cheapest_good },
    { key: 'best_quality', product: result.best_quality },
  ].filter((p) => p.product)

  if (!picks.length) return null

  return (
    <div className="bg-surface-card border border-text-muted/15 rounded-2xl p-5 mb-6 animate-slide-up">
      <div className="flex items-center gap-2 mb-4">
        <Brain className="w-4 h-4 text-accent" />
        <h2 className="text-sm font-display font-semibold text-text-primary">AI Recommendations</h2>
        {result.query_understood && (
          <span className="ml-auto text-xs text-text-muted font-body">
            For: "<span className="text-text-secondary italic">{result.query_understood}</span>"
          </span>
        )}
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {picks.map(({ key, product }) => (
          <div
            key={key}
            className="bg-surface rounded-xl p-3 border border-text-muted/10 hover:border-text-muted/25 transition-colors"
          >
            <BestValueBadge label={key} compact />
            <p className="text-text-primary font-display font-semibold text-sm mt-2 leading-snug">
              {product.name}
            </p>
            <p className="text-accent font-mono text-lg font-bold mt-1">₪{product.price.toLocaleString()}</p>
            {product.value_reason && (
              <p className="text-text-muted text-xs mt-1.5 leading-relaxed">{product.value_reason}</p>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Intent debug panel ────────────────────────────────────────────────────────
function IntentPanel({ intent }) {
  const [open, setOpen] = useState(false)
  if (!intent) return null

  const fields = [
    { label: 'Category', value: intent.category },
    { label: 'Usage', value: intent.usage_context },
    { label: 'Budget max', value: intent.budget_max ? `₪${intent.budget_max}` : null },
    { label: 'Features', value: intent.required_features?.join(', ') || null },
    { label: 'Language', value: intent.language },
    { label: 'Confidence', value: intent.confidence ? `${Math.round(intent.confidence * 100)}%` : null },
  ].filter((f) => f.value)

  return (
    <div className="mb-4">
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-1.5 text-xs text-text-muted hover:text-text-secondary transition-colors"
      >
        <Info className="w-3 h-3" />
        NLP Extraction
        <ChevronRight className={`w-3 h-3 transition-transform ${open ? 'rotate-90' : ''}`} />
      </button>
      {open && (
        <div className="mt-2 flex flex-wrap gap-2 animate-fade-in">
          {fields.map((f) => (
            <span key={f.label} className="px-2 py-1 rounded-lg bg-surface border border-text-muted/15 text-xs font-mono">
              <span className="text-text-muted">{f.label}:</span>{' '}
              <span className="text-text-secondary">{f.value}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Main App ─────────────────────────────────────────────────────────────────
export default function App() {
  const {
    activeTab, setActiveTab,
    searchResult, isSearching, searchError,
    clarifyState, startClarifyFlow,
    query,
  } = useStore()

  return (
    <div className="min-h-screen bg-surface text-text-primary font-body">
      {/* Background noise texture */}
      <div className="fixed inset-0 opacity-[0.03] pointer-events-none"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)'/%3E%3C/svg%3E")`,
        }}
      />

      {/* Header */}
      <header className="relative border-b border-text-muted/10 bg-surface/80 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-accent to-accent-blue flex items-center justify-center shadow-lg">
              <ShoppingBag className="w-4 h-4 text-surface" />
            </div>
            <div>
              <h1 className="font-display font-bold text-text-primary text-lg leading-none">ShopAI</h1>
              <p className="text-text-muted text-xs">Find real value · מצא ערך אמיתי</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xs text-text-muted font-mono px-2 py-1 rounded-full border border-text-muted/20">
              MVP v1.0
            </span>
            <div className="flex items-center gap-1.5 text-xs text-accent">
              <span className="w-1.5 h-1.5 rounded-full bg-accent animate-pulse" />
              Local
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-10 space-y-8">
        {/* Hero */}
        <section className="text-center space-y-3">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-accent/10 border border-accent/20 text-accent text-sm font-body">
            <Sparkles className="w-4 h-4" />
            AI-powered · Hebrew & English · Best Value Engine
          </div>
          <h2 className="font-display font-extrabold text-4xl sm:text-5xl text-text-primary leading-tight">
            Find the <span className="text-transparent bg-clip-text bg-gradient-to-r from-accent to-accent-blue">best value</span>
          </h2>
          <p className="text-text-secondary text-lg max-w-xl mx-auto">
            Search in natural language. Get scored recommendations explaining exactly why each product was chosen.
          </p>
        </section>

        {/* Tabs */}
        <div className="flex justify-center gap-1 p-1 bg-surface-card rounded-xl border border-text-muted/10 max-w-md mx-auto">
          {TABS.map(({ id, label, labelHe, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex-1 flex items-center justify-center gap-2 py-2.5 px-3 rounded-lg text-sm font-display font-semibold transition-all duration-200
                ${activeTab === id
                  ? 'bg-accent text-surface shadow-md shadow-accent/30'
                  : 'text-text-secondary hover:text-text-primary'
                }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{label}</span>
              <span className="sm:hidden">{labelHe}</span>
            </button>
          ))}
        </div>

        {/* ── SEARCH TAB ─────────────────────────────────────────────────────── */}
        {activeTab === 'search' && (
          <section className="space-y-6 animate-fade-in">
            <SearchBar />

            {/* Error */}
            {searchError && (
              <div className="flex items-start gap-3 bg-accent-red/10 border border-accent-red/30 rounded-xl px-4 py-3 text-accent-red text-sm max-w-3xl mx-auto">
                <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
                {searchError}
              </div>
            )}

            {/* Loading skeletons */}
            {isSearching && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                {[1, 2, 3, 4].map((i) => <ProductSkeleton key={i} />)}
              </div>
            )}

            {/* Results */}
            {searchResult && !isSearching && (
              <div className="space-y-4">
                <IntentPanel intent={searchResult.extracted_intent} />
                <RecommendationBanner result={searchResult} />

                <div className="flex items-center justify-between">
                  <p className="text-sm text-text-secondary font-body">
                    <span className="text-text-primary font-semibold">{searchResult.total_found}</span> products found
                  </p>
                  <div className="flex items-center gap-1.5 text-xs text-text-muted">
                    <Zap className="w-3 h-3 text-accent" />
                    Scored by Best Value Engine
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                  {searchResult.products.map((p, i) => (
                    <ProductCard key={p.id} product={p} delay={i * 60} />
                  ))}
                </div>
              </div>
            )}

            {/* Empty state */}
            {!searchResult && !isSearching && !searchError && (
              <div className="text-center py-16 text-text-muted space-y-2 animate-fade-in">
                <ShoppingBag className="w-10 h-10 mx-auto mb-3 opacity-30" />
                <p className="font-body">Type a search query above to find products</p>
                <p className="text-xs">Supports Hebrew & English free text</p>
              </div>
            )}
          </section>
        )}

        {/* ── CLARIFY TAB ────────────────────────────────────────────────────── */}
        {activeTab === 'clarify' && (
          <section className="space-y-6 animate-fade-in">
            <div className="text-center max-w-lg mx-auto">
              <h3 className="font-display font-bold text-xl text-text-primary mb-2">Guided Shopping</h3>
              <p className="text-text-secondary text-sm">
                Tell me what you need in any language — I'll ask follow-up questions to narrow it down.
              </p>
            </div>

            {/* Start conversation */}
            {!clarifyState && (
              <div className="max-w-lg mx-auto">
                <div className="bg-surface-card rounded-2xl border border-text-muted/15 p-5">
                  <GuidedStartForm onStart={(q) => startClarifyFlow(q)} />
                </div>
              </div>
            )}

            <ClarifyChat />

            {/* Results from clarify */}
            {clarifyState?.search_result && (
              <div className="space-y-4 animate-slide-up">
                <IntentPanel intent={clarifyState.intent_so_far} />
                <RecommendationBanner result={clarifyState.search_result} />
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
                  {clarifyState.search_result.products?.map((p, i) => (
                    <ProductCard key={p.id} product={p} delay={i * 60} />
                  ))}
                </div>
              </div>
            )}
          </section>
        )}

        {/* ── VISUAL TAB ─────────────────────────────────────────────────────── */}
        {activeTab === 'visual' && (
          <section className="space-y-6 animate-fade-in">
            <div className="text-center max-w-lg mx-auto">
              <h3 className="font-display font-bold text-xl text-text-primary mb-2">Visual Product Search</h3>
              <p className="text-text-secondary text-sm">
                Upload a product photo — our CV pipeline identifies it and finds similar items in our catalog.
              </p>
              <span className="inline-block mt-2 px-2 py-0.5 rounded-full text-xs font-mono border border-text-muted/20 text-text-muted">
                Mock CV pipeline · CLIP-ready architecture
              </span>
            </div>
            <ImageUpload />
          </section>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-text-muted/10 py-8 text-center text-xs text-text-muted font-body mt-16">
        <p>AI Shopping Assistant · Local MVP · Backend: FastAPI + Python · Frontend: React + Vite</p>
        <p className="mt-1 font-mono opacity-60">
          Value Engine: score = 0.5×fit + 0.3×quality + 0.2×(1−price)
        </p>
      </footer>

      {/* Modals */}
      <CompareModal />
    </div>
  )
}

// ── Guided start form ─────────────────────────────────────────────────────────
function GuidedStartForm({ onStart }) {
  const [val, setVal] = useState('')

  const starters = [
    'אני צריך אוזניות לריצה',
    'I need headphones for running',
    'מחפש מחשב נייד לסטודנט',
    'Looking for a coffee machine',
  ]

  return (
    <div className="space-y-4">
      <p className="text-sm text-text-secondary font-body">Start with a phrase like:</p>
      <div className="flex flex-wrap gap-2">
        {starters.map((s) => (
          <button
            key={s}
            onClick={() => onStart(s)}
            className="text-xs px-3 py-1.5 rounded-full border border-text-muted/25 text-text-secondary hover:border-accent/50 hover:text-accent transition-all"
            dir="auto"
          >
            {s}
          </button>
        ))}
      </div>
      <div className="flex gap-2">
        <input
          value={val}
          onChange={(e) => setVal(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && val.trim()) onStart(val.trim()) }}
          placeholder="Or type your own..."
          className="flex-1 bg-surface border border-text-muted/20 rounded-xl px-4 py-2.5 text-sm text-text-primary placeholder-text-muted outline-none focus:border-accent/50 transition-colors"
          dir="auto"
        />
        <button
          onClick={() => val.trim() && onStart(val.trim())}
          disabled={!val.trim()}
          className="px-4 py-2.5 rounded-xl bg-accent text-surface font-display font-semibold text-sm disabled:opacity-40 hover:bg-accent-muted transition-colors"
        >
          Start
        </button>
      </div>
    </div>
  )
}
