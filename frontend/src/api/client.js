/**
 * Environment-aware API client for SortSage frontend.
 * Uses Vite proxy in development (/api → localhost:8000)
 * Uses same-origin relative paths in production (served by backend)
 */

/* global URLSearchParams */
const isDevelopment = import.meta.env.DEV
const API_BASE = import.meta.env.VITE_API_URL || (isDevelopment ? '/api' : '/api')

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

  // Referral endpoints
  async generateReferralCode() {
    return this.request('/referral/generate', {
      method: 'POST'
    })
  }

  async claimReferral(code) {
    return this.request(`/referral/claim?code=${encodeURIComponent(code)}`, {
      method: 'POST'
    })
  }

  async getReferralStats() {
    return this.request('/referral/stats')
  }

  // ============ Marketplace Endpoints ============

  // Get marketplace listings with optional filters
  async marketplaceListings(filters = {}) {
    const params = new URLSearchParams()
    if (filters.material_type) params.append('material_type', filters.material_type)
    if (filters.city) params.append('city', filters.city)
    if (filters.min_price !== undefined) params.append('min_price', filters.min_price)
    if (filters.max_price !== undefined) params.append('max_price', filters.max_price)
    if (filters.limit) params.append('limit', filters.limit)
    if (filters.offset) params.append('offset', filters.offset)

    return this.request(`/marketplace/listings?${params.toString()}`)
  }

  // Get a single listing by ID
  async marketplaceGetListing(listingId) {
    return this.request(`/marketplace/listings/${listingId}`)
  }

  // Create a new marketplace listing
  async marketplaceCreateListing(data) {
    return this.request('/marketplace/listings', {
      method: 'POST',
      body: JSON.stringify(data)
    })
  }

  // Create a new order
  async marketplaceCreateOrder(orderData) {
    return this.request('/marketplace/orders', {
      method: 'POST',
      body: JSON.stringify(orderData)
    })
  }

  // Get user's orders
  async marketplaceGetOrders() {
    return this.request('/marketplace/orders')
  }

  // ============ Enterprise Dashboard Endpoints ============

  // Get organizations (list)
  async enterpriseGetOrgs() {
    return this.request('/enterprise/orgs')
  }

  // Get single organization
  async enterpriseGetOrg(orgId) {
    return this.request(`/enterprise/orgs/${orgId}`)
  }

  // Create organization
  async enterpriseCreateOrg(data) {
    return this.request('/enterprise/orgs', {
      method: 'POST',
      body: JSON.stringify(data)
    })
  }

  // Invite member to organization
  async enterpriseInviteMember(orgId, data) {
    return this.request(`/enterprise/orgs/${orgId}/members`, {
      method: 'POST',
      body: JSON.stringify(data)
    })
  }

  // Get organization members
  async enterpriseGetMembers(orgId) {
    return this.request(`/enterprise/orgs/${orgId}/members`)
  }

  // Get ESG report
  async enterpriseGetESG(orgId, startDate, endDate) {
    const params = new URLSearchParams()
    if (startDate) params.append('start_date', startDate)
    if (endDate) params.append('end_date', endDate)
    return this.request(`/enterprise/orgs/${orgId}/esg?${params.toString()}`)
  }

  // Get contamination analytics
  async enterpriseGetContamination(orgId) {
    return this.request(`/enterprise/orgs/${orgId}/contamination`)
  }

  // Generate API key
  async enterpriseGenerateKey(orgId, data) {
    return this.request(`/enterprise/orgs/${orgId}/api-keys`, {
      method: 'POST',
      body: JSON.stringify(data)
    })
  }

  // Get API keys
  async enterpriseGetApiKeys(orgId) {
    return this.request(`/enterprise/orgs/${orgId}/api-keys`)
  }
}

export const apiClient = new ApiClient()