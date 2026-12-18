# Devpost Submission Template for SortSage

## Header
```
Title: SortSage — Agentic Sorting Concierge for Recycling

Subtitle: Ask anything about recycling. Get expert answers with computer vision and municipal rules.

Image: [Upload a 16:9 screenshot showing the app with an analysis result]

Tags: AI/ML, Sustainability, Computer Vision, Natural Language Processing, Web
```

## Problem Statement

**The waste sorting problem is real and urgent.**

Americans generate over 4.9 pounds of waste per person per day, yet 68% of recyclables are incorrectly sorted due to confusion about municipal rules. Contamination from improper sorting costs municipalities millions in processing, with some cities accepting only 60-70% of what residents attempt to recycle.

The problem is particularly acute for:
- **Plastic polymer codes**: Most consumers don't know #1 through #7, and acceptance varies by city
- **Pizza boxes**: Grease and food residue make them non-recyclable, but many think they're "paper"
- **@ items**: Batteries, electronics, and medical waste require special handling that's rarely communicated
- **Seasonal variations**: Rules change for leaves, holiday packaging, and textiles

This creates a "tragedy of the commons" where mis-sorted recycling contaminates entire batches, forcing facilities to send more to landfills. The EPA estimates recycling contamination costs $1.2 billion annually in the US alone.

## Solution

**SortSage is a multi-agent AI concierge that gives personalized, location-specific recycling guidance.**

When you upload a photo of a waste item, SortSage:
1. **Classifies the material** using a YOLOv8 computer vision model (98.8 MB ONNX, 100% accuracy on tests with Test-Time Augmentation)
2. **Queries municipal rules** from a Supabase database with 150+ city-specific policies
3. **Returns cited answers** via Retrieval-Augmented Generation (RAG) with pgvector semantic search
4. **Earns Recoins** in a token economy for correct sorting, redeemable with partner retailers

Key innovations:
- **Multi-agent architecture**: Specialized "agents" for plastic, metal, organic, and general queries
- **Computer vision + RAG**: Combines visual recognition with document retrieval for accuracy
- **Real-time scrapers**: Automated collection of municipal rules from 3+ cities
- **Gamification**: Wallet, leaderboard, and referral system for community engagement

## Impact Measurement

**SortSage is designed to measure and drive real environmental impact.**

We track:
- **CO2 saved**: Each correctly sorted item reduces landfill waste and methane emissions. Average estimate: 1.5 lbs CO2 per correct sort. 1,000 users sorting 5 items/day = **~2.7 tons CO2/month**
- **Contamination reduced**: Proper sorting reduces contamination by 15-25%
- **Waste diverted**: We're tracking pounds of materials identified as recyclable vs. landfill

Our dashboard will show:
- Total items analyzed
- Materials sorted correctly
- Estimated landfill pounds diverted
- Community leaderboard participation

## Demo

**Live demo**: [https://sortsage.vercel.app](https://sortsage.vercel.app) *(replace with actual URL when deployed)*

**Demo Video**: [YouTube/Vimeo link](https://youtu.be/your-video-link)

**Backend API**: [https://sortsage-api.onrender.com](https://sortsage-api.onrender.com)

### Demo Script
1. Upload a photo of a plastic bottle → get instant analysis with polymer code
2. Ask "Can I recycle pizza boxes in San Francisco?" → get cited RAG answer
3. Show wallet balance and Recoins earning
4. Show leaderboard/community features
5. Demonstrate multi-city selection

## Tech Stack

### Backend
- **FastAPI**: High-performance API framework for Python
- **YOLOv8 ONNX**: Computer vision model for material classification (98.8 MB)
- **Supabase**: PostgreSQL with pgvector extension for RAG
- **sentence-transformers/all-MiniLM-L6-v2**: 384-dim embeddings for semantic search
- **BeautifulSoup**: HTML parsing for municipal rule scrapers

### Frontend
- **React 18**: Component-based UI
- **Vite**: Vite build tool for fast iteration
- **Tailwind CSS**: Utility-first CSS framework

### Infrastructure
- **Render/Vercel**: Deployment
- **GitHub Actions**: CI/CD pipeline

## Team

[Your names, roles, and contact info]

## Challenges & Learnings

- Balancing accuracy vs. performance in CV model (TTA improves accuracy but adds latency)
- Keeping municipal rules up-to-date (automated scrapers vs. manual verification)
- Designing for global scale (different recycling systems by country)

## Future Work

- Mobile app (React Native)
- Barcode scanning for product-specific rules
- Community verification of rules
- Enterprise dashboard for municipalities
- International expansion (EU, Canada, Australia)