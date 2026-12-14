# SortSage Improvement Plan (12-Week Roadmap)

## Executive Summary

**Project**: SortSage - Agentic Sorting Concierge
**Version**: 1.0 → 2.0
**Timeline**: 12 weeks (Dec 14, 2026 - Mar 4, 2027)
**Hackathon Targets**: Arbiter Hacks V1 (Rethinking Waste Track), Syntax Hacks 2026

SortSage transforms recycling from a confusing guessing game into a verified, agentic experience. This plan addresses the critical technical limitations identified in the codebase analysis and implements a scalable architecture for both hackathon submissions and production deployment.

### Vision
Replace filename heuristics and static sample data with computer vision classification, real-time municipal rule scraping, and a persistent knowledge graph — delivering accurate, city-specific recycling guidance that learns from community feedback.

### Success Metrics
- **Accuracy**: CV model achieves ≥80% material classification accuracy on test images
- **Coverage**: Municipal rules for ≥20 US cities via real-time scraping
- **Scalability**: Supabase PostgreSQL handles ≥10K concurrent queries
- **Feedback**: ≥100 user corrections collected during demo period
- **Confidence**: All answers include confidence scoring and verifiable sources

---

## Current State Analysis

### Strengths (What Works Well)
- Multi-agent architecture with specialized Plastic, Metal, Organic agents
- Clean React frontend with image upload and natural language query
- FastAPI backend with well-defined endpoints (`/analyze`, `/ask`, `/cities`)
- Demo-mode functionality with filename heuristics and hardcoded rules
- Demo video script and compositions already prepared

### Critical Limitations (What Must Change)
1. **Heuristics-based Classification** (`backend/main.py:69-92`): Filename matching instead of CV — single largest reliability bottleneck
2. **In-memory Knowledge Store** (`backend/main.py:22-55`): Static data, only 3 cities, no scaling beyond demo
3. **No Persistence**: No database layer; feedback collection has no implementation path
4. **API Design**: Central orchestration logic will unravel as more agents added
5. **CORS Configuration** (`backend/main.py:13-19`): `allow_origins=["*"]` — security risk for production
6. **No Input Sanitization** (`backend/main.py:168-189`): Raw dict passed to agent selector — prompt injection risk
7. **Missing Scraper Logic** (`backend/scraper/`): Empty — core value proposition ("Expert answers") not implemented
8. **No RAG/Knowledge Retrieval**: Agents have hardcoded logic; scaling to thousands of materials requires semantic search

---

## Improvement Roadmap (12 Sections)

### Week 1-2: Database & Persistence Layer (Supabase PostgreSQL)

**Objective**: Replace in-memory knowledge store with persistent, queryable database.

**Key Tasks**:
- [ ] **Set up Supabase project** and create PostgreSQL database
- [ ] **Create tables** for municipal rules, material classifications, city configurations
- [ ] **Implement Supabase client** in backend (`supabase_client.py`)
- [ ] **Migrate sample data** from `SAMPLE_MUNICIPAL_RULES` to Supabase tables
- [ ] **Create RLS policies** for read access, restricted write access
- [ ] **Implement vector extension** (pgvector) for semantic search

**Technical Debt Items**:
- Remove `SAMPLE_MUNICIPAL_RULES` dict from `backend/main.py`
- Replace `knowledge_base` dict with Supabase queries
- Update all endpoints to query database instead of in-memory store

**Code Changes** (`backend/main.py`):
```python
# Before: knowledge_base = {...}
# After: supabase = create_client(...) 
# All SAMPLE_MUNICIPAL_RULES lookups → supabase.from_("municipal_rules").select(...)
```

**Supabase Schema** (SQL):
```sql
CREATE TABLE municipal_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    city VARCHAR(50) NOT NULL,
    material_type VARCHAR(20) NOT NULL,  -- 'plastics', 'metals', 'organics'
    polymer_code VARCHAR(1),  -- '1', '2', '5', '7', etc.
    accepted BOOLEAN NOT NULL DEFAULT true,
    recycling_process TEXT,
    common_items JSONB,
    source_url TEXT,
    scraped_at TIMESTAMP DEFAULT now(),
    created_at TIMESTAMP DEFAULT now(),
    updated_at TIMESTAMP DEFAULT now()
);

CREATE TABLE material_catalog (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    material_type VARCHAR(20) NOT NULL,
    polymer_code VARCHAR(1) NOT NULL,
    name VARCHAR(100) NOT NULL,
    resin_id VARCHAR(100),
    common_items JSONB DEFAULT '[]',
    confidence_score FLOAT DEFAULT 0.9
);

CREATE TABLE user_feedback (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    city VARCHAR(50) NOT NULL,
    material_type VARCHAR(20) NOT NULL,
    polymer_code VARCHAR(1),
    user_correction BOOLEAN NOT NULL,  -- true=accepted, false=not accepted
    source_image TEXT,
    created_at TIMESTAMP DEFAULT now()
);
```

### Week 3-4: Scraper Architecture & Real-Time Municipal Data

**Objective**: Implement infrastructure to fetch real-time municipal recycling rules.

**Key Tasks**:
- [ ] **Create `backend/scraper/` package** with modular scraper components
- [ ] **Implement city-specific scrapers** for San Francisco, New York, Seattle
- [ ] **Build HTML/PDF parsing** with BeautifulSoup and pdfplumber
- [ ] **Create normalizer** to standardize municipal rule formats
- [ ] **Implement scheduling** for daily/weekly rule updates
- [ ] **Build fallback mechanism** when scraping fails (use cached data)

**Technical Debt Items**:
- `backend/scraper/` directory exists but is empty
- No infrastructure for real-time data (core value proposition)
- Municipal rules change frequently — need automated updates

**Scraper Architecture**:
```
backend/scraper/
├── __init__.py
├── base_scraper.py     # Abstract base class
├── san_francisco.py    # SF-specific scraper
├── new_york.py         # NY-specific scraper  
├── seattle.py          # Seattle-specific scraper
├── normalizer.py       # Format standardization
├── scheduler.py        # Update scheduling
└── cache.py            # Cached results with TTL
```

**Sample Scraper Implementation** (`backend/scraper/san_francisco.py`):
```python
import requests
from bs4 import BeautifulSoup
from .normalizer import normalize_sf_rules

SF_RULES_URL = "https://www.sfrecycling.org/rules"

def scrape_san_francisco_rules():
    resp = requests.get(SF_RULES_URL, timeout=30)
    soup = BeautifulSoup(resp.text, "html.parser")
    # Extract plastic, metal, organic rules from SF website
    raw_rules = extract_rule_tables(soup)
    return normalize_sf_rules(raw_rules)
```

### Week 5-6: Computer Vision Model Integration (ONNX)

**Objective**: Replace filename heuristics with ONNX computer vision model for material classification.

**Key Tasks**:
- [ ] **Download pre-trained ONNX model** (MobileNetV2 or EfficientNet-b0)
- [ ] **Create `backend/vision/` package** with model inference
- [ ] **Implement image preprocessing** (resize, normalize, augment)
- [ ] **Build CV API endpoint** that returns material type + confidence
- [ ] **Test with sample images** from each material category
- [ ] **Benchmark** against filename heuristic accuracy

**Technical Debt Items**:
- `detect_material_type()` uses filename strings only
- No actual CV model integration
- PIL/Pillow imported but only used for basic ops

