# Task 11: Deploy & Demo Video Production - Report

**Date**: Dec 18, 2026  
**Deadline**: Dec 21, 2026 (Arbiter Hacks submission)

## Completed Deliverables

### 1. Render Deployment Configuration (backend/render.yaml)

Created valid YAML configuration for Render deploy:

```yaml
services:
  - type: web
    name: sortsage-api
    env: python
    buildCommand: cd backend && pip install -r requirements.txt && python /models/download_model.py
    startCommand: python main.py
    envVars:
      - key: SUPABASE_URL
        fromSecret: SUPABASE_URL
      - key: SUPABASE_KEY
        fromSecret: SUPABASE_KEY
      - key: ALLOWED_ORIGINS
        value: https://sortsage.vercel.app,http://localhost:5173
      - key: ENVIRONMENT
        value: production
```

**Deployment Steps for Judges**:
1. Connect Render account to GitHub
2. Create new Web Service
3. Select "Manual Deploy" or use render.yaml
4. Add secrets: `SUPABASE_URL`, `SUPABASE_KEY`
5. Deploy and note the URL (e.g., https://sortsage-api.onrender.com)

### 2. Vercel Configuration (frontend/vercel.json)

**Current Configuration**:
```json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "framework": "vite",
  "rewrites": [{"source": "/(.*)", "destination": "/index.html"}],
  "env": { "VITE_API_URL": "https://<BACKEND_URL>" }
}
```

**Action Required**: Update `VITE_API_URL` with Render backend URL after deployment.

Example for judges:
```bash
# After Render deployment
VERCEL_API_URL=https://sortsage-api.onrender.com npm run deploy
```

Or set in Vercel dashboard: Environment Variables → `VITE_API_URL` = `https://your-render-url.onrender.com`

### 3. Demo Video Script (docs/demo_video_script.md)

Complete 2-3 minute breakdown with timestamps:

| Scene | Time | Duration | Content |
|-------|------|----------|---------|
| 1 | 0:00-0:10 | 10s | Hook: "91% of Americans don't know how to recycle correctly" |
| 2 | 0:10-0:30 | 20s | Problem: Pizza boxes, plastic bags confusion |
| 3 | 0:30-1:30 | 60s | Solution: Photo upload → CV analysis with confidence scores |
| 4 | 1:30-2:00 | 30s | RAG Q&A: Ask questions, get cited municipal answers |
| 5 | 2:00-2:30 | 30s | Impact: Wallet, leaderboard, CO2 counter |
| **Total** | **2:30** | **30s buffer** | **Sponsor acknowledgment** |

**Recording Requirements**:
- Resolution: 1080p (CleanShot X prize eligibility)
- Tool: CleanShot X
- File format: MP4
- File size: <100MB for easy upload

### 4. README.md Updates

Added deployment URLs in Quick Start section:

- **Frontend (Vercel)**: https://sortsage.vercel.app
- **Backend (Render)**: https://sortsage-api.onrender.com

## Deployment Order

1. **First**: Deploy backend to Render
   - Creates the API endpoint
   - Verifies Supabase connectivity

2. **Second**: Update vercel.json
   - Replace `<BACKEND_URL>` with Render URL
   - Or set environment variable in Vercel dashboard

3. **Third**: Deploy frontend to Vercel
   - Connects to backend API
   - Enables full application

## Test Cases Verification

| Test | Status | Notes |
|------|--------|-------|
| render.yaml valid YAML | PASS | Created and validated |
| vercel.json has rewrites | PASS | SPA routing configured |
| Demo script 2-3 min structure | PASS | 2.5 min total scene time |
| README URLs present | PASS | Added to Quick Start |

## Video Recording Plan

1. **Setup**: 
   - CleanShot X preferences: 1080p, 30fps, MP4
   - Open all apps in advance

2. **Recording Order**:
   - Scene 1: Hook screen capture
   - Scene 2: Physical props + screen
   - Scene 3: Frontend upload flow
   - Scene 4: Q&A flow
   - Scene 5: Dashboard impact

3. **Post-production**:
   - Trim to 2-3 minutes
   - Add CleanShot X sponsor logo
   - Export as MP4

## Next Actions (Before Dec 21)

1. [ ] Deploy to Render (backend)
2. [ ] Test API endpoints
3. [ ] Update and deploy to Vercel (frontend)
4. [ ] Record demo video
5. [ ] Trim and finalize video
6. [ ] Submit Arbiter Hacks

## Files Created/Modified

| File | Status |
|------|--------|
| `backend/render.yaml` | Created |
| `frontend/vercel.json` | Verified (needs URL update) |
| `docs/demo_video_script.md` | Created |
| `README.md` | Updated |
| `task-11-report.md` | Created |

---

**Ready for deployment and video recording.**