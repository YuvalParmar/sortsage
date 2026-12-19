# SortSage: One-Month Sprint to Hackathon Victory & Production Readiness

**Timeline:** Dec 18, 2026 → Jan 18, 2027  
**Deadlines:** Arbiter Hacks V1 (Dec 21) • Syntax Hacks 2026 (Jan 17)  
**Goal:** Ship production-grade app, win both hackathons, establish foundation for $100M+ business

---

## 🎯 EXECUTIVE SUMMARY

SortSage has a **working MVP** with:
- ✅ YOLOv8 ONNX CV model (100% test accuracy with TTA)
- ✅ Multi-agent architecture (plastic/metal/organic/general)
- ✅ RAG pipeline with pgvector (cited answers from municipal docs)
- ✅ Wallet/Recoins economy (in-memory)
- ✅ React frontend with drag-drop upload, chat, city selection
- ✅ Scraper scheduler framework
- ✅ Docker + Render/Vercel deployment configs

**Critical gaps to close in 30 days:**
1. **Auth + persistent DB** (wallet data lost on restart)
2. **Real municipal data** (scrapers need implementation + scheduling)
3. **Mobile responsiveness & PWA** (hackathon demo requirement)
4. **Demo video + submission materials** (Arbiter: 3 days, Syntax: 30 days)
5. **Partner integrations** (mock → real API stubs for demo)
6. **Error handling, monitoring, edge cases**

---

## 📅 WEEK-BY-WEEK PLAN

### WEEK 1 (Dec 18–24): **FOUNDATION & ARBITER SUBMISSION**
*Arbiter deadline: Dec 21 (3 days)* → **Prioritize submission-ready demo**

| Day | Focus | Deliverables |
|-----|-------|--------------|
| **Day 1-2 (Dec 18-19)** | **Auth + Persistent DB** | Supabase Auth integration; wallet migrations; user sessions |
| **Day 3 (Dec 20)** | **Scraper Data Ingestion** | Run scrapers → populate Supabase; verify RAG works with real data |
| **Day 4 (Dec 21)** | **ARBITER SUBMISSION** | Public repo + demo video + Devpost submission ✅ |
| **Day 5-6 (Dec 22-23)** | **Polish & Edge Cases** | Error boundaries, loading states, empty states, offline banner |
| **Day 7 (Dec 24)** | **Syntax Hackathon Prep** | Plan Syntax-specific features; start PWA/mobile work |

**Arbiter Submission Checklist (Due Dec 21):**
- [ ] Public GitHub repo with clean README
- [ ] Working demo URL (Render + Vercel)
- [ ] 2-3 min demo video (CleanShot X for sponsor prize)
- [ ] Waste problem paragraph + impact measurement paragraph
- [ ] Devpost submission complete

---

### WEEK 2 (Dec 25–31): **GROWTH ENGINE & MOBILE**
*Syntax deadline: Jan 17 (18 days remaining)*

| Day | Focus | Deliverables |
|-----|-------|--------------|
| **Day 8-9** | **PWA + Mobile-First** | Service worker, manifest, install prompt, touch-optimized UI |
| **Day 10-11** | **Real-time Features** | WebSocket notifications, live leaderboard, streak tracking |
| **Day 12-13** | **Referral + Viral System** | Referral codes, shareable results, challenge creation |
| **Day 14** | **Partner API Stubs** | Mock partner integrations with realistic responses for demo |
| **Day 15-16** | **Advanced RAG** | LLM synthesis (Anthropic), better chunking, query expansion |
| **Day 17** | **Testing & CI** | GitHub Actions: lint, typecheck, test, build, deploy preview |

---

### WEEK 3 (Jan 1–7): **MONETIZATION & ENTERPRISE**
*Syntax deadline: 10 days*

| Day | Focus | Deliverables |
|-----|-------|--------------|
| **Day 18-19** | **Marketplace MVP** | Waste listing CRUD, buyer/seller matching, escrow flow |
| **Day 20-21** | **Enterprise Dashboard** | Org management, ESG reports, contamination analytics, API keys |
| **Day 22** | **Admin Panel** | User management, rule moderation, scraper monitoring, health checks |
| **Day 23** | **Analytics & Tracking** | PostHog/Mixpanel, funnel analysis, retention cohorts |
| **Day 24** | **Security Hardening** | Rate limiting, input sanitization, secret scanning, dependency audit |