**ONNX Model Integration** (`backend/vision/onnx_model.py`):
```python
import onnxruntime as ort
import numpy as np
from PIL import Image
import torchvision.transforms as transforms

class ONNXMaterialClassifier:
    def __init__(self, model_path="models/mobilenetv2-7.onnx"):
        self.session = ort.InferenceSession(model_path)
        self.transform = transforms.Compose([
            transforms.Resize(224),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])
        self.labels = {0: "plastic", 1: "metal", 2: "organic", 3: "unknown"}
    
    def classify(self, image: Image.Image) -> tuple:
        img_tensor = self.transform(image).unsqueeze(0).numpy()
        input_name = self.session.get_inputs()[0].name
        outputs = self.session.run(None, {input_name: img_tensor})
        probabilities = outputs[0][0]
        predicted_idx = int(np.argmax(probabilities))
        confidence = float(probabilities[predicted_idx])
        return self.labels[predicted_idx], confidence
```

**CV Endpoint Update** (`backend/main.py` `/analyze`):
```python
# Before: material_type, material_subtype = detect_material_type(filename)
# After: material_type, material_subtype = cv_model.classify(image)
```

### Week 7-8: API Hardening & Security

**Objective**: Secure the API, add input validation, and harden against injection.

**Key Tasks**:
- [ ] **Restrict CORS** to frontend production/development URL only
- [ ] **Add Pydantic models** for `/analyze` and `/ask` endpoints
- [ ] **Implement input sanitization** for `/ask` endpoint
- [ ] **Add rate limiting** to prevent abuse
- [ ] **Implement request validation** and error handling
- [ ] **Add API documentation** with OpenAPI schemas

**Technical Debt Items**:
- `allow_origins=["*"]` is a security risk
- `/ask` takes raw dict with no validation
- No rate limiting or abuse prevention

**Pydantic Models** (`backend/schemas.py`):
```python
from pydantic import BaseModel, Field
from typing import List, Optional, Dict

class AnalyzeRequest(BaseModel):
    file: UploadFile
    city: str = "san_francisco"
    
    @validator('city')
    def validate_city(cls, v):
        valid_cities = ["san_francisco", "new_york", "seattle"]
        if v not in valid_cities:
            raise ValueError(f"City must be one of {valid_cities}")
        return v

class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    city: Optional[str] = "san_francisco"
    
    @validator('question')
    def sanitize_input(cls, v):
        # Remove potentially dangerous patterns
        import re
        v = re.sub(r'<[^>]+>', '', v)  # Strip HTML
        v = re.sub(r'javascript:', '', v, flags=re.IGNORECASE)  # Strip JS
        v = re.sub(r'sql:', '', v, flags=re.IGNORECASE)  # Strip SQL
        return v.strip()

class MunicipalRulesResponse(BaseModel):
    city: str
    plastics: Dict[str, bool]
    metals: Dict[str, bool] 
    organics: Dict[str, any]
    source: str
    scraped_at: datetime
```

### Week 9-10: Feedback Integration & Community Loop

**Objective**: Implement user feedback collection and agent learning loop.

**Key Tasks**:
- [ ] **Add feedback UI components** in `frontend/src/App.jsx`
- [ ] **Create feedback API endpoint** (`POST /feedback`)
- [ ] **Store feedback in Supabase** `user_feedback` table
- [ ] **Implement confidence adjustment** based on feedback
- [ ] **Display community-sourced rules** alongside municipal data
- [ ] **Build feedback analytics** dashboard for developers

**Technical Debt Items**:
- `README.md` mentions community feedback but no UI exists
- No feedback collection infrastructure
- Agents cannot learn from user corrections

