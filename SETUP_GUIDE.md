# Predictive Engineering Intelligence Platform - Setup Guide

## Overview
Complete setup instructions for the Predictive Engineering Intelligence Platform.

## Prerequisites

### Required Software
- ✅ Python 3.11+ (You have: 3.12.6)
- ✅ Node.js 16+ (You have: v20.17.0)
- ✅ npm (You have: 11.8.0)
- ✅ Git (You have: 2.52.0)
- ❌ Docker Desktop (Needs installation)

### Install Docker Desktop

**Option 1: Download Installer**
1. Visit: https://www.docker.com/products/docker-desktop/
2. Download Docker Desktop for Windows
3. Run installer and follow prompts
4. Restart computer if prompted

**Option 2: Command Line (Requires Admin)**
```powershell
winget install Docker.DockerDesktop
```

**Verify Installation:**
```bash
docker --version
docker-compose --version
```

## Step 1: Clone or Navigate to Project

```bash
cd D:\idli
```

## Step 2: Backend Setup

### 2.1 Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**Key Dependencies:**
- fastapi - Web framework
- sqlalchemy - ORM
- alembic - Database migrations
- redis - Caching
- celery - Background jobs
- pydriller - Git mining
- radon - Code complexity
- langchain - AI orchestration
- supabase - Authentication
- reportlab - PDF generation

### 2.2 Set Up Environment Variables

Create `backend/.env` file:

```env
# Application
APP_NAME="Predictive Engineering Intelligence Platform"
DEBUG=false

# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/predictive_platform

# Redis
REDIS_URL=redis://localhost:6379/0

# Celery
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# Supabase Authentication
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-anon-key
SUPABASE_SERVICE_KEY=your-supabase-service-key
SUPABASE_JWT_SECRET=your-jwt-secret

# Security
SECRET_KEY=your-secret-key-here-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
ENCRYPTION_KEY=your-encryption-key-here-32-bytes

# CORS (comma-separated)
CORS_ORIGINS=http://localhost:3000,http://localhost:3001

# Rate Limiting
RATE_LIMIT_PER_MINUTE=100

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3

# Cache TTL (seconds)
CACHE_TTL_HEALTH_SCORE=300
CACHE_TTL_RISK_PREDICTIONS=600
CACHE_TTL_BUSINESS_IMPACT=600
```

### 2.3 Start Infrastructure Services

```bash
# Start PostgreSQL, Redis, and Ollama
docker-compose up -d

# Verify services are running
docker-compose ps
```

**Expected Output:**
```
NAME                          STATUS
predictive_platform_db        Up
predictive_platform_redis     Up
predictive_platform_ollama    Up
```

### 2.4 Pull Ollama Model

```bash
# Pull Llama 3 model for AI analysis
docker exec -it predictive_platform_ollama ollama pull llama3
```

### 2.5 Run Database Migrations

```bash
# Apply database schema
alembic upgrade head
```

### 2.6 Start FastAPI Server

```bash
# Development mode with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Verify Backend:**
- API: http://localhost:8000
- Health Check: http://localhost:8000/health
- API Docs: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

### 2.7 Start Celery Worker (Optional - Separate Terminal)

```bash
cd backend
celery -A app.celery_app worker --loglevel=info
```

## Step 3: Supabase Setup

### 3.1 Create Supabase Project

1. Visit: https://supabase.com
2. Sign up / Log in
3. Create new project
4. Note down:
   - Project URL
   - Anon/Public Key
   - Service Role Key
   - JWT Secret

### 3.2 Configure Authentication

In Supabase Dashboard:
1. Go to Authentication > Settings
2. Enable Email provider
3. Configure Site URL: `http://localhost:3000`
4. Add Redirect URLs: `http://localhost:3000/auth/callback`

### 3.3 Create User Roles

Run this SQL in Supabase SQL Editor:

```sql
-- Add role to user metadata
-- This will be done via the Admin API in the application
-- No additional setup needed
```

## Step 4: Frontend Setup

### 4.1 Install Dependencies

```bash
cd frontend
npm install
```

**Key Dependencies:**
- next - React framework
- react - UI library
- typescript - Type safety
- tailwindcss - Styling
- recharts - Charts
- @tanstack/react-query - Data fetching
- @supabase/supabase-js - Auth
- axios - HTTP client

### 4.2 Set Up Environment Variables

Create `frontend/.env.local` file:

