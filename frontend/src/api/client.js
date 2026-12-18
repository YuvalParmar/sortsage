/**
 * Environment-aware API client for SortSage frontend.
 * Uses Vite proxy in development (/api → localhost:8000)
 * Uses same-origin relative paths in production (served by backend)
 */

const isDevelopment = import.meta.env.DEV
const API_BASE = import.meta.env.VITE_API_BASE_URL || (isDevelopment ? '/api' : '/api')

class ApiClient {
  constructor() {
    this.authToken = null
  }

  getBaseUrl() {
    return API_BASE
  }

  setAuthToken(token) {
    this.authToken = token
  }

  async request(endpoint, options = {}, retryCount = 0) {
    const maxRetries = 2
    const retryDelay = 1000 // ms

    const url = `${API_BASE}${endpoint}`
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      },
      ...options
    }

    // Add auth token if available
    if (this.authToken) {
      config.headers['Authorization'] = `Bearer ${this.authToken}`
    }

    // Don't set Content-Type for FormData (browser sets it with boundary)
    if (options.body instanceof FormData) {
      delete config.headers['Content-Type']
    }

    // Add timeout
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 30000) // 30s
    config.signal = controller.signal

    try {
      const response = await fetch(url, config)
      clearTimeout(timeoutId)

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Request failed' }))
        throw new Error(error.detail || `HTTP ${response.status}`)
      }

      return response.json()
    } catch (error) {
      clearTimeout(timeoutId)

      // Retry on network errors or 5xx
      const isRetryable = error instanceof TypeError ||
        (error.message && error.message.startsWith('HTTP 5'))

      if (isRetryable && retryCount < maxRetries) {
        await new Promise(r => setTimeout(r, retryDelay * (retryCount + 1)))
        return this.request(endpoint, options, retryCount + 1)
      }

      // User-friendly error messages
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error('Cannot connect to server. Is the backend running?', { cause: error })
      }
      throw error
    }
  }

  // Image analysis endpoint
  async analyze(file, city = 'san_francisco') {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('city', city)

    return this.request('/analyze', {
      method: 'POST',
      body: formData
    })
  }

  // Natural language question endpoint
  async ask(question, city = 'san_francisco') {
    return this.request('/ask', {
      method: 'POST',
      body: JSON.stringify({ question, city })
    })
  }

  // RAG-powered question endpoint
  async ragAsk(question, city = 'san_francisco') {
    return this.request('/rag/ask', {
      method: 'POST',
      body: JSON.stringify({ question, city })
    })
  }

  // Feedback endpoint
  async feedback(data) {
    return this.request('/feedback', {
      method: 'POST',
      body: JSON.stringify(data)
    })
  }

  // Get supported cities
  async getCities() {
    return this.request('/cities')
  }

  // Health check
  async health() {
    return this.request('/health')
  }

  // RAG health check
  async ragHealth() {
    return this.request('/rag/health')
  }

  // Wallet endpoints
  async getWallet() {
    return this.request('/wallet')
  }

  async earnRecoins(amount, material, city) {
    return this.request(`/wallet/earn?amount=${amount}&material=${material}&city=${city}`, {
      method: 'POST'
    })
  }

  async spendRecoins(dealKey) {
    return this.request(`/wallet/spend?deal_key=${dealKey}`, {
      method: 'POST'
    })
  }

  async getLeaderboard(limit = 50) {
    return this.request(`/leaderboard?limit=${limit}`)
  }

  async getPartners() {
    return this.request('/partners')
  }
}

export const apiClient = new ApiClient()