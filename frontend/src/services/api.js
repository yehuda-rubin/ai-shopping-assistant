import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 20000, // 20s for live API calls
  headers: { 'Content-Type': 'application/json' },
})

export const searchProducts = async (query) => {
  const { data } = await api.post('/search/', { query })
  return data
}

export const startClarify = async (query) => {
  const { data } = await api.post('/clarify/', { query })
  return data
}

export const answerClarify = async (sessionId, field, answer) => {
  const { data } = await api.post('/clarify/', { session_id: sessionId, field, answer })
  return data
}

export const resetSession = async (sessionId) => {
  const { data } = await api.delete(`/clarify/${sessionId}`)
  return data
}

export const visualSearch = async (file) => {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post('/visual-search/', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

// Compare by product name + optional serpapi product_id
export const compareProduct = async (productName, productId = null) => {
  const params = { product_name: productName }
  if (productId) params.product_id = productId
  const { data } = await api.get('/compare/', { params })
  return data
}
