# SortSage Deployment Guide

## Quick Start (Local Development)

### Prerequisites
- Python 3.12+
- Node.js 20+
- Docker & Docker Compose (for containerized deployment)
- Supabase account (for database & auth)

### 1. Environment Setup

```bash
# Clone repository
git clone <your-repo-url>
cd sortsage

# Copy environment template
cp .env.example .env
# Edit .env with your Supabase credentials and API keys
```

### 2. Local Development (without Docker)

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
# Server runs at http://localhost:8000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
# Runs at http://localhost:5173
```

### 3. Local Development (with Docker Compose)

```bash
# Build and start all services
docker-compose up --build

# Backend: http://localhost:8000
# Frontend: http://localhost:5173
```

### 4. Production Deployment Options

#### Option A: Render (Recommended for Hackathon)

**Backend on Render:**
1. Create new Web Service on Render
2. Connect GitHub repository
3. Settings:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python main.py`
   - Environment: Python 3.12
4. Add Environment Variables:
   - `SUPABASE_URL` = your Supabase project URL
   - `SUPABASE_KEY` = your Supabase anon/service key
   - `ONNX_MODEL_PATH` = `models/best.onnx`
   - `ALLOWED_ORIGINS` = your frontend URL (e.g., `https://your-frontend.onrender.com`)
   - `ENVIRONMENT` = `production` (required for auth)

**Frontend on Vercel:**
1. Import project on Vercel
2. Framework: Vite
3. Build Command: `npm run build`
4. Output Directory: `dist`
5. Environment Variables:
   - `VITE_API_URL` = your Render backend URL

**Critical Note for Model on Render:**
The `best.onnx` model (98.8 MB) is NOT committed to git (exceeds GitHub's 100 MB soft limit). Instead, the CI pipeline downloads `best.pt` from HuggingFace (`HrutikAdsare/waste-detection-yolov8`) and exports ONNX at build time. For Render:
- The model will be downloaded and exported during the first build
- Subsequent builds use cached model if requirements.txt unchanged
- Or manually run `python backend/models/download_model.py` in Render shell after first deploy

#### Option B: Fly.io

```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login and launch
fly auth login
fly launch --name sortsage-backend --region ord --dockerfile backend/Dockerfile
# Deploy
fly deploy

# For frontend
fly launch --name sortsage-frontend --region ord --dockerfile frontend/Dockerfile
fly deploy
```

#### Option C: Railway

1. Connect GitHub repo on Railway
2. Add backend and frontend services
3. Set environment variables
4. Deploy

### 5. Supabase Setup

1. Create new Supabase project
2. Run migrations (in Supabase SQL Editor):
   - Enable pgvector: `CREATE EXTENSION IF NOT EXISTS vector;`
   - Create tables from `supabase/migrations/`
3. Get Project URL and API keys from Settings > API
4. Add to environment variables

### 6. Required Environment Variables

```env
# Backend
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
ONNX_MODEL_PATH=models/best.onnx
ALLOWED_ORIGINS=https://your-frontend-domain.com,http://localhost:5173
ENVIRONMENT=production

# Frontend
VITE_API_URL=https://your-backend-domain.com
```

### 7. Health Checks

```bash
# Backend health
curl https://your-backend.com/health

# Should return:
{
  "status": "healthy",
  "cv_model": "onnx",
  "supabase": {"status": "healthy", "total_rules": 150}
}
```

### 8. Demo Video Recording (for Hackathon)

1. Use CleanShot X (for sponsor prize eligibility)
2. Record 2-3 minute demo showing:
   - Upload waste photo → get sorting advice
   - Ask recycling question → get cited answer (RAG mode)
   - Show wallet/recoins earning
   - Show leaderboard
3. Export as MP4, upload to YouTube/Vimeo
4. Add link to Devpost submission

### 9. Submission Checklist

- [ ] Public GitHub repository
- [ ] Working demo URL
- [ ] 2-3 minute demo video (YouTube/Vimeo)
- [ ] README with setup instructions
- [ ] Waste problem paragraph (Arbiter)
- [ ] Impact measurement paragraph (Arbiter)
- [ ] Devpost submission before deadline

### 10. Troubleshooting

**Model not loading:**
- Check `models/best.onnx` exists (98.8 MB)
- Verify ONNX Runtime installed: `pip list | grep onnx`
- Run `python backend/models/download_model.py` to re-download/export

**Supabase connection failed:**
- Verify SUPABASE_URL and SUPABASE_KEY
- Check Supabase project is not paused
- Verify pgvector extension enabled

**CORS errors:**
- Add frontend URL to `ALLOWED_ORIGINS` in backend
- Redeploy backend

**Frontend build fails:**
- Run `npm ci` and `npm run build` locally first
- Check Node.js version (20+)
- Verify Vite config output directory is `dist`

**Auth not working in production:**
- Ensure `ENVIRONMENT=production` is set in backend env
- Verify Supabase Auth is enabled in project settings
- Check JWT secret is set: `SUPABASE_JWT_SECRET` (optional, for HS256 verification)