---

### WEEK 4 (Jan 8–18): **POLISH, VIDEO, SUBMISSION**
*Syntax deadline: Jan 17*

| Day | Focus | Deliverables |
|-----|-------|--------------|
| **Day 25-26** | **Visual Polish** | Animations, micro-interactions, dark mode, accessibility audit |
| **Day 27-28** | **Load Testing** | k6 scripts, optimize slow endpoints, CDN for static assets |
| **Day 29-30** | **Final Demo Video** | Professional 2-min video showing all features end-to-end |
| **Day 31 (Jan 17)** | **SYNTAX SUBMISSION** | Devpost + video + repo + live demo ✅ |

---

## 🏗️ TECHNICAL IMPLEMENTATION DETAILS

### 1. AUTHENTICATION & DATABASE (Days 1-2)

**Backend Changes:**
```python
# backend/auth.py - NEW FILE
# - Supabase Auth integration (signup, login, password reset, OAuth)
# - JWT verification middleware (already partially in main.py)
# - Protected route decorator
# - User profile management

# backend/models/wallet.py - REFACTOR
# - Replace in-memory _wallets with Supabase tables
# - Tables: users, wallets, transactions, referral_codes
# - Row Level Security policies
# - Database migrations
```

**Database Migrations (Supabase):**
```sql
-- users table (extends Supabase auth.users)
CREATE TABLE public.profiles (
    id UUID REFERENCES auth.users PRIMARY KEY,
    username TEXT UNIQUE,
    display_name TEXT,
    avatar_url TEXT,
    city TEXT DEFAULT 'san_francisco',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- wallets with RLS
CREATE TABLE public.wallets (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users UNIQUE,
    balance NUMERIC DEFAULT 0,
    total_earned NUMERIC DEFAULT 0,
    total_spent NUMERIC DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- transactions
CREATE TABLE public.transactions (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users,
    wallet_id BIGINT REFERENCES public.wallets,
    type TEXT CHECK (type IN ('earn', 'spend', 'referral', 'bonus')),
    amount NUMERIC NOT NULL,
    material TEXT,
    city TEXT,
    deal_key TEXT,
    reference_id TEXT, -- for referrals, challenges
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- referral codes
CREATE TABLE public.referral_codes (
    code TEXT PRIMARY KEY,
    user_id UUID REFERENCES auth.users UNIQUE,
    uses_count INT DEFAULT 0,
    max_uses INT DEFAULT 50,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- RLS policies
ALTER TABLE public.wallets ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Users can view own wallet" ON public.wallets
    FOR SELECT USING (auth.uid() = user_id);
```

**Frontend Changes:**
```jsx
// frontend/src/context/AuthContext.jsx - NEW
// - Supabase client initialization
// - Auth state management (user, session)
// - Login/register/password reset flows
// - Protected routes wrapper

// frontend/src/components/Auth/ - NEW
// - LoginForm, RegisterForm, ForgotPasswordForm
// - OAuth buttons (Google, Apple)
// - Profile dropdown with wallet balance
```

---

### 2. MUNICIPAL SCRAPERS & RAG DATA (Day 3)

**Current State:** Scraper scheduler exists; scrapers in `backend/scraper/` are stubs

**Action Items:**
```python
# backend/scraper/san_francisco.py - IMPLEMENT
# - Scrape sfenvironment.org for plastic/metal/organic/glass/paper rules
# - Handle pagination, dynamic content (Playwright if needed)
# - Return structured dict matching ingest_scraped_rules format

# backend/scraper/new_york.py - IMPLEMENT
# - Scrape nyc.gov recycling rules
# - DSNY API if available

# backend/scraper/seattle.py - IMPLEMENT
# - Scrape seattle.gov/utilities

# Run ingestion:
# python -m backend.rag.ingest  # or via scheduler callback
```

**Verification:**
```bash
# Test RAG with real data
curl -X POST https://api.sortsage.com/rag/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Can I recycle pizza boxes in San Francisco?", "city": "san_francisco"}'
# Should return cited answer from municipal docs
```

---

### 3. PWA & MOBILE-FIRST (Days 8-9)

