# SortSage Demo Video Script (2-3 minutes)

**Target:** Arbiter Hacks V1 (Rethinking Waste Track) + Syntax Hacks 2026
**Recording Tool:** CleanShot X (for sponsor prize eligibility)
**Format:** MP4, 1080p, ~2.5 minutes

---

## Scene Breakdown

### 1. Hook (0:00-0:15) — "The Problem"
**Visual:** Split screen showing confusing recycling apps vs. SortSage
**Audio:** "Every day, millions of people stand at their recycling bin, wondering: *Can I recycle this?* Current apps give wrong answers, outdated rules, or just... don't work."

**Show:**
- Quick cuts of: RecycleCoach giving wrong answer, Earth911 dead link, user confused
- Text overlay: "68% of recycling contamination comes from consumer confusion" (EPA stat)

---

### 2. Solution Reveal (0:15-0:35) — "Enter SortSage"
**Visual:** SortSage logo animation → Homepage
**Audio:** "SortSage. Ask anything about recycling. Get expert answers."

**Show:**
- Landing page with forest green design system
- Tagline prominently displayed
- "Select Your City" dropdown (SF, NYC, Seattle)

---

### 3. Feature 1: Image Analysis (0:35-1:10) — "Snap & Sort"
**Visual:** Live demo of uploading a plastic bottle photo
**Audio:** "Just snap a photo. Our YOLOv8 computer vision model identifies the material in under 500ms."

**Demo Steps:**
1. Click upload area → drag plastic bottle photo
2. Show loading state with "Analyzing..." 
3. Result appears: "Plastic (PET #1) — Accepted in San Francisco"
4. Show confidence: "CV: 79% | AI: 85%"
5. Show recycling process, common items, tip
6. Show Environmental Impact card
7. Click "Yes, accepted" feedback button

**Key Points to Highlight:**
- Real-time CV inference (ONNX Runtime, CPU)
- City-specific rules from municipal databases
- Feedback loop for continuous improvement

---

### 4. Feature 2: Natural Language Q&A (1:10-1:45) — "Ask Anything"
**Visual:** Chat interface demo
**Audio:** "Or just ask. No photo needed."

**Demo Steps:**
1. Switch to "Ask a Question" tab
2. Type: "Can I recycle pizza boxes in Seattle?"
3. Show agent chips: "organic_agent consulted"
4. Show answer with confidence
5. Toggle "Use RAG (cited answers)"
6. Ask: "What plastics does SF accept?"
7. Expand "View Sources" → show municipal document citations with similarity scores

**Key Points:**
- Multi-agent system (plastic, metal, organic agents)
- RAG with pgvector semantic search
- Cited sources from municipal documents

---

### 5. Feature 3: Recoins Economy (1:45-2:10) — "Gamified Impact"
**Visual:** Wallet, Leaderboard, Partners
**Audio:** "Every correct sort earns Recoins. Redeem at partner stores."

**Demo Steps:**
1. Show Wallet page: balance, transactions
2. Click "Earn Recoins" → simulate sorting plastic
3. Show Leaderboard with community rankings
4. Show Partners: Target, Whole Foods, Amazon, Local Cafe
5. Spend Recoins on a deal

**Key Points:**
- City multipliers (SF 1.2x, NYC 1.1x)
- Real partner discounts
- Community engagement

---

### 6. Technical Architecture (2:10-2:25) — "Built for Scale"
**Visual:** Architecture diagram animation
**Audio:** "Multi-agent FastAPI backend, React frontend, Supabase with pgvector for RAG, ONNX Runtime for edge inference."

**Show:**
- Quick diagram: Frontend → API → Agents/CV/RAG → Supabase
- Tech stack badges: Python, React, ONNX, pgvector, Supabase

---

### 7. Call to Action (2:25-2:40) — "Join Us"
**Visual:** SortSage logo + links
**Audio:** "SortSage is live at sortsage.app. Help us make recycling simple, accurate, and rewarding."

**Show:**
- GitHub repo link
- Live demo URL
- Devpost submission
- Contact info

---

## Recording Tips (CleanShot X)

1. **Setup:** 1920x1080, 60fps, system audio + mic
2. **Browser:** Chrome with dev tools closed, zoom 100%
3. **Data:** Pre-load test images, have questions ready
4. **Flow:** Record in one take, edit cuts later
5. **Editing:** Add captions, zoom on key UI elements, background music (low)
6. **Export:** MP4, H.264, <500MB for YouTube upload

---

## Backup Demo Data

**Test Images Ready:**
- `backend/tests/test_images/plastic/pet_bottle_1.jpg` (real photo, 79% confidence)
- Have metal can, glass bottle, paper cardboard ready

**Test Questions Ready:**
- "Can I recycle pizza boxes in Seattle?"
- "What plastics does SF accept?"
- "Are aluminum cans accepted in NYC?"
- "Does Seattle have composting for food scraps?"

**Wallet Demo:**
- Start with 0 balance
- Earn: plastic_1 in SF = 12 Recoins (10 × 1.2)
- Spend: Local Cafe (30 Recoins)

---

## Sponsor Prize Alignment

| Sponsor | Feature Shown | Prize |
|---------|---------------|-------|
| **Agentboxd** | Multi-agent architecture (3 specialized agents + coordinator) | Best Agent-Powered App |
| **CleanShot X** | Professional demo recording with captions/zoom | Best Demo Video |
| **Adaption** | Custom YOLOv8 model on waste datasets (documented in roadmap) | Best Use of Adaption |
| **SSOJet** | Supabase Auth + JWT + API key fallback (implemented) | Best Login/Security |

---

## Post-Recording Checklist

- [ ] Upload to YouTube (unlisted) and Vimeo
- [ ] Add video link to Devpost submission
- [ ] Add video link to GitHub README
- [ ] Verify video plays correctly on mobile
- [ ] Add captions for accessibility
- [ ] Compress to <100MB if needed