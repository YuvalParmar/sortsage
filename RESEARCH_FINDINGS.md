# Research Findings: SortSage Project Specification

## Hackathon Constraints (Critical Facts)

**Date**: Dec 14, 2026
**Arbiter Deadline**: Dec 21, 2026, 05:00 UTC (7 days)
**Syntax Deadline**: Jan 17, 2027 (34 days)

### Key Rule Verifications

1. **Arbiter Hacks V1** (Official rules at arbiter-hacks-v1.devpost.com/rules):
   - Students only, ages 13+, worldwide (minus sanctioned regions)
   - Teams: 1-4, solo allowed
   - One project per team, to one track only
   - **No explicit rule on pre-existing work** - development window is Oct 20 – Dec 21, 2026
   - Two tracks: General Track & "Rethinking Waste" Theme Track
   - Prizes: ~$7,800 total

2. **Syntax Hacks 2026** (Official site: syntaxhacks.org):
   - Window: Dec 14, 2026 – Jan 17, 2027
   - **Explicitly forbids pre-existing work**: "Work started before the event is not eligible"
   - Open-ended themes
   - Prizes: ~$9,420 total; sponsors: Agentboxd (best agent app), SSOJet, CleanShot, Adaption

### Dual-Submission Feasibility
- A project built Dec 14-21 could satisfy both hackathons
- Syntax requires work start on/at Dec 14
- Arbiter has no stated restriction on multi-hackathon submission
- **Recommendation**: Build for Arbiter Dec 14-21, then continue improvements for Syntax Jan 17

---

## Key Research Findings (Competitor Analysis)

### Recycling Apps - Structural Weaknesses

From RecycleCoach, iRecycle, Earth911, Scrapp, BinIt research:

1. **Inconsistent/incorrect material guidance**: Different answers for same item depending on camera angle
2. **Outdated databases**: iRecycle last update July 2019 (now defunct on Play Store)
3. **Address/location mismatches**: Can't find single-digit addresses
4. **Unaddressed error reports**: Feedback system responds quickly but corrections never made
5. **Conflicting municipal policies**: City Dept gives contradictory answers

### B2B Waste Platforms - Structural Weaknesses

From Rubicon, RoadRunner, RecycleTrack research:

1. **Billing fraud**: Unjustified overage fees even when service skipped
2. **Surveillance backlash**: Cameras installed in dumpsters without proper notice
3. **Service failures**: Missed pickups for weeks, leading to health hazards
4. **Communication breakdown**: Impossible to reach human support

### Food Surplus Apps - Emerging Frustrations

From Too Good To Go, Olio research (Reddit r/TooGoodToGo, r/Olio):

1. **Price inflation**: Bags that used to cost $3 now $10 for meager portions
2. **Rigid pickup windows**: 10-minute windows with no grace period
3. **Value mismatch**: "€24 value" bags contain pastries worth much less

### Hardware AI Sorting - Market Gap

From EverestLabs, AMP Robotics research:

1. **Enterprise-only solutions**: $50K+/year solutions that don't scale to consumers
2. **No consumer-grade CV**: Existing CV tech doesn't reach consumers
3. **Model confusion**: "Falcon" is ROVOX product, not EverestLabs - naming confusion indicates market need for clear solutions

---

## Innovation Cycles

### Cycle 1: Opportunity Discovery → 5 Opportunities

1. **Recycling Truth**: Real-time municipal data + CV verification
2. **Food Surplus Trust**: Image verification of bag contents before purchase
3. **B2B Logistics Verification**: Acoustic sensing to verify hauler pickups
4. **E-Waste Tracking**: Barcode/lifecycle tracking for electronics
5. **Waste Prevention**: AI that predicts and prevents waste creation

### Cycle 2: Radical Redesign → 20 Architectures

Evaluated through inversion transformations:
- Inversion: Static → Real-time, Individual → Community, Binary → Nuanced
- Elimination: No pre-populated DB, no manual lookup steps
- Automation: Proactive rule updates, real-time model training
- Prediction: What happens AFTER sorting, not just "can I"
- Feedback loops: Every correction improves the system

### Cycle 3: Critical Refinement → Top 3 Finalists

1. **Agentic Sorting Concierge** (Winner)
2. **Feedback-Driven Rule Engine**
3. **Waste-as-a-Service API**

---

## The Winner: Agentic Sorting Concierge (SortSage)

### Why This Approach Is Better

| Competitor | What they do | Weakness | Our Difference |
|------------|--------------|----------|----------------|
| RecycleCoach | Lookup app | Static outdated rules | Live agent knowledge |
| Earth911/iRecycle | Database search | Defunct/outdated | Dynamic municipal scraping |
| Too Good To Go | Surprise marketplace | Value lottery | Pre-purchase verification |
| Rubicon | Brokerage platform | Trust issues | Community verification |

### Core Innovation: Multi-Agent Coordination

Instead of one app with one database, we have:
- **Plastic Agent**: Knows polymer codes, market values, recycling processes
- **Metal Agent**: Knows alloy compositions, smelting markets, contamination risks
- **Organic Agent**: Knows composting standards, food safety, methane potential
- **Coordination Layer**: Synthesizes answers, resolves conflicts, learns from contradictions

### Technical Mechanism

```
User Query → Agent Selector → Relevant Agents → Knowledge Retrieval → Synthesis → Response
                          ↗ Feedback Loop (corrections improve agents)
```

### Data Flow

1. **Input**: "Can I put this yogurt container in recycling?"
2. **CV Analysis**: Material type, brand, shape
3. **Agent Coordination**: Plastic agent + Municipal rule scrapers
4. **Synthesis**: "HDPE yogurt containers accepted curbside in your area, but check lid type"
5. **Action**: User sorts correctly + system learns from accuracy

### Learning Mechanism

- Every user correction updates the relevant agent's knowledge base
- Conflicting answers from different agents trigger research
- Community upvotes/downvotes validate rule accuracy

---

## MVP Scope (6 Days)

### Day 1-2: Core Agent Framework
- Set up LangGraph or AutoGen multi-agent system
- Create 3 agents (Plastic, Metal, Organic) with basic prompts
- Implement agent selection logic

### Day 3-4: CV + Municipal Data Layer
- Integrate computer vision model (ONNX or TensorFlow Lite)
- Set up web scraper for municipal recycling calendars
- Basic material classification

### Day 5: User Interface
- Simple web interface (React + Vite)
- Image upload + text query
- Display agent answer with confidence score

### Day 6: Learning Loop + Polish
- Implement feedback collection
- Add confidence scoring
- Create demo video

---

## Arbiter Hacks Submission Requirements

- [ ] Public GitHub repository
- [ ] 2-3 minute demo video (YouTube/Vimeo)
- [ ] Written description
- [ ] Waste-problem paragraph
- [ ] Impact-measurement paragraph

**Target Track**: Rethinking Waste (35% waste impact, 25% technical execution, 20% feasibility, 20% demo)

---

## Sponsor Prize Opportunities

1. **Agentboxd**: Best Agent-Powered App - Perfect fit with multi-agent architecture
2. **Adaption**: Best Use of Adaption - Could train custom model on waste datasets
3. **SSOJet**: Best Login/Security - Can add later as stretch goal
4. **CleanShot X**: Best Demo Video - Will prioritize clean, technical demo

---

## Next Steps

1. Get user feedback on this specification
2. Refine technical stack choices
3. Begin implementation with the 6-day plan above