**Frontend Additions:**
```javascript
// vite.config.js - ADD PWA plugin
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: 'autoUpdate',
      manifest: {
        name: 'SortSage',
        short_name: 'SortSage',
        description: 'Ask anything about recycling. Get expert answers.',
        theme_color: '#1B4D3E',
        background_color: '#F5F8F5',
        display: 'standalone',
        icons: [...],
        shortcuts: [
          { name: 'Scan Item', url: '/', icons: [{ src: '/icons/scan.png' }] },
          { name: 'Ask Question', url: '/?tab=chat', icons: [{ src: '/icons/chat.png' }] }
        ]
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        runtimeCaching: [{
          urlPattern: /^https:\/\/api\.sortsage\.com\/.*/i,
          handler: 'NetworkFirst',
          options: {
            cacheName: 'api-cache',
            expiration: { maxEntries: 100, maxAgeSeconds: 60*60*24 },
            networkTimeoutSeconds: 10
          }
        }]
      }
    })
  ]
})

// frontend/src/components/InstallPrompt.jsx - NEW
// - Detects beforeinstallprompt event
// - Shows native install banner
// - Tracks dismissals

// frontend/src/hooks/useOffline.js - NEW
// - Online/offline detection
// - Queue failed requests for retry
// - Show offline banner
```

**Mobile Optimizations:**
- Touch targets ≥ 44×44px
- iOS safe area insets (`env(safe-area-inset-*)`)
- Pull-to-refresh on chat/history
- Camera capture attribute on file input
- Haptic feedback (Vibration API) on actions

---

### 4. REAL-TIME FEATURES (Days 10-11)

**Backend (WebSocket):**
```python
# backend/realtime.py - NEW
from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List
import json

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            self.active_connections[user_id].remove(websocket)
    
    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            for conn in self.active_connections[user_id]:
                await conn.send_json(message)
    
    async def broadcast(self, message: dict):
        for connections in self.active_connections.values():
            for conn in connections:
                await conn.send_json(message)

manager = ConnectionManager()

# In main.py:
@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_text()
            # Handle ping/pong, subscriptions
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)

# Emit events:
# - wallet.updated (balance change)
# - leaderboard.updated (rank change)
# - challenge.new (weekly challenge)
# - referral.reward (referral bonus)
```

**Frontend:**
```jsx
// frontend/src/hooks/useWebSocket.js - NEW
// - Auto-reconnect with exponential backoff
// - Event handlers for each message type
// - React context for global access

// Real-time leaderboard component
// Live wallet balance updates
// Push notifications (Web Push API)
```

---

### 5. REFERRAL & VIRAL SYSTEM (Days 12-13)

**Backend:**
```python
# backend/api/referral.py - NEW
@app.post("/referral/create")
async def create_referral_code(current_user: str = Depends(get_current_user)):
    # Generate unique code, store in DB
    # Return code + shareable link

@app.post("/referral/claim")
async def claim_referral(code: str, current_user: str = Depends(get_current_user)):
    # Validate code, check max uses
    # Award 50 Recoins to both referrer + referee
    # Track in transactions

@app.get("/referral/stats")
async def referral_stats(current_user: str = Depends(get_current_user)):
    # Return: total referrals, pending, completed, earnings
```

**Frontend:**
```jsx
// Referral dashboard with:
// - Unique referral link (copy button)
// - QR code for mobile sharing
// - Share sheet (Web Share API)
// - Referral tree visualization
// - Earnings from referrals

// Challenge system:
// - Weekly city challenges (API: /challenges/weekly)
// - Join challenge, track progress
// - Prize pool distribution
```

---

### 6. PARTNER API STUBS (Day 14)

**Backend:**
```python
# backend/api/partners.py - ENHANCE
PARTNER_INTEGRATIONS = {
    "target": {
        "api_base": "https://api.target.com/v2",  # Mock for demo
        "verify_discount": lambda code: {"valid": True, "discount": "10%"},
        "redeem": lambda user_id, code: {"success": True, "confirmation": "TG-12345"}
    },
    # ... other partners
}

@app.post("/partners/{partner_id}/verify")
async def verify_partner_deal(partner_id: str, deal_key: str, current_user: str):
    # Call partner API (mock in demo)
    # Return validation result

@app.post("/partners/{partner_id}/redeem")
async def redeem_partner_deal(partner_id: str, deal_key: str, current_user: str):
    # Spend Recoins, call partner API, return redemption code
```

