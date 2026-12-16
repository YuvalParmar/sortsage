# Fix Vite Proxy / Direct API Calls Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the Vite development proxy configuration or implement direct API calls from the frontend to the backend, ensuring reliable communication in both development and production.

**Architecture:** Two-path solution: (1) Fix Vite proxy for local development with proper rewrite rules, (2) Implement environment-aware API client that uses relative paths in production (same-origin) and proxied paths in development.

**Tech Stack:** Vite, React, Fetch API, environment variables

**Spec:** This plan implements the third priority task: "fix vite proxy or use direct API calls from frontend"

## Global Constraints

- Backend runs on `http://localhost:8000` (FastAPI)
- Frontend runs on `http://localhost:5173` (Vite dev server)
- Production: Both served from same origin (backend serves frontend static files) or separate domains with CORS
- Current proxy config: `/api` → `http://localhost:8000` with rewrite stripping `/api`
- Backend endpoints: `/analyze`, `/ask`, `/feedback`, `/cities`, `/health`, `/wallet/*`, `/leaderboard`, `/partners`

## Review Focus

| Input Condition | Expected Behavior |
|-----------------|-------------------|
| Development (npm run dev) | Frontend calls `/api/analyze` → proxied to `http://localhost:8000/analyze` |
| Production (built) | Frontend calls `/api/analyze` → served by backend at same origin |
| Network error / backend down | Graceful error handling with user-friendly message |
| CORS preflight | Handled correctly in both dev and prod |
| Large file upload (10MB) | Works through proxy without timeout |

---

### Task 1: Diagnose Current Proxy Issues

**Files:**
- Read: `frontend/vite.config.js`
- Read: `backend/main.py` (CORS config)
- Test: Manual verification of proxy behavior

**Interfaces:**
- Consumes: Current config files
- Produces: List of identified issues

- [ ] **Step 1: Test current proxy behavior**

```bash
# Terminal 1: Start backend
cd backend && python main.py

# Terminal 2: Start frontend
cd frontend && npm run dev

# Terminal 3: Test proxy
curl -X POST http://localhost:5173/api/health
# Should return backend health response
```

- [ ] **Step 2: Test file upload through proxy**

```bash
# Create test image
convert -size 640x480 xc:blue /tmp/test.jpg

# Upload via proxy
curl -X POST -F "file=@/tmp/test.jpg" -F "city=san_francisco" http://localhost:5173/api/analyze
```

- [ ] **Step 3: Identify issues**

Common issues to check:
- Proxy rewrite stripping `/api` correctly?
- Large file upload timeout (Vite default 30s)?
- WebSocket/HMR interference?
- CORS headers passed through?

- [ ] **Step 4: Document findings**

Create: `docs/proxy_diagnosis.md` with issues found

- [ ] **Step 5: Commit diagnosis**

```bash
git add docs/proxy_diagnosis.md
git commit -m "diagnose: document vite proxy issues"
```

---

### Task 2: Fix Vite Proxy Configuration

**Files:**
- Modify: `frontend/vite.config.js`

**Interfaces:**
- Consumes: Current proxy config
- Produces: Fixed proxy config with proper timeouts and rewrite rules

- [ ] **Step 1: Write test for proxy config**

```javascript
// frontend/vite.config.test.js (or just verify manually)
import { defineConfig } from 'vite'

const config = defineConfig({
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
        configure: (proxy, _options) => {
          proxy.on('error', (err, _req, _res) => {
            console.log('Proxy error:', err)
          })
          proxy.on('proxyReq', (proxyReq, req, _res) => {
            console.log('Proxying:', req.method, req.url)
          })
        }
      }
    }
  }
})
```

- [ ] **Step 2: Update vite.config.js with robust proxy**

```javascript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
        // Increase timeout for file uploads
        timeout: 60000,
        proxyTimeout: 60000,
        // Handle WebSocket upgrade if needed
        ws: true,
        // Log proxy activity in development
        configure: (proxy, _options) => {
          proxy.on('error', (err, _req, _res) => {
            console.error('[Vite Proxy] Error:', err.message)
          })
          proxy.on('proxyReq', (proxyReq, req, _res) => {
            if (process.env.DEBUG_PROXY) {
              console.log('[Vite Proxy] →', req.method, req.url)
            }
          })
          proxy.on('proxyRes', (proxyRes, req, _res) => {
            if (process.env.DEBUG_PROXY) {
              console.log('[Vite Proxy] ←', proxyRes.statusCode, req.url)
            }
          })
        }
      }
    }
  }
})
```

- [ ] **Step 3: Test fixed proxy**

Restart frontend dev server and test:
```bash
curl -X POST http://localhost:5173/api/health
curl -X POST -F "file=@/tmp/test.jpg" -F "city=san_francisco" http://localhost:5173/api/analyze
```

- [ ] **Step 4: Verify in browser**

Open `http://localhost:5173`, test image upload and chat features.

- [ ] **Step 5: Commit proxy fix**

```bash
git add frontend/vite.config.js
git commit -m "fix: update vite proxy with longer timeouts and debug logging"
```

---

### Task 3: Create Environment-Aware API Client

**Files:**
- Create: `frontend/src/api/client.js`
- Modify: `frontend/src/App.jsx` (use new client)

**Interfaces:**
- Consumes: `import.meta.env.VITE_API_BASE_URL` (optional)
- Produces: `apiClient` with methods: `analyze(file, city)`, `ask(question, city)`, `feedback(data)`, `getCities()`, `health()`

- [ ] **Step 1: Write failing test for API client**

