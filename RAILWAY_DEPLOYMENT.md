# Railway Deployment Guide

## Overview
This project consists of two services:
- **Backend** (FastAPI) - Python API server
- **Frontend** (Next.js) - React web application

## Deployment Steps

### 1. Create Railway Project
1. Go to [railway.app](https://railway.app) and sign in
2. Click **"New Project"** → **"Empty Project"**

### 2. Deploy Backend Service
1. Click **"New"** → **"GitHub Repo"**
2. Select your repository
3. In the service settings:
   - Set **Root Directory** to: `backend`
   - Railway will auto-detect the Dockerfile
4. Click **"Deploy"**
5. Once deployed, click on the service → **"Settings"** → **"Generate Domain"**
6. Copy the generated URL (e.g., `https://backend-xxxx.railway.app`)

### 3. Deploy Frontend Service
1. Click **"New"** → **"GitHub Repo"** (same repo)
2. In the service settings:
   - Set **Root Directory** to: `frontend`
3. Add environment variable:
   - Key: `NEXT_PUBLIC_API_URL`
   - Value: `https://backend-xxxx.railway.app` (your backend URL from step 2)
4. Click **"Deploy"**
5. Generate a domain for the frontend

### 4. Update CORS (Backend)
If you see CORS errors, you may need to update `backend/main.py` to include your Railway frontend domain:

```python
origins = [
    "http://localhost:3000",
    "https://frontend-xxxx.railway.app",  # Add your frontend URL
]
```

## Environment Variables

### Backend
No required environment variables.

### Frontend
| Variable | Description | Example |
|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | `https://backend-xxxx.railway.app` |

## Project Structure
```
AlphaNatt Terminal/
├── backend/
│   ├── Dockerfile          # Backend Docker config
│   ├── railway.toml        # Railway config
│   ├── main.py             # FastAPI app
│   ├── requirements.txt    # Python dependencies
│   └── routers/            # API endpoints
├── frontend/
│   ├── Dockerfile          # Frontend Docker config
│   ├── railway.toml        # Railway config
│   ├── next.config.ts      # Next.js config (standalone)
│   ├── package.json        # Node dependencies
│   └── src/                # React components
```

## Troubleshooting

### Build Fails
- Check Railway logs for specific errors
- Ensure `requirements.txt` and `package.json` have all dependencies

### API Connection Fails
- Verify `NEXT_PUBLIC_API_URL` is set correctly in frontend
- Check CORS settings in backend
- Ensure backend is fully deployed before frontend

### Health Check Fails
- Backend: Ensure `/api/health` endpoint exists
- Frontend: Ensure app loads at `/`

## Estimated Costs
Railway free tier includes:
- 500 hours/month of execution
- 5GB of bandwidth

For a trading terminal with moderate usage, the free tier should be sufficient.