**Frontend:**
- Partner deal cards with "Redeem" flow
- Redemption code display (copy + save to wallet)
- Partner branding assets

---

### 7. ADVANCED RAG WITH LLM (Days 15-16)

**Backend:**
```python
# backend/rag/llm_synthesis.py - NEW
import anthropic

async def synthesize_with_claude(question: str, chunks: list, city: str) -> dict:
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    
    context = "\n\n".join([
        f"Source: {c['source_title']}\n{c['chunk_text']}" 
        for c in chunks[:5]
    ])
    
    prompt = f"""You are SortSage, an expert recycling concierge for {city.replace('_', ' ').title()}.
Answer the user's question using ONLY the provided municipal sources.
Cite sources inline like [1], [2]. If unsure, say so.

Sources:
{context}

Question: {question}

Answer:"""
    
    response = await client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )
    
    return {
        "answer": response.content[0].text,
        "confidence": 0.85,  # Could parse from response
        "citations": extract_citations(response.content[0].text, chunks)
    }
```

**Query Enhancements:**
- Query expansion (synonyms, related terms)
- Multi-hop retrieval (follow-up queries)
- Conversation context for follow-up questions

---

### 8. MARKETPLACE MVP (Days 18-19)

**Database:**
```sql
CREATE TABLE public.listings (
    id BIGSERIAL PRIMARY KEY,
    seller_id UUID REFERENCES auth.users,
    material_type TEXT NOT NULL, -- plastic_1, metal, organic, etc.
    quantity_kg NUMERIC NOT NULL,
    price_per_kg NUMERIC NOT NULL,
    location_city TEXT,
    location_lat DECIMAL(9,6),
    location_lng DECIMAL(9,6),
    description TEXT,
    images TEXT[], -- URLs
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'pending', 'sold', 'cancelled')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE public.orders (
    id BIGSERIAL PRIMARY KEY,
    listing_id BIGINT REFERENCES public.listings,
    buyer_id UUID REFERENCES auth.users,
    seller_id UUID REFERENCES auth.users,
    quantity_kg NUMERIC NOT NULL,
    total_price NUMERIC NOT NULL,
    platform_fee NUMERIC NOT NULL, -- 10%
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'shipped', 'delivered', 'disputed', 'refunded')),
    escrow_held BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

**API Endpoints:**
```python
# Listings CRUD
POST   /marketplace/listings          # Create listing
GET    /marketplace/listings          # Search with filters
GET    /marketplace/listings/{id}     # Get details
PATCH  /marketplace/listings/{id}     # Update (seller only)
DELETE /marketplace/listings/{id}     # Cancel (seller only)

# Orders
POST   /marketplace/orders            # Create order (buyer)
GET    /marketplace/orders            # My orders (buyer/seller)
POST   /marketplace/orders/{id}/confirm    # Seller confirms
POST   /marketplace/orders/{id}/ship       # Seller marks shipped
POST   /marketplace/orders/{id}/deliver    # Buyer confirms delivery
POST   /marketplace/orders/{id}/dispute    # Open dispute
```

**Frontend:**
- Marketplace tab with search/filter
- Create listing flow (camera + details)
- Order management dashboard
- Chat between buyer/seller

---

### 9. ENTERPRISE DASHBOARD (Days 20-21)

**Features:**
```python
# backend/api/enterprise.py - NEW
# Organization management
POST   /enterprise/orgs               # Create organization
GET    /enterprise/orgs/{id}          # Org details
POST   /enterprise/orgs/{id}/members  # Invite member
DELETE /enterprise/orgs/{id}/members/{user_id}

# ESG Reports
GET    /enterprise/orgs/{id}/esg      # Generate report
GET    /enterprise/orgs/{id}/contamination  # Contamination analytics
GET    /enterprise/orgs/{id}/diversion      # Waste diversion rates

# API Keys for integration
POST   /enterprise/orgs/{id}/api-keys
GET    /enterprise/orgs/{id}/api-keys
DELETE /enterprise/orgs/{id}/api-keys/{key_id}

