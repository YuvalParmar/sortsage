# Hackathon Readiness Plan: SortSage for 100K Applicant Competition

> **Target**: Arbiter Hacks (Dec 21) + Syntax Hacks (Jan 17)
> **Prize Pool**: $1M combined
> **Timeline**: 6 days to Arbiter deadline, 32 days to Syntax

---

## Executive Assessment

**Verdict: NOT READY** for submission in current state.

**Primary Blockers:**
1. **CV Model fundamentally broken** - 4 Vietnamese classes only, 0% accuracy on real waste photos
2. **No production deployment** - No Docker, no cloud config, no CI/CD
3. **No demo video** - Mandatory for both hackathons
4. **Authentication is demo-mode only** - Won't pass scrutiny
5. **Test coverage insufficient** - 11 images, no automated testing pipeline

**Strengths to Leverage:**
- ✅ Solid multi-agent architecture with RAG
- ✅ Working municipal scrapers for 3 cities
- ✅ Polished React frontend with design system
- ✅ Supabase + pgvector for semantic search
- ✅ Comprehensive planning docs

---

## 6-Day Sprint Plan (Dec 16-21 for Arbiter)

### Day 1 (Dec 16): Fix CV Model - CRITICAL
**Goal**: Replace broken YOLOv8 with working waste classification model

| Task | Time | Priority |
|------|------|----------|
| Source pre-trained waste model (TACO, RealWaste, or WasteNet) | 2h | P0 |
| Convert to ONNX with proper class mapping (9+ classes) | 1h | P0 |
| Validate on test images - target >70% accuracy | 2h | P0 |
| Add confidence thresholds per class | 1h | P1 |
| Implement TTA (test-time augmentation) | 1h | P1 |
| Commit and run full test suite | 1h | P0 |

**Success Criteria**: Overall accuracy >70%, per-class >60% on 11 test images

### Day 2 (Dec 17): Expand Test Suite + CI/CD
**Goal**: Professional-grade testing and automation

| Task | Time | Priority |
|------|------|----------|
| Add 50+ test images from TACO/RealWaste datasets | 2h | P0 |
| Create GitHub Actions CI pipeline (test + lint + build) | 2h | P0 |
| Add pytest coverage for API endpoints | 1h | P1 |
| Set up automated model evaluation in CI | 1h | P1 |
| Add pre-commit hooks (black, ruff, mypy) | 1h | P1 |

**Success Criteria**: CI passes, test coverage >80% on critical paths

### Day 3 (Dec 18): Production Deployment Setup
**Goal**: Deployable, production-ready system

| Task | Time | Priority |
|------|------|----------|
| Create Dockerfile for backend + frontend | 2h | P0 |
| Create docker-compose.yml for local dev | 1h | P0 |
| Configure Supabase production project | 1h | P0 |
| Set up environment variables / secrets management | 1h | P0 |
| Deploy to cloud (Render, Fly.io, or Railway) | 2h | P0 |
| Verify end-to-end on deployed URL | 1h | P0 |

**Success Criteria**: Live demo URL works, all features functional

### Day 4 (Dec 19): Auth + Polish + Edge Cases
**Goal**: Production-grade auth and UX polish

| Task | Time | Priority |
|------|------|----------|
| Implement real auth (Supabase Auth + JWT) | 3h | P0 |
| Add rate limiting, input validation hardening | 1h | P1 |
| Polish UI: loading states, error boundaries, accessibility | 2h | P1 |
| Fix all TypeScript/ESLint warnings | 1h | P1 |
| Add OpenAPI docs and API versioning | 1h | P2 |

**Success Criteria**: Auth works, no console errors, accessible UI

### Day 5 (Dec 20): Demo Video + Documentation
**Goal**: Competition-ready submission package

| Task | Time | Priority |
|------|------|----------|
| Write demo script (2-3 min, technical + impact) | 1h | P0 |
| Record demo video (CleanShot X for sponsor prize) | 2h | P0 |
| Edit video with captions, transitions, branding | 2h | P0 |
| Write comprehensive README with setup, architecture, API docs | 2h | P0 |
| Create project description for Devpost | 1h | P0 |
| Prepare waste-problem + impact paragraphs (Arbiter) | 1h | P0 |

