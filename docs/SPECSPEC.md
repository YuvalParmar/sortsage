# SortSage v1.0 - Hyper-Precise Specification Document

**Last Updated**: Dec 14, 2026
**Target**: Arbiter Hacks V1 (Rethinking Waste Track), Syntax Hacks 2026

---

## 1. EXECUTIVE SUMMARY

**Name**: SortSage
**Tagline**: "Ask anything about recycling. Get expert answers."
**Category**: Waste Reduction / AI Agent Platform

**Core Value Proposition**: A **multi-agent recycling concierge** that eliminates contamination through verified, nuanced answers instead of static database lookups.

---

## 2. THE FUNDAMENTAL PROBLEM

### 2.1 User Pain Point
- **~25% of curbside recycling is contaminated** — much of it from genuine confusion
- Users receive **conflicting advice** from different apps for the same item (documented by the Chicago Recycling Coalition's RecycleCoach review, Oct 2026)
- Municipal websites change rules faster than third-party apps update
- No accountability when recycling decisions are wrong

### 2.2 Market Gap
| Existing Solution | Core Weakness |
|-------------------|---------------|
| RecycleCoach / iRecycle | Static, outdated databases (iRecycle defunct since 2019) |
| Too Good To Go / Olio | Value lottery; friction; monetization drift |
| Rubicon / RoadRunner | Enterprise-only; trust and verification issues |
| AMP Robotics / EverestLabs | $50K+/yr, MRF-only — nothing reaches consumers |

**No solution provides nuanced, agent-driven recycling advice to consumers.**

---

## 3. TECHNICAL ARCHITECTURE

### 3.1 System Overview
```
[User Request] → [Agent Selector] → [Specialized Agents] → [Synthesized Answer]
       ↓
[User Feedback] → [Continuous Learning] → [Knowledge Update]
```

### 3.2 Components

#### Backend (Python 3.11+)
```
/backend/
├── main.py                    # FastAPI entry point
├── agents/
│   ├── __init__.py
│   ├── material_selector.py   # Selects relevant agents
│   └── plastic_planner.py     # Polymer 1-7 knowledge
```

#### Frontend (React 18 + Vite)
```
/frontend/
├── index.html
├── package.json
├── vite.config.js
└── src/
    ├── App.jsx
    └── main.jsx
```

### 3.3 Dependencies
```
fastapi==0.109.0
uvicorn==0.27.0
python-multipart==0.0.6
Pillow>=10.0.0
numpy>=1.26.0
```

---

## 4. API SPECIFICATION

### 4.1 POST /analyze
**Purpose**: Analyze uploaded image and return expert sorting advice

**Request**: multipart/form-data
| Field | Type | Required | Default |
|-------|------|----------|---------|
| file | image | YES | — |
| city | string | NO | san_francisco |

**Response 200**:
```json
{
  "analysis_timestamp": "ISO8601",
  "city": "san_francisco",
  "agents_consulted": 1,
  "responses": [{
    "material": "Plastic",
    "polymer_code": "2",
    "polymer_name": "HDPE",
    "accepted_in_area": true,
    "recycling_process": "...",
    "common_items": ["milk jugs"],
    "tip": "...",
    "confidence": 0.85,
    "sources": ["Municipal website", "EPA guidelines"]
  }],
  "summary": "Plastic item analysis complete. Accepted in san_francisco",
  "impact_estimate": "Correct sorting reduces contamination by ~15-25%"
}
```

### 4.2 POST /ask
**Purpose**: Natural language question endpoint

**Request**: `{"question": "...", "city": "..."}`
**Response**: question, agents_consulted[], results[], final_answer

### 4.3 GET /cities
**Response**: `{"cities": ["san_francisco", "new_york", "seattle"]}`

---

## 5. MVP BOUNDARIES

### Must Ship (V1.0)
- [x] Image analysis endpoint
- [x] Natural language endpoint
- [x] 3 material types (plastic, metal, organic)
- [x] 3 cities supported
- [x] Confidence scoring
- [x] Clean UX

### Deferred
- [ ] Real-time municipal scraping (sample data for MVP)
- [ ] User accounts / community verification
- [ ] ONNX CV model (filename heuristics for MVP)
- [ ] Mobile app

---

## 6. JUDGING ALIGNMENT

### Arbiter Rethinking Waste
| Criterion | Weight | Position |
|-----------|--------|----------|
| Waste Problem Impact | 35% | Contamination reduction, quantified |
| Technical Execution | 25% | Multi-agent architecture |
| Feasibility | 20% | Working MVP, clear roadmap |
| Presentation | 20% | Professional video + clean UI |

### Syntax Hacks Sponsor Prizes
- **Agentboxd (Best Agent-Powered App)**: multi-agent core
- **Adaption (Best Use of Adaption)**: path to custom model training
- **CleanShot X (Best Demo Video)**: video production kit in `/video`

---

## 7. RISK MITIGATION

| Risk | Mitigation |
|------|------------|
| CV model fails | Filename heuristics work without ML |
| Scraping breaks | Hardcoded sample city data |
| Time overrun | MVP scope ships in days, not weeks |