# Webhooks
POST   /enterprise/orgs/{id}/webhooks
GET    /enterprise/orgs/{id}/webhooks
```

**Frontend (separate route /enterprise):**
- Org dashboard with KPI cards
- Team management
- Report builder (date range, metrics, export PDF/CSV)
- API key management
- Webhook configuration

---

### 10. ADMIN PANEL (Day 22)

```python
# backend/api/admin.py - NEW (protect with admin role)
GET    /admin/stats                   # System overview
GET    /admin/users                   # User management
GET    /admin/rules                   # Municipal rules editor
GET    /admin/scrapers                # Scraper status + manual trigger
GET    /admin/rag/health              # RAG system health
POST   /admin/rag/reingest            # Trigger full re-ingestion
GET    /admin/feedback                # User feedback review
```

---

### 11. ANALYTICS & TRACKING (Day 23)

```javascript
// frontend/src/lib/analytics.js - NEW
import posthog from 'posthog-js'

posthog.init('PH_KEY', {
  api_host: 'https://app.posthog.com',
  autocapture: true,
  capture_pageview: true,
  persistence: 'localStorage'
})

// Events to track:
// - sort_completed (material, city, confidence, accepted)
// - question_asked (type: rag/agent, city, length)
// - wallet_earn (amount, material, city)
// - wallet_spend (deal, cost)
// - referral_shared (method)
// - referral_claimed
// - challenge_joined
// - marketplace_listing_created
// - marketplace_order_placed
// - auth_signup (method)
// - auth_login (method)
```

---

### 12. SECURITY HARDENING (Day 24)

**Checklist:**
- [ ] Rate limiting per user (not just IP)
- [ ] Input validation on all endpoints (Pydantic)
- [ ] SQL injection prevention (parameterized queries only)
- [ ] XSS prevention (CSP headers, sanitize outputs)
- [ ] CORS restricted to known origins
- [ ] Secrets scanning (git-secrets, trufflehog in CI)
- [ ] Dependency audit (`pip-audit`, `npm audit`)
- [ ] Security headers (helmet equivalent for FastAPI)
- [ ] Request size limits
- [ ] API key rotation strategy

---

## 🎬 DEMO VIDEO STRATEGY

### Arbiter Hacks Video (Due Dec 21) - **2-3 min**
**Script:**
1. **Hook (0:00-0:10):** "91% of Americans don't know what's recyclable in their city"
2. **Problem (0:10-0:30):** Show confusion - pizza box, plastic bag, greasy container
3. **Solution (0:30-1:30):** 
   - Upload photo → instant analysis with CV confidence
   - Ask "Can I recycle this in Seattle?" → cited RAG answer
   - Earn Recoins → redeem at Target
4. **Impact (1:30-2:00):** Leaderboard, community, CO2 saved counter
5. **Call to Action (2:00-2:30):** "SortSage - making recycling simple"

### Syntax Hacks Video (Due Jan 17) - **2-3 min**
**Additional features to show:**
- Multi-agent consultation badges
- Referral system + viral loop
- Marketplace listing creation
- Enterprise dashboard (brief)
- PWA install + offline mode
- Real-time leaderboard updates

**Recording Tips (CleanShot X):**
- 1080p/60fps, clean desktop
- Pre-recorded demo data (not live API calls)
- Voiceover recorded separately for quality
- Captions for accessibility
- Sponsor logo placement (CleanShot X, Agentboxd, Adaption)

---

## 📦 DEPLOYMENT CHECKLIST

### Render (Backend)
```yaml
# render.yaml
services:
  - type: web
    name: sortsage-api
    env: python
    buildCommand: pip install -r requirements.txt && python backend/models/download_model.py
    startCommand: python main.py
    envVars:
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_KEY
        sync: false
      - key: SUPABASE_JWT_SECRET
        sync: false
      - key: ALLOWED_ORIGINS
        value: https://sortsage.vercel.app,http://localhost:5173
      - key: ENVIRONMENT
        value: production
      - key: ANTHROPIC_API_KEY
        sync: false
      - key: ONNX_MODEL_PATH
        value: models/best.onnx