**Success Criteria**: Video <3 min, README complete, Devpost-ready

### Day 6 (Dec 21): Submission + Buffer
**Goal**: Submit to Arbiter Hacks before deadline

| Task | Time | Priority |
|------|------|----------|
| Final integration testing on deployed URL | 1h | P0 |
| Push final code to GitHub (public repo) | 30m | P0 |
| Submit to Arbiter Hacks Devpost | 30m | P0 |
| **BUFFER**: Fix any last-minute issues | 4h | P0 |
| Start Syntax Hacks improvements | Remaining | P1 |

---

## Extended Plan: Syntax Hacks (Dec 22 - Jan 17)

### Week 1: Advanced Features
- Multi-city comparison view
- Sorting streak gamification (wallet/recoins already built)
- Community leaderboard with real data
- Partner discount integration (SSOJet sponsor)

### Week 2: Model Excellence
- Fine-tune model on expanded dataset
- Add object detection + segmentation (not just classification)
- Implement active learning from user feedback
- Model cards + bias documentation

### Week 3: Scale + Reliability
- Load testing and optimization
- Caching layer (Redis)
- Monitoring + alerting (Sentry, LogRocket)
- Disaster recovery plan

### Week 4: Polish + Submission
- Final UI/UX polish (unslop per style-sampling skill)
- Accessibility audit (WCAG 2.1 AA)
- Second demo video for Syntax
- Submit to Syntax Hacks

---

## Resource Requirements

### Models to Source (Day 1)
| Option | Source | Classes | Expected Acc | Effort |
|--------|--------|---------|--------------|--------|
| **WasteNet ONNX** | GitHub: `wastenet/wastenet` | 10+ | ~85% | Low |
| **TACO YOLOv8** | Ultralytics Hub / Roboflow | 28 | ~75% | Medium |
| **RealWaste YOLOv8** | Original training repo | 9 | ~80% | Medium |
| **Custom train** | TACO + RealWaste combined | 15+ | ~85% | High |

**Recommendation**: Use pre-trained WasteNet or TACO YOLOv8 converted to ONNX - fastest path to working model.

### Cloud Deployment (Day 3)
| Platform | Free Tier | Backend | Frontend | DB | Best For |
|----------|-----------|---------|----------|-----|----------|
| **Render** | Yes | ✅ | ✅ | PostgreSQL | Simplicity |
| **Fly.io** | Yes | ✅ | ✅ | ✅ (LiteFS) | Performance |
| **Railway** | $5 credit | ✅ | ✅ | ✅ | Speed |
| **Vercel + Supabase** | Yes | ❌ | ✅ | ✅ | Frontend-first |

**Recommendation**: Render for backend + Vercel for frontend + Supabase (already configured)

---

## Risk Mitigation

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| CV model can't reach 70% in 1 day | Medium | Critical | Have fallback: use heuristic + RAG as primary, CV as "bonus" |
| Deployment fails | Low | High | Test deploy Day 1, have backup platform |
| Demo video takes too long | Medium | High | Script first, record in one take, use CleanShot templates |
| Arbiter submission issues | Low | Critical | Submit 4h before deadline, have teammate verify |

---

## Success Metrics for Arbiter Submission

| Metric | Target | Measurement |
|--------|--------|-------------|
| CV Accuracy (11 test images) | >70% | Automated test |
| API Response Time (p95) | <2s | Load test |
| Demo Video Length | 2-3 min | Timestamp |
| GitHub Repo | Public, clean history | Manual review |
| Devpost Submission | Complete before deadline | Confirmation email |
| Sponsor Prizes | Target Agentboxd, CleanShot | Feature alignment |

---

## Decision: Ready to Execute?

**This plan is designed for solo execution in 6 days.** The work is sequenced so each day builds on the previous, with the riskiest item (CV model) first.

**Shall I begin Day 1 implementation?** I'll start by sourcing and integrating a working waste classification model.

---

*Plan saved to `docs/superpowers/plans/2026-12-16-hackathon-readiness.md`*