```javascript
// frontend/src/api/client.test.js
import { apiClient } from './client'

describe('apiClient', () => {
  it('should construct correct URL in development', () => {
    // In dev, uses relative /api paths (proxied by Vite)
    expect(apiClient.getBaseUrl()).toBe('/api')
  })
  
  it('should handle file upload', async () => {
    const file = new File(['test'], 'test.jpg', { type: 'image/jpeg' })
    // Mock fetch
    global.fetch = jest.fn().mockResolvedValue({
      ok: true,
      json: () => Promise.resolve({ success: true })
    })
    const result = await apiClient.analyze(file, 'san_francisco')
    expect(result.success).toBe(true)
  })
})
```

Run: `npm test -- client.test.js`
Expected: FAIL (module doesn't exist)

- [ ] **Step 2: Implement API client**

```javascript
// frontend/src/api/client.js

const isDevelopment = import.meta.env.DEV
const API_BASE = import.meta.env.VITE_API_BASE_URL || (isDevelopment ? '/api' : '/api')

class ApiClient {
  getBaseUrl() {
    return API_BASE
  }
  
  async request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      },
      ...options
    }
    
    // Don't set Content-Type for FormData (browser sets it with boundary)
    if (options.body instanceof FormData) {
      delete config.headers['Content-Type']
    }
    
    try {
      const response = await fetch(url, config)
      
      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Request failed' }))
        throw new Error(error.detail || `HTTP ${response.status}`)
      }
      
      return response.json()
    } catch (error) {
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error('Cannot connect to server. Is the backend running?')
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
```

- [ ] **Step 3: Update App.jsx to use API client**

```javascript
// In App.jsx, replace direct fetch calls:
import { apiClient } from './api/client'

// handleUpload:
const data = await apiClient.analyze(file, city)

// handleAsk:
const data = await apiClient.ask(question, city)

// handleFeedbackSubmit:
await apiClient.feedback({...})
```

- [ ] **Step 4: Test in development**

```bash
npm run dev
# Test all features: upload, chat, feedback
```

- [ ] **Step 5: Test production build**

```bash
npm run build
# Serve with backend (see Task 4)
```

- [ ] **Step 6: Commit API client**

```bash
git add frontend/src/api/client.js frontend/src/App.jsx
git commit -m "feat: add environment-aware API client for reliable backend communication"
```

---

### Task 4: Configure Production Serving

**Files:**
- Modify: `backend/main.py` (add static file serving)
- Modify: `frontend/vite.config.js` (build output path)

**Interfaces:**
- Consumes: Built frontend assets
- Produces: Backend serving frontend at same origin in production

- [ ] **Step 1: Update vite.config.js build output**

```javascript
// Add to vite.config.js
import path from 'path'

export default defineConfig({
  // ... existing config
  build: {
    outDir: '../backend/static',  // Output to backend/static
    emptyOutDir: true
  },
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src')
    }
  }
})
```

- [ ] **Step 2: Add static file serving to backend**

```python
# In backend/main.py, after app creation:
from fastapi.staticfiles import StaticFiles
import os

# Serve frontend static files in production
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
```

- [ ] **Step 3: Build and test production**

```bash
cd frontend && npm run build
cd ../backend && python main.py
# Open http://localhost:8000 - should serve frontend
# Test all API endpoints work at same origin
```

- [ ] **Step 4: Verify no CORS issues in production**

Since frontend and API are same-origin, CORS not needed. Verify:
- No CORS errors in browser console
- All API calls work
- File uploads work

- [ ] **Step 5: Commit production config**

```bash
git add frontend/vite.config.js backend/main.py
git commit -m "feat: configure production serving of frontend from backend"
```

---

### Task 5: Add Request/Response Interceptors for Resilience

**Files:**
- Modify: `frontend/src/api/client.js`

**Interfaces:**
- Consumes: Existing ApiClient
- Produces: Enhanced client with retry, timeout, and auth handling

- [ ] **Step 1: Add retry logic for transient failures**

```javascript
async request(endpoint, options = {}, retryCount = 0) {
  const maxRetries = 2
  const retryDelay = 1000 // ms
  
  try {
    // ... existing request code
  } catch (error) {
    // Retry on network errors or 5xx
    const isRetryable = error instanceof TypeError || 
      (error.message && error.message.startsWith('HTTP 5'))
    
    if (isRetryable && retryCount < maxRetries) {
      await new Promise(r => setTimeout(r, retryDelay * (retryCount + 1)))
      return this.request(endpoint, options, retryCount + 1)
    }
    throw error
  }
}
```

- [ ] **Step 2: Add request timeout**

```javascript
async request(endpoint, options = {}) {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), 60000) // 60s
  
  try {
    const response = await fetch(url, {
      ...config,
      signal: controller.signal
    })
    // ...
  } finally {
    clearTimeout(timeoutId)
  }
}
```

- [ ] **Step 3: Add auth token support (for future)**

```javascript
setAuthToken(token) {
  this.authToken = token
}

request(endpoint, options = {}) {
  const headers = { ...options.headers }
  if (this.authToken) {
    headers['Authorization'] = `Bearer ${this.authToken}`
  }
  // ...
}
```

- [ ] **Step 4: Test resilience**

- Stop backend, make request → should show friendly error
- Restart backend → retry should succeed

- [ ] **Step 5: Commit resilience features**

```bash
git add frontend/src/api/client.js
git commit -m "improve: add retry, timeout, and auth support to API client"
```

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-12-15-fix-vite-proxy-direct-api.md`. Please review the plan. Which execution approach would you prefer?**

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

**For this plan I recommend Native, because the proxy fix is a config change, the API client is a straightforward refactor of existing fetch calls, and production serving is a standard pattern. The tasks are low-risk and easy to verify manually. Does the plan capture what you want, and which approach should we use?**