```env
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-supabase-anon-key
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 4.3 Start Development Server

```bash
npm run dev
```

**Verify Frontend:**
- Application: http://localhost:3000
- Should redirect to login page

## Step 5: Create First Admin User

### Option 1: Via Supabase Dashboard

1. Go to Authentication > Users
2. Click "Add User"
3. Enter email and password
4. In User Metadata, add:
   ```json
   {
     "role": "admin"
   }
   ```

### Option 2: Via API (After Login)

Use the Admin Panel in the application to create users.

## Step 6: Test the Platform

### 6.1 Login

1. Navigate to http://localhost:3000
2. Login with admin credentials
3. Should redirect to dashboard

### 6.2 Connect a Repository

1. Go to Repositories page
2. Click "Connect Repository"
3. Enter:
   - Provider: GitHub or GitLab
   - Repository URL
   - Access Token
4. Click "Connect"

### 6.3 Trigger Analysis

1. Click "Analyze" on the repository
2. Monitor job status
3. View results in:
   - Health Scores
   - Risk Predictions
   - Business Impact

### 6.4 Generate Report

1. Go to Reports page
2. Select repository
3. Choose report type (CEO or Technical)
4. Click "Generate"
5. Download PDF or JSON

## Step 7: Production Deployment (Optional)

### 7.1 Build Frontend

```bash
cd frontend
npm run build
npm start
```

### 7.2 Configure Production Environment

Update environment variables for production:
- Use production database URL
- Use production Supabase project
- Enable HTTPS
- Set DEBUG=false

### 7.3 Deploy Options

**Option 1: Docker Compose (Recommended)**
```bash
docker-compose -f docker-compose.prod.yml up -d
```

**Option 2: Cloud Platforms**
- Backend: Railway, Render, Fly.io
- Frontend: Vercel, Netlify
- Database: Supabase, Neon, Railway

## Troubleshooting

### Docker Issues

**Problem:** Docker not starting
```bash
# Check Docker Desktop is running
# Restart Docker Desktop
# Check Windows Subsystem for Linux (WSL) is enabled
```

**Problem:** Port already in use
```bash
# Change ports in docker-compose.yml
# Or stop conflicting services
```

### Database Issues

**Problem:** Connection refused
```bash
# Verify PostgreSQL is running
docker-compose ps

# Check connection string
echo $DATABASE_URL
```

**Problem:** Migration errors
```bash
# Reset database (WARNING: Deletes all data)
alembic downgrade base
alembic upgrade head
```

### Frontend Issues

**Problem:** API calls failing
```bash
# Verify backend is running
curl http://localhost:8000/health

# Check CORS settings in backend
# Verify API URL in frontend .env.local
```

**Problem:** Authentication not working
```bash
# Verify Supabase credentials
# Check JWT secret matches
# Clear browser cache and cookies
```

### Celery Issues

**Problem:** Worker not starting
```bash
# Verify Redis is running
docker-compose ps

# Check Celery broker URL
# Restart worker with verbose logging
celery -A app.celery_app worker --loglevel=debug
```

## Development Workflow

### Making Changes

**Backend:**
1. Edit Python files
2. FastAPI auto-reloads
3. Test via Swagger UI: http://localhost:8000/api/docs

**Frontend:**
1. Edit TypeScript/React files
2. Next.js auto-reloads
3. View changes at http://localhost:3000

**Database:**
1. Edit models in `backend/app/models/`
2. Create migration: `alembic revision --autogenerate -m "description"`
3. Apply migration: `alembic upgrade head`

### Running Tests

**Backend:**
```bash
cd backend
pytest
```

**Frontend:**
```bash
cd frontend
npm run test
```

### Code Quality

**Backend:**
```bash
# Format code
black app/
isort app/

# Lint
flake8 app/
```

**Frontend:**
```bash
# Lint
npm run lint

# Type check
npm run type-check
```

## Monitoring and Logs

### View Logs

**Docker Services:**
```bash
docker-compose logs -f
```

**Backend:**
```bash
# Logs are printed to console
# Configure logging in app/core/config.py
```

**Celery:**
```bash
# Worker logs show in terminal
# Configure in celery_app.py
```

### Health Checks

**Backend:**
```bash
curl http://localhost:8000/health
```

**Database:**
```bash
docker exec -it predictive_platform_db pg_isready -U postgres
```

**Redis:**
```bash
docker exec -it predictive_platform_redis redis-cli ping
```

## Security Checklist

- [ ] Change default passwords
- [ ] Generate secure SECRET_KEY
- [ ] Generate secure ENCRYPTION_KEY (32 bytes)
- [ ] Use environment-specific Supabase projects
- [ ] Enable HTTPS in production
- [ ] Configure CORS for production domains
- [ ] Set up rate limiting
- [ ] Enable database backups
- [ ] Configure monitoring and alerts

## Performance Optimization

- [ ] Enable Redis caching
- [ ] Configure CDN for frontend assets
- [ ] Optimize database queries with indexes
- [ ] Enable gzip compression
- [ ] Configure connection pooling
- [ ] Set up load balancing (if needed)

## Support and Resources

**Documentation:**
- Backend API: http://localhost:8000/api/docs
- Frontend: See `frontend/IMPLEMENTATION_SUMMARY.md`
- Agents: See `backend/AGENTS_IMPLEMENTATION_SUMMARY.md`

**External Resources:**
- FastAPI: https://fastapi.tiangolo.com
- Next.js: https://nextjs.org/docs
- Supabase: https://supabase.com/docs
- Docker: https://docs.docker.com

---

**Setup Complete!** 🎉

You now have a fully functional Predictive Engineering Intelligence Platform.
