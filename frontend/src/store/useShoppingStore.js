import { create } from 'zustand'
import {
  searchProducts, startClarify, answerClarify, resetSession,
  visualSearch, compareProduct
} from '../services/api'

const useStore = create((set, get) => ({
  query: '',
  searchResult: null,
  isSearching: false,
  searchError: null,

  sessionId: null,
  clarifyState: null,
  isClarifying: false,

  visualResult: null,
  isVisualSearching: false,
  visualError: null,

  compareData: null,
  compareProductName: null,
  isComparing: false,
  showCompareModal: false,

  activeTab: 'search',

  setQuery: (q) => set({ query: q }),
  setActiveTab: (tab) => set({ activeTab: tab }),

  runSearch: async (query) => {
    set({ isSearching: true, searchError: null, searchResult: null })
    try {
      const result = await searchProducts(query)
      set({ searchResult: result, query })
    } catch (err) {
      const msg = err.response?.data?.detail || err.message || 'Search failed. Is the backend running?'
      set({ searchError: msg })
    } finally {
      set({ isSearching: false })
    }
  },

  startClarifyFlow: async (query) => {
    set({ isClarifying: true, clarifyState: null })
    try {
      const data = await startClarify(query)
      set({ clarifyState: data, sessionId: data.session_id })
      if (data.ready_to_search && data.search_result) {
        set({ searchResult: data.search_result, activeTab: 'search' })
      }
    } catch (err) {
      console.error('Clarify error:', err)
    } finally {
      set({ isClarifying: false })
    }
  },

  answerQuestion: async (field, answer) => {
    const { sessionId } = get()
    if (!sessionId) return
    set({ isClarifying: true })
    try {
      const data = await answerClarify(sessionId, field, answer)
      set({ clarifyState: data })
      if (data.ready_to_search && data.search_result) {
        set({ searchResult: data.search_result, activeTab: 'search' })
      }
    } catch (err) {
      console.error('Answer error:', err)
    } finally {
      set({ isClarifying: false })
    }
  },

  resetClarify: async () => {
    const { sessionId } = get()
    if (sessionId) await resetSession(sessionId).catch(() => {})
    set({ sessionId: null, clarifyState: null, isClarifying: false })
  },

  runVisualSearch: async (file) => {
    set({ isVisualSearching: true, visualError: null, visualResult: null })
    try {
      const data = await visualSearch(file)
      set({ visualResult: data })
    } catch (err) {
      set({ visualError: err.response?.data?.detail || 'Visual search failed.' })
    } finally {
      set({ isVisualSearching: false })
    }
  },

  // Compare now takes product name (for SERPAPI search)
  openCompare: async (productName, productId = null) => {
    set({ isComparing: true, showCompareModal: true, compareProductName: productName })
    try {
      const data = await compareProduct(productName, productId)
      set({ compareData: data })
    } catch (err) {
      console.error('Compare error:', err)
      set({ compareData: { error: err.response?.data?.detail || 'Compare failed' } })
    } finally {
      set({ isComparing: false })
    }
  },

  closeCompare: () => set({ showCompareModal: false, compareData: null, compareProductName: null }),
}))

export default useStore
