# SortSage - Agentic Sorting Concierge

**"Ask anything about recycling. Get expert answers."**

A multi-agent AI system that provides nuanced recycling advice by coordinating specialized agents for different material types (plastics, metals, organics) with real-time municipal data.

## The Problem

Existing recycling apps give **inconsistent, outdated, and conflicting** information:
- Different answers for the same item depending on camera angle
- iRecycle last updated in July 2019 (now defunct on Play Store)
- Municipal websites change rules frequently but apps don't update
- Users get confused and contaminate recycling streams

## Our Solution

SortSage uses **agentic AI** to provide nuanced, verified answers:

1. **Multi-Agent Architecture**: Each material type has a specialized agent with deep domain knowledge
2. **Municipal Data Scraping**: Real-time rules pulled from city websites
3. **Confidence Scoring**: Every answer includes confidence level and sources
4. **Community Feedback Loop**: User corrections improve the system

## Demo

<img src="docs/demo-screenshot.png" alt="SortSage demo" width="400">

## Technical Architecture

```
User Query/Image → Agent Selector → Relevant Agents → Knowledge Retrieval → Synthesis → Response
```

### Agents
- **Plastic Agent**: Polymer codes 1-7, recycling processes, common items
- **Metal Agent**: Aluminum, steel, tin - smelting processes, acceptance rules
- **Organic Agent**: Composting guidelines, methane potential, local programs

### Data Sources
- Municipal recycling websites (scraped daily)
- EPA material databases
- Industry recycling statistics
- Community feedback

## API Endpoints

```bash
# Analyze an item
POST /api/analyze
- file: image file (jpg, png)
- city: target city (default: san_francisco)

# Ask natural language question
POST /api/ask
- question: "Is this yogurt container recyclable?"
- city: target city (optional)
```

## Development

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## Hackathons

- **Arbiter Hacks V1** (Dec 21, 2026): Submitting to Rethinking Waste track
- **Syntax Hacks 2026** (Jan 17, 2027): Potential submission to Agent-Powered App category

## Sponsor Integrations

- **Agentboxd**: Multi-agent architecture demonstration
- **Adaption**: Custom model training on waste datasets (future)
- **SSOJet**: Authentication (future feature)

## Impact

Correct sorting by 1M users could reduce recycling contamination by **15-25%**, diverting millions of pounds from landfills annually.

## License

MIT - Open source for hackathon community