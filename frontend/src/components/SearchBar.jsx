import { useState } from 'react'
import { Search, Mic, Loader2, Sparkles } from 'lucide-react'
import useStore from '../store/useShoppingStore'

const EXAMPLE_QUERIES = [
  'אוזניות לריצה שלא נופלות עד 300 ₪',
  'running headphones waterproof under 300 ILS',
  'מחשב נייד לסטודנט עד 3500 שקל',
  'best laptop for students budget 3000',
]

export default function SearchBar() {
  const { query, setQuery, runSearch, isSearching } = useStore()
  const [focused, setFocused] = useState(false)

  const handleSubmit = (e) => {
    e.preventDefault()
    if (query.trim()) runSearch(query.trim())
  }

  return (
    <div className="w-full max-w-3xl mx-auto">
      <form onSubmit={handleSubmit} className="relative group">
        {/* Glow backdrop */}
        <div
          className={`absolute inset-0 rounded-2xl transition-all duration-500 ${
            focused ? 'opacity-100 blur-xl' : 'opacity-0 blur-2xl'
          } bg-gradient-to-r from-accent/30 via-accent-blue/20 to-accent/30 -z-10`}
        />

        <div
          className={`flex items-center gap-3 rounded-2xl border transition-all duration-300 px-5 py-4
            ${focused
              ? 'border-accent/60 bg-surface-elevated shadow-lg shadow-accent/10'
              : 'border-text-muted/30 bg-surface-card hover:border-text-muted/60'
            }`}
        >
          <Search className={`w-5 h-5 shrink-0 transition-colors ${focused ? 'text-accent' : 'text-text-secondary'}`} />

          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => setFocused(true)}
            onBlur={() => setFocused(false)}
            placeholder="חפש בעברית או באנגלית... e.g. running headphones under 300 ILS"
            className="flex-1 bg-transparent text-text-primary placeholder-text-muted font-body text-base outline-none"
            dir="auto"
          />

          {/* Voice placeholder */}
          <button
            type="button"
            title="Voice search (coming soon)"
            className="p-1.5 rounded-lg text-text-muted hover:text-text-secondary hover:bg-surface transition-colors"
          >
            <Mic className="w-4 h-4" />
          </button>

          <button
            type="submit"
            disabled={isSearching || !query.trim()}
            className="flex items-center gap-2 px-5 py-2.5 rounded-xl font-display font-semibold text-sm
              bg-accent text-surface transition-all duration-200
              hover:bg-accent-muted active:scale-95
              disabled:opacity-40 disabled:cursor-not-allowed disabled:active:scale-100"
          >
            {isSearching ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4" />
            )}
            {isSearching ? 'Searching...' : 'Search'}
          </button>
        </div>
      </form>

      {/* Example queries */}
      {!query && (
        <div className="mt-4 flex flex-wrap gap-2 justify-center animate-fade-in">
          {EXAMPLE_QUERIES.map((eq) => (
            <button
              key={eq}
              onClick={() => {
                setQuery(eq)
                runSearch(eq)
              }}
              className="text-xs px-3 py-1.5 rounded-full border border-text-muted/25 text-text-secondary
                hover:border-accent/50 hover:text-accent hover:bg-accent/5 transition-all duration-200 font-body"
              dir="auto"
            >
              {eq}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
