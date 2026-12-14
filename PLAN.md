# Implementation Plan: SortSage (Agentic Sorting Concierge)

## Project Overview

**Name**: SortSage
**Tagline**: "Ask anything about recycling. Get expert answers."
**Core**: Multi-agent AI system providing nuanced recycling advice

## Technical Stack

| Layer | Choice | Reason |
|-------|--------|--------|
| Backend | Python (FastAPI) | Fast to prototype, great AI library support |
| Agents | LangGraph | Open-source, battle-tested, easy multi-agent |
| CV Model | ONNX + MobileNet | Lightweight, inference-optimized |
| Database | SQLite + JSON | Simple, no setup, stores agent knowledge |
| Frontend | React + Vite | Fast dev server, component reuse |
| Scraping | Python requests + BeautifulSoup | Simple municipal data extraction |

## 6-Day Development Schedule

### Day 1 (Dec 14) - Agent Framework
- Set up Python virtual environment
- Install FastAPI, LangGraph, uvicorn
- Create basic agent architecture
- Test simple agent responses

### Day 2 (Dec 15) - Municipal Data Integration
- Build web scraper for municipal recycling calendars
- Store rules in SQLite with JSON for flexibility
- Test scraping accuracy (validate against known cities)

### Day 3 (Dec 16) - Computer Vision Layer
- Integrate ONNX model for material classification
- Build CV API endpoint
- Test with sample images

### Day 4 (Dec 17) - Frontend MVP
- Create React app with Vite
- Build image upload interface
- Display agent responses

### Day 5 (Dec 18) - Multi-Agent Coordination
- Implement agent selection logic
- Add knowledge base persistence
- Build feedback collection system

### Day 6 (Dec 19) - Polish & Demo Prep
- Refine UI/UX
- Create documentation
- Record demo video script

### Dec 20 - Submission
- Push to GitHub with README
- Upload demo video
- Write project description

## File Structure

```
sortsage/
├── backend/
│   ├── agents/           # LangGraph agent definitions
│   ├── scraper/          # Municipal data scrapers
│   ├── vision/           # ONNX CV model integration
│   ├── models/           # SQLite database schemas
│   ├── api/              # FastAPI endpoints
│   └── main.py           # Entry point
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── App.jsx       # Main app
│   │   └── index.jsx     # Entry point
│   ├── index.html
│   └── vite.config.js
├── data/
│   └── municipal_rules.db
├── docs/
│   └── demo_script.md
├── README.md
└── requirements.txt
```

## Success Criteria

- [ ] MVP accepts image, returns material type
- [ ] Agent provides accurate local recycling info
- [ ] System handles 3+ material types correctly
- [ ] Demo video shows clear before/after
- [ ] GitHub repo has clean README and setup instructions

## Sponsor Integration Points

1. **Agentboxd**: Demonstrate multi-agent architecture clearly
2. **Adaption**: Could train custom model on waste datasets if time permits
3. **CleanShot X**: Create clean, technical demo video showing AI in action