```

### Vercel (Frontend)
```json
// vercel.json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "framework": "vite",
  "rewrites": [
    { "source": "/(.*)", "destination": "/index.html" }
  ],
  "env": {
    "VITE_API_URL": "https://sortsage-api.onrender.com"
  }
}
```

### GitHub Actions CI
```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]
jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install -r backend/requirements.txt
      - run: cd backend && python -m pytest tests/ -v --cov
      - run: cd backend && python -m mypy .
  
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - run: cd frontend && npm ci
      - run: cd frontend && npm run lint
      - run: cd frontend && npm run build
      - uses: actions/upload-artifact@v4
        with: { name: frontend-dist, path: frontend/dist }

  deploy-preview:
    needs: [backend, frontend]
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with: { name: frontend-dist }
      - uses: amondnet/vercel-action@v25
        with: { vercel-token: ${{ secrets.VERCEL_TOKEN }}, vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}, vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }, working-directory: ./frontend-dist }
```

---

## 🎯 SUCCESS METRICS FOR THE MONTH

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Arbiter Submission** | ✅ Complete by Dec 21 | Devpost submitted |
| **Syntax Submission** | ✅ Complete by Jan 17 | Devpost submitted |
| **Auth Conversion** | > 40% of visitors sign up | PostHog funnel |
| **Daily Active Users** | > 100 by Jan 17 | Supabase auth + analytics |
| **Sorts per User** | > 5 in first week | Transaction count |
| **Referral Rate** | > 15% of signups | Referral claims / signups |
| **RAG Accuracy** | > 90% helpful ratings | Feedback endpoint |
| **API Latency (p95)** | < 500ms | Render metrics |
| **Mobile Lighthouse** | > 90 Performance | Lighthouse CI |
| **Test Coverage** | > 80% backend, > 60% frontend | Codecov |

---

## ⚠️ RISKS & MITIGATION

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Arbiter video not done in time | High | Critical | **Day 1-2 priority**: Record raw footage, edit Day 3 |
| Scrapers blocked by cities | Medium | High | Cache scraped data; manual entry fallback; partner with cities |
| Supabase free tier limits | Low | Medium | Monitor usage; upgrade to Pro ($25/mo) if needed |
| ONNX model too large for Render | Medium | High | Already handled: download at build time |
| Partner APIs not ready for demo | High | Medium | **Use realistic mocks** with clear "demo mode" indicators |
| Mobile Safari PWA bugs | Medium | Medium | Test on real iOS device; fallback to web app |
| Scope creep | High | Medium | **Strict weekly priorities**; defer non-critical to post-hackathon |

---

## 📋 DAILY STANDUP TEMPLATE

```
Date: YYYY-MM-DD
Week: N | Day: N
Arbiter Days Left: X | Syntax Days Left: Y

Yesterday:
- [ ] Completed: ...
- [ ] Blocked: ...

Today:
- [ ] Priority 1: ...
- [ ] Priority 2: ...
- [ ] Priority 3: ...

Blockers:
- ...

Notes:
- ...
```

---

## 🚀 POST-HACKATHON ROADMAP (Feb 2027+)

| Phase | Focus | Timeline |
|-------|-------|----------|
| **Launch** | Public beta, 1,000 users, press kit | Feb 2027 |
| **Growth** | Referral optimization, city expansions, mobile app | Mar-Apr 2027 |
| **Monetize** | Marketplace v2, enterprise pilots, partner integrations | May-Jul 2027 |
| **Scale** | Series A prep, team hiring, international | Q3-Q4 2027 |

---

## 💡 KEY INSIGHTS FOR EXECUTION

> ★ **Insight ─────────────────────────────────────**
> 1. **Arbiter deadline (Dec 21) is the forcing function** — everything in Week 1 must serve that submission. Don't build features that won't be in the demo video.
> 
> 2. **Mock strategically** — Partner APIs, enterprise features, marketplace transactions can all be realistic mocks for the hackathon. Build real integrations post-Syntax.
> 
> 3. **Auth + persistent DB is the single highest-leverage technical task** — it unlocks wallet persistence, referrals, leaderboard, and all user-facing features. Do this Day 1-2.
> 
> 4. **RAG with real municipal data > better UI** — Judges care about accuracy and citations. Run the scrapers and ingestion pipeline early (Day 3).
> 
> 5. **Video quality matters more than feature completeness** — A polished 2-min demo of 5 features beats a buggy demo of 15 features. Allocate Day 29-30 for video.
> ─────────────────────────────────────────────────