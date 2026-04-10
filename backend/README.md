# Predictive Engineering Intelligence Platform - Backend

AI-powered insights into software engineering health, risk prediction, and business impact analysis.

## Technology Stack

- **FastAPI**: High-performance async web framework
- **PostgreSQL**: Primary database for metrics and reports
- **Redis**: Caching and message queue
- **Celery**: Background job processing
- **LangChain**: AI agent orchestration
- **Ollama (Llama 3)**: Local LLM for analysis and report generation
- **Supabase**: Authentication and user management

## Setup Instructions

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Git

### 1. Clone and Setup Environment

```bash
cd backend
cp .env.example .env
# Edit .env with your configuration
```

### 2. Start Infrastructure Services

```bash
docker-compose up -d
```

This starts:
- PostgreSQL (port 5432)
- Redis (port 6379)
- Ollama (port 11434)

### 3. Pull Ollama Model

```bash
docker exec -it predictive_platform_ollama ollama pull llama3
```

### 4. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run Database Migrations

```bash
alembic upgrade head
```

### 6. Start FastAPI Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 7. Start Celery Worker (separate terminal)

```bash
celery -A app.celery_app worker --loglevel=info
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc
- Health Check: http://localhost:8000/health

## Project Structure

```
backend/
├── app/
│   ├── agents/          # AI agents (Ingestion, Analysis, Risk, etc.)
│   ├── api/             # API endpoints
│   ├── core/            # Configuration, security, middleware
│   ├── db/              # Database session and Redis client
│   ├── models/          # SQLAlchemy models
│   ├── schemas/         # Pydantic schemas
│   ├── services/        # Business logic
│   └── main.py          # FastAPI application
├── alembic/             # Database migrations
├── tests/               # Test suite
├── requirements.txt     # Python dependencies
└── README.md
```

## Development

### Running Tests

```bash
pytest
```

### Creating Database Migration

```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### Code Formatting

```bash
black app/
isort app/
```

## Environment Variables

See `.env.example` for all required configuration variables.

## Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "predictive-engineering-platform"
}
```
