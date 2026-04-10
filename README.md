# OSINT Predictive Engineering Intelligence Platform

AI-powered platform for software engineering health monitoring, risk prediction, and business impact analysis.

## 🚀 Features

- **Health Score Monitoring**: Real-time tracking of codebase health metrics
- **Risk Prediction**: AI-powered prediction of potential issues and technical debt
- **Business Impact Analysis**: Quantify engineering decisions in business terms
- **Deployment Intelligence**: Track and analyze deployment patterns
- **Test Intelligence**: Coverage analysis and test effectiveness metrics
- **Report Generation**: Automated insights and recommendations

## 🏗️ Architecture

### Backend (FastAPI)
- **Framework**: FastAPI with async support
- **Database**: PostgreSQL 16
- **Cache**: Redis 7
- **AI/ML**: LangChain + Ollama (Llama 3)
- **Background Jobs**: Celery
- **Authentication**: Supabase

### Frontend (Next.js)
- **Framework**: Next.js 16 with React 19
- **Styling**: Tailwind CSS 4
- **State Management**: TanStack Query
- **UI Components**: Radix UI
- **Charts**: Recharts

## 📋 Prerequisites

- **Docker Desktop** (for PostgreSQL, Redis, Ollama)
- **Python 3.11+**
- **Node.js 20+**
- **Git**

## 🛠️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/noneedofthat/osint-predictive-system.git
cd osint-predictive-system
```

### 2. Start Infrastructure Services

```bash
docker compose up -d
```

This starts:
- PostgreSQL (port 5432)
- Redis (port 6379)
- Ollama (port 11434)

### 3. Pull AI Model

```bash
docker exec -it predictive_platform_ollama ollama pull llama3
```

### 4. Backend Setup

```bash
cd backend

# Create environment file
cp .env.example .env
# Edit .env with your Supabase credentials

# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

In a separate terminal, start the Celery worker:

```bash
cd backend
celery -A app.celery_app worker --loglevel=info
```

### 5. Frontend Setup

```bash
cd frontend

# Create environment file
cp .env.example .env.local
# Edit .env.local with your Supabase credentials

# Install dependencies
npm install

# Start development server
npm run dev
```

## 🌐 Access Points

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/api/docs
- **API ReDoc**: http://localhost:8000/api/redoc

## 📁 Project Structure

```
osint-predictive-system/
├── backend/
│   ├── app/
│   │   ├── agents/          # AI agents for analysis
│   │   ├── api/             # API endpoints
│   │   ├── core/            # Configuration & security
│   │   ├── db/              # Database & Redis
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   └── services/        # Business logic
│   ├── alembic/             # Database migrations
│   └── requirements.txt
├── frontend/
│   ├── app/                 # Next.js pages
│   ├── components/          # React components
│   ├── hooks/               # Custom React hooks
│   ├── lib/                 # Utilities & API client
│   └── package.json
└── docker-compose.yml
```

## 🔧 Configuration

### Backend Environment Variables

See `backend/.env.example` for all configuration options:
- Database connection
- Redis connection
- Supabase credentials
- Ollama settings
- Security keys

### Frontend Environment Variables

See `frontend/.env.example` for configuration:
- API URL
- Supabase credentials

## 🧪 Testing

### Backend Tests

```bash
cd backend
pytest
```

### Frontend Tests

```bash
cd frontend
npm run test
```

## 📊 AI Agents

The platform includes specialized AI agents:

1. **Ingestion Agent**: Processes repository data
2. **Code Analysis Agent**: Analyzes code quality and patterns
3. **Risk Prediction Agent**: Predicts potential issues
4. **Business Impact Agent**: Quantifies business impact
5. **Test Intelligence Agent**: Analyzes test coverage
6. **Deployment Intelligence Agent**: Tracks deployment patterns
7. **Report Generation Agent**: Creates insights and recommendations
8. **Health Score Calculator**: Computes overall health metrics

## 🚢 Deployment

### Production Considerations

1. Update environment variables for production
2. Use proper secret management
3. Configure CORS appropriately
4. Set up SSL/TLS certificates
5. Configure proper database backups
6. Set up monitoring and logging

## 📝 API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
- Open an issue on GitHub
- Check the documentation in `/backend/README.md` and `/frontend/IMPLEMENTATION_SUMMARY.md`

## 🔗 Links

- [Repository](https://github.com/noneedofthat/osint-predictive-system)
- [Issues](https://github.com/noneedofthat/osint-predictive-system/issues)

---

Built with ❤️ using FastAPI, Next.js, and AI