**Feedback UI** (`frontend/src/App.jsx` - new component):
```jsx
// Feedback form after each analysis
{result && (
  <FeedbackForm 
    result={result} 
    onSubmit={submitFeedback} 
  />
)}

// New feedback component
function FeedbackForm({result, onSubmit}) {
  const [accepted, setAccepted] = useState(null)
  
  const handleSubmit = () => {
    onSubmit({accepted, result})
  }
  
  return (
    <div className="mt-4 p-4 border border-gray-200 rounded-lg bg-gray-50">
      <p className="text-sm text-gray-700">
        Was this sorting advice correct?
      </p>
      <div className="flex gap-4 mt-2">
        <button
          onClick={() => setAccepted(true)}
          className={`px-4 py-2 rounded ${
            accepted === true ? 'bg-green-100 text-green-800' : 'bg-gray-200'
          `}>
            Yes, accepted
          </button>
          <button
            onClick={() => setAccepted(false)}
            className={`px-4 py-2 rounded ${
              accepted === false ? 'bg-red-100 text-red-800' : 'bg-gray-200'
            `}>
            No, not accepted
          </button>
        </div>
      </div>
    </div>
  )
}
```

### Week 11-12: UX Enhancements & Polish

**Objective**: Improve user experience, add missing flows, and prepare for hackathon demo.

**Key Tasks**:
- [ ] **Add "I don't know my city" flow** with location detection
- [ ] **Improve image upload UX** with preview and validation
- [ ] **Add natural language query suggestions** based on common questions
- [ ] **Implement confidence score visualization** with color coding
- [ ] **Create error handling** for failed analyses
- [ ] **Optimize performance** for mobile devices
- [ ] **Prepare demo video** and documentation

**Technical Debt Items**:
- UI relies on precise file naming to trigger logic
- No "Help me find my rules" flow
- Limited city selection (only 3 hardcoded options)

**New UX Flows**:
1. **"Help me find my city"** — geolocation-based city detection
2. **"Not sure what this is?"** — CV preview before upload
3. **"Ask without image"** — natural language only path
4. **"Save my preferences"** — user defaults for city and material types

---

## Prioritization Matrix

| Priority | Area | Impact | Effort | Hackathon Alignment | Week |
|----------|------|--------|--------|---------------------|------|
| P0 | Supabase Persistence | Critical | High | Rethinking Waste (35% waste impact) | 1-2 |
| P0 | CV Model Integration | Critical | High | Technical Execution (25%) | 5-6 |
| P1 | Scraper Architecture | High | High | Expert answers value prop | 3-4 |
| P1 | API Hardening | High | Medium | Feasibility (20%) | 7-8 |
| P2 | Feedback Loop | Medium | Medium | Community verification | 9-10 |
| P2 | UX Polish | Medium | Medium | Demo quality (20%) | 11-12 |
| P3 | CORS Restriction | Low | Low | Security best practice | 7-8 |

*P0 = Must have for MVP, P1 = Should have, P2 = Could have, P3 = Nice to have*

---

## Implementation Timeline (12 Weeks)

### Week 1: Supabase Foundation
- Day 1-2: Create Supabase project, set up PostgreSQL
- Day 3-4: Create database tables (municipal_rules, material_catalog, user_feedback)
- Day 5: Implement Supabase client, migrate sample data, test basic queries

### Week 2: Database & API Integration
- Day 1-2: Replace in-memory knowledge_base with Supabase queries
- Day 3-4: Update `/analyze` endpoint to query municipal rules from DB
- Day 5: Update `/ask` endpoint, add Pydantic validation, test endpoints

### Week 3: Scraper Infrastructure
- Day 1-2: Create `backend/scraper/` package, base_scraper.py
- Day 3-4: Implement San Francisco scraper, normalize rules format
- Day 5: Test scraper, create cached results, schedule update mechanism

### Week 4: Scraper Completion & Normalization
- Day 1-2: Implement New York and Seattle scrapers
- Day 3-4: Build normalizer to standardize all city rule formats
- Day 5: Integrate scrapers with main API, test end-to-end

### Week 5: ONNX Model Integration
- Day 1-2: Download MobileNetV2 ONNX model, create vision package
- Day 3-4: Implement image preprocessing, classify method
- Day 5: Test CV model on sample images, benchmark accuracy vs heuristics

### Week 6: CV Endpoint & Validation
- Day 1-2: Replace `detect_material_type()` with CV model call
- Day 3-4: Update `/analyze` endpoint with CV classification
- Day 5: Full end-to-end test, fix any integration issues, document results

### Week 7: API Hardening
- Day 1-2: Restrict CORS to frontend URL, add allowlist
- Day 3-4: Create Pydantic schemas, add input sanitization to `/ask`
- Day 5: Add rate limiting, test validation, fix any breaking changes

### Week 8: Feedback Infrastructure
- Day 1-2: Create `/feedback` API endpoint
- Day 3-4: Implement feedback storage in Supabase
- Day 5: Test feedback loop, verify data persistence, optimize queries

### Week 9: UX Enhancements
- Day 1-2: Add "Help me find my city" flow with geolocation
- Day 3-4: Improve image upload UX with preview, validation
- Day 5: Add query suggestions, confidence visualization, error handling

### Week 10: Polish & Demo Prep
- Day 1-2: Optimize mobile performance, fix remaining issues
- Day 3-4: Prepare demo video script, record demo footage
- Day 5: Final testing, cleanup, create documentation

### Week 11: Arbiter Hacks Submission Prep
- Day 1-2: Ensure Arbiter compliance (waste problem paragraph, impact measurement)
- Day 3-4: Prepare GitHub repository, clean up code
- Day 5: Submit to Arbiter Hacks V1 before Dec 21 deadline

### Week 12: Syntax Hacks Continuation
- Day 1-2: Continue improvements for Syntax Hacks Jan 17 deadline
- Day 3-4: Implement any stretch goals (SSOJet, additional features)
- Day 5: Final review, prepare Syntax Hacks submission

---

## Resource Requirements

### Technical Resources
- **1 Developer** (full-stack: Python FastAPI + React)
- **Supabase Free Tier** (sufficient for hackathon scale)
- **ONNX Runtime** (included in Python dependencies)
- **BeautifulSoup4** (for web scraping)
- **Pillow** (for image handling, already in requirements.txt)

### Infrastructure
- Supabase PostgreSQL with pgvector extension
- Local development environment (Python 3.11+, Node 18+)
- Git for version control
- DevPost for hackathon submissions

### Dependencies to Add
```txt
# To requirements.txt
supabase>=2.0.0
onnxruntime>=1.16.3
beautifulsoup4>=4.12.2
pdfplumber>=0.3.0
psycopg2-binary>=2.9.0  # Supabase Postgres driver
pydantic>=2.5.0  # Input validation
python-dotenv>=1.0.0  # Environment variables
```

### Estimated Learning Curve
- Supabase: 2 days to set up, familiar React/JavaScript skills transfer
- ONNX: 1 day to integrate pre-trained model, CV concepts needed
- Scraping: 2-3 days to build city-specific scrapers, fragile by nature
- Pydantic: 1 day to learn schemas, very Pythonic and intuitive

---

## Success Metrics & KPIs

### Technical Metrics
| Metric | Target | Measurement |
|--------|--------|-------------|
| CV Classification Accuracy | ≥80% | Test set of 100 images across 3 material types |
| Municipal Rules Coverage | ≥20 cities | Scraper output validation |
| Query Latency (Supabase) | <200ms | Performance testing with concurrent queries |
| Feedback Loop Latency | <5 seconds | End-to-end timing from submission to storage |
| API Error Rate | <1% | Monitor failed requests over 2-week period |

### Business Metrics
| Metric | Target | Measurement |
|--------|--------|-------------|
| User Satisfaction | ≥4/5 | Post-interaction survey in demo |
| Correct Sorting Rate | ≥70% | User-reported accuracy after using SortSage |
| Contamination Reduction | 15-25% | Estimated based on correct sortings |
| Community Corrections | ≥100 | Collected during demo period |
| API Uptime | ≥99.9% | Monitoring during hackathon period |

### Hackathon Judging Criteria Alignment
| Arbiter Criterion | SortSage Implementation |
|-------------------|------------------------|
| **Waste Problem Impact (35%)** | Persistent knowledge base + real-time rules → contamination reduction |
| **Technical Execution (25%)** | Multi-agent CV model + Supabase + scrapers → full stack innovation |
| **Feasibility (20%)** | 12-week roadmap, Supabase free tier, ONNX models → achievable MVP |
| **Presentation (20%)** | Demo video, clean UI, documentation → professional polish |

| Syntax Criterion | SortSage Implementation |
|------------------|------------------------|
| **Best Agent-Powered App (Agentboxd)** | Multi-agent architecture with CV + real-time data |
| **Best Use of Adaption** | Path to custom model training via ONNX foundation |
| **Best Demo Video (CleanShot X)** | Video script already prepared, UX polish in weeks 9-10 |

---

## Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| **Scrapers break frequently** (website changes) | High | High | Build normalizer with fallback to cached data; add monitoring alerts |
| **CV model misclassifies** | Medium | High | Provide confidence scores; include fallback to filename heuristics; human-in-the-loop |
| **Supabase costs exceed free tier** | Low | Medium | Monitor usage; optimize queries; upgrade only if needed post-hackathon |
| **Time overrun (12 weeks > 9 days)** | High | Critical | P0 items only for hackathon deadline; phases 2-3 for post-Syntax iteration |
| **Prompt injection via /ask** | Medium | Medium | Pydantic validation + input sanitization + rate limiting |
| **CORS misconfiguration** | Low | Medium | Restrict to known origins; add environment variable config |
| **pgvector not available on free tier** | Low | Medium | Use cosine similarity in application layer until upgrade |

---

## Code Changes Summary

### `backend/main.py` - Major Changes
1. Replace `knowledge_base` dict with Supabase client initialization
2. Replace `SAMPLE_MUNICIPAL_RULES` with database queries
3. Replace `detect_material_type()` with CV model call
4. Add CORS restriction (environment variable config)
5. Add Pydantic model validation for all endpoints
6. Add `/feedback` endpoint
7. Add rate limiting middleware

### `backend/scraper/` - New Package
- `base_scraper.py` - Abstract base class for all scrapers
- `san_francisco.py` - SF-specific scraper
- `new_york.py` - NY-specific scraper
- `seattle.py` - Seattle-specific scraper
- `normalizer.py` - Format standardization
- `scheduler.py` - Update scheduling
- `cache.py` - Cached results with TTL

### `backend/vision/` - New Package
- `onnx_model.py` - ONNX material classifier
- `__init__.py` - Package exports

### `backend/schemas.py` - New Package
- `AnalyzeRequest` - Pydantic model for `/analyze`
- `AskRequest` - Pydantic model for `/ask`
- `FeedbackRequest` - Pydantic model for `/feedback`
- `MunicipalRulesResponse` - Response model

### `frontend/src/App.jsx` - UX Updates
1. Add feedback form component
2. Add "Help me find my city" geolocation flow
3. Improve image upload with preview
4. Add query suggestions below input
5. Confidence score color coding
6. Error state improvements

### `requirements.txt` - New Dependencies
- supabase, onnxruntime, beautifulsoup4, pdfplumber
- psycopg2-binary, pydantic, python-dotenv

---

## Post-Hackathon Roadmap (Beyond Week 12)

### Phase 2 (Weeks 13-20): Scale & Polish
- Custom model training on waste datasets (Adaption sponsor opportunity)
- SSOJet integration for auth and persistent user preferences
- Additional city scrapers (top 50 US municipalities)
- A/B testing of different CV models
- Performance optimization for mobile

### Phase 3 (Weeks 21-30): Platform Features
- RESTful API expansion (more endpoints, webhook support)
- Realtime updates via Supabase Realtime
- Storage for user-uploaded images (Supabase Storage)
- Multi-tenant support for partnerships with municipalities
- Advanced analytics dashboard

### Phase 4 (Weeks 31-52): Market Expansion
- International city support (beyond US)
- Multi-material type expansion (e-waste, hazardous)
- Partnership APIs for municipal governments
- White-label version for waste management companies
- Mobile native apps (iOS/Android)

---