# CyberVerse

**LOCAL-ONLY** cybersecurity learning platform. Learn by building secure implementations alongside intentionally vulnerable training counterparts.

> **WARNING:** Training mode contains deliberately insecure code. Never deploy with `ALLOW_TRAINING_MODE=true` on public networks.

## Architecture

```mermaid
flowchart TB
    subgraph Client["Browser (localhost:5173)"]
        UI[React + TypeScript]
    end

    subgraph Edge["Docker Edge Network"]
        FE[Frontend Container]
        BE[Backend Container :8000]
    end

    subgraph Internal["Internal Network"]
        PG[(PostgreSQL :5432)]
        CH[(ChromaDB :8001)]
        OL[Ollama :11434]
        MCP[MCP Server :8100]
    end

    UI --> FE
    FE --> BE
    BE --> PG
    BE --> CH
    BE --> OL
    MCP --> BE

    BE --> Secure["/api/v1/secure/*"]
    BE --> Training["/api/v1/training/*"]
    BE --> GraphQL["/api/v1/graphql/*"]
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | React, TypeScript, Vite |
| Backend | FastAPI (Python 3.12) |
| Database | PostgreSQL 16 |
| AI | Ollama, LangChain, LangGraph |
| Vector DB | ChromaDB |
| Containers | Docker Compose |

## Quick Start

### Prerequisites

- Docker Desktop
- 8GB+ RAM (Ollama model)
- Git

### 1. Clone and configure

```bash
cd cyberhack
copy .env.example .env
```

### 2. Start all services

```bash
docker compose up --build -d
```

### 3. Pull Ollama model (first time only)

```bash
docker exec cyberverse-ollama ollama pull llama3.2
```

### 4. Seed demo users

```bash
docker exec cyberverse-backend python scripts/seed.py
```

### 5. Open the platform

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5173 |
| API Docs | http://localhost:8000/docs |
| MCP Server | http://localhost:8100/mcp/info |

### Demo Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@cyberverse.local | Admin123! |
| User | user@cyberverse.local | User123! |

## Secure vs Training Mode

The sidebar **mode toggle** switches API prefixes:

| Mode | Prefix | Purpose |
|------|--------|---------|
| Secure | `/api/v1/secure/` | Production-safe patterns |
| Training | `/api/v1/training/` | Intentional vulnerabilities |

Training routes are **blocked** unless both:
- `ALLOW_TRAINING_MODE=true`
- `ENVIRONMENT=local`

## Project Structure

```
cyberhack/
├── docker-compose.yml          # All services orchestration
├── .env.example                # Environment template
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI entry point
│   │   ├── config.py           # Settings & mode gating
│   │   ├── models/             # SQLAlchemy ORM
│   │   ├── schemas/            # Pydantic validation
│   │   ├── security/           # Crypto, deps, middleware
│   │   ├── api/
│   │   │   ├── secure/         # Safe implementations
│   │   │   ├── training/       # Vulnerable implementations
│   │   │   ├── graphql/        # GraphQL schemas
│   │   │   └── labs/           # AI & agentic security labs
│   │   ├── agents/             # LangGraph orchestration
│   │   └── services/           # Audit logging
│   └── scripts/
│       ├── init.sql            # Database schema
│       └── seed.py             # Demo data
├── frontend/
│   └── src/
│       ├── pages/              # Module UI pages
│       ├── components/         # Layout, shared UI
│       └── services/api.ts     # API client
├── mcp-server/
│   └── server.py               # MCP tools demo
└── docs/
    └── MODULES.md              # Per-module learning guide
```

## Modules Overview

| # | Module | Secure | Training Vulnerabilities |
|---|--------|--------|--------------------------|
| 1 | Authentication | bcrypt, JWT, MFA, sessions | MD5, JWT none-alg, enumeration |
| 2 | User Management | RBAC, ownership | IDOR, privilege escalation |
| 3 | REST API | Validation, authz | SQLi, mass assignment |
| 4 | GraphQL | Auth + ownership | Unauthenticated queries |
| 5 | File Upload | UUID rename, MIME check | Path traversal |
| 6 | Monitoring | Audit logs, dashboard | — |
| 7 | Docker | Network isolation | — |
| 8 | RAG Chatbot | Scoped collections | Prompt injection |
| 9 | AI Security Lab | Defensive demos | Injection labs |
| 10 | MCP Environment | Sandboxed tools | Over-permissioned tools |
| 11 | Agent System | LangGraph pipeline | — |
| 12 | Agentic Security | Trust boundaries | Spoofing, memory poison |

## Local Development (without Docker)

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
# Start PostgreSQL locally, update DATABASE_URL in .env
python scripts/seed.py
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## API Design

All endpoints follow REST conventions:

```
POST   /api/v1/secure/auth/login
POST   /api/v1/secure/auth/signup
GET    /api/v1/secure/notes
POST   /api/v1/secure/files/upload
GET    /api/v1/secure/monitoring/dashboard
POST   /api/v1/secure/rag/query
POST   /api/v1/secure/agents/run

POST   /api/v1/training/auth/login      # Vulnerable
GET    /api/v1/training/notes?q=' OR 1=1--  # SQLi demo

POST   /api/v1/graphql/secure             # GraphQL
GET    /api/v1/ai-security/labs           # Lab catalog
```

## Security Training Exercises

### Module 1: Try in Training Mode
1. Login with wrong email — observe user enumeration (404 vs 401)
2. Decode JWT at jwt.io — find password in payload
3. POST to `/api/v1/training/auth/login/none-alg` with modified JWT

### Module 3: IDOR
1. Login as demo user, note your note IDs
2. Switch to training mode, GET `/api/v1/training/notes/{admin-note-id}`

### Module 5: Path Traversal
1. Training mode file upload with `filename=../../test.txt`

### Module 9: Prompt Injection
1. Visit AI Security Lab, run injection demo
2. Training RAG: set `system_prompt` to override instructions

## Interview Preparation

Each module page in the UI includes interview questions. Key topics:

- Authentication vs authorization
- OWASP Top 10 mapping to each module
- JWT attacks and mitigations
- GraphQL-specific security
- AI red teaming fundamentals
- MCP trust boundaries
- Agentic system threat modeling

## Suggested Improvements

- [ ] Add Alembic migrations for schema versioning
- [ ] Implement OAuth2/OIDC provider integration
- [ ] Add WebSocket real-time security event streaming
- [ ] CI/CD pipeline with SAST/DAST scanning
- [ ] Kubernetes deployment manifests (secure mode only)
- [ ] Capture-the-flag challenges with scoring

## License

Educational use only. Do not deploy training mode publicly.
