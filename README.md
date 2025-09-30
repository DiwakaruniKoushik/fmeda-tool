# FMEDA Automation Tool

Automated FMEDA (Failure Mode Effects and Diagnostic Analysis) tool for functional safety analysis in automotive and robotics systems.

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Git
- 8GB+ RAM recommended
- 20GB+ free disk space

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd fmeda-tool
```

Copy environment configuration:

```bash
cp .env.example .env
# Edit .env if needed
```

Start all services:

```bash
docker-compose up -d
```

Pull Ollama model (first time only):

```bash
docker exec fmeda_ollama ollama pull gpt-oss:20b
```

Verify services are running:

```bash
# Check service status
docker-compose ps

# Check API health
curl http://localhost:8000/health
```

Access the application:

API Documentation: http://localhost:8000/docs
API Health: http://localhost:8000/health/ready

Development

View logs:
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
```

Run database migrations:
```bash
docker exec fmeda_backend alembic upgrade head
```

Reset everything:
```bash
docker-compose down -v
docker-compose up -d
```

Testing
```bash
# Run tests
docker exec fmeda_backend pytest

# Run with coverage
docker exec fmeda_backend pytest --cov=.
```

Architecture

Backend: FastAPI with Python 3.11
Database: PostgreSQL 15
LLM: Ollama with gpt-oss:20b
Frontend: React 18 (coming in Phase 4)

Project Structure
fmeda_tool/
├── backend/           # FastAPI backend
│   ├── domain/       # Business logic
│   ├── infrastructure/  # Technical services
│   ├── api/          # REST endpoints
│   └── tests/        # Unit tests
├── frontend/         # React frontend (Phase 4)
├── data/            # File storage
└── docker-compose.yml
License
Proprietary - SafeLink Innovations
Contact
For questions or support, contact: andrei@safelinkinnovations.com

## Next Steps

The foundation is now complete! You have:

1. ✅ **Domain models** - Complete with validation and business logic
2. ✅ **Database schema** - PostgreSQL with proper indexes and relationships
3. ✅ **FastAPI skeleton** - With health checks, CORS, and error handling
4. ✅ **Docker setup** - Development environment ready to go

To test the setup:
```bash
# From the project root
docker-compose up -d
curl http://localhost:8000/health
```

You should see the health check response confirming everything is running.