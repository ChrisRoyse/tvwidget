# Leapable Web Platform

**Privacy-First Multi-Tenant SaaS for Organizational Alignment Tracking**

[![License](https://img.shields.io/badge/license-Proprietary-red.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.1.0--alpha-blue.svg)](package.json)
[![Status](https://img.shields.io/badge/status-Specification%20Phase-yellow.svg)](docs2/prdspecs/context/progress.md)

## 🎯 Overview

Leapable Web Platform is a **privacy-first, multi-tenant SaaS architecture** that enables organizations to track and improve alignment between employee activities and company Mission, Vision, and Values (MVV). The platform uses local AI processing to generate embeddings from documents and signals, then calculates alignment scores using the proprietary **TNCS (Total Network Coherence System)** physics engine.

### Key Capabilities

- **Privacy-First Architecture**: All AI embeddings generated locally using ONNX Runtime (CPU-only), zero external API calls
- **Database-Per-Tenant Isolation**: Architecturally impossible to query across tenants (SQLite for SMB, PostgreSQL for Enterprise)
- **TNCS Physics Engine**: Calculate orbital alignment scores, velocity, and detect decay patterns
- **Real-Time Dashboard**: Next.js-based visualization with D3.js for TNCS orbital diagrams
- **Desktop Agent Integration**: Receives embeddings from field agents via secure HTTPS API
- **Webhook Notifications**: Push alignment events to external CRM systems
- **GDPR Compliance**: Soft delete with 30-day grace period, right to erasure within 72 hours

## 🏗️ Architecture

### System Stack

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| **API Framework** | FastAPI | Latest | Async API with automatic OpenAPI docs |
| **Frontend** | Next.js (React 18) | 14+ | SSR dashboard with React 18 concurrent rendering |
| **Primary DB** | PostgreSQL + pgvector | 15+ | Enterprise tier with native vector search |
| **Secondary DB** | SQLite + sqlite-vec | 3.40+ | SMB tier with file-level isolation |
| **Cache** | Redis | 7+ | Session storage, rate limiting, pub/sub |
| **Task Queue** | Celery + RabbitMQ | Latest | Async processing with retry logic |
| **ML Runtime** | ONNX Runtime (CPU) | 1.16+ | Local embedding generation (768-dim) |
| **Embedding Model** | nomic-embed-text-v1.5 | 768 dims | Multilingual, privacy-first, matches Desktop Agents |

### C4 Architecture Diagrams

**System Context (Level 1)**
```
┌─────────────────┐        ┌──────────────────────┐        ┌──────────────┐
│ Desktop Agents  │───────▶│  Leapable Platform   │───────▶│ CRM Systems  │
│ (Submit Signals)│        │  (FastAPI + Next.js) │        │ (Webhooks)   │
└─────────────────┘        └──────────────────────┘        └──────────────┘
                                     │
                          ┌──────────┴──────────┐
                          │                     │
                    ┌─────▼─────┐       ┌──────▼──────┐
                    │ Tenant DBs│       │ Document S3 │
                    │ (Isolated)│       │ (Encrypted) │
                    └───────────┘       └─────────────┘
```

**Container Architecture (Level 2)**
```
Load Balancer (Nginx)
    │
    ├───▶ FastAPI Instances (2-4 × t3.medium)
    │        │
    │        ├───▶ PostgreSQL Master (RDS Multi-AZ)
    │        ├───▶ PostgreSQL Replica (Read-Only)
    │        ├───▶ SQLite Files (EFS Mount)
    │        └───▶ Redis Cluster (ElastiCache)
    │
    └───▶ Next.js Dashboard (t3.small)
             └───▶ FastAPI API Proxy

Celery Workers (2-4 × c5.xlarge CPU-optimized)
    ├───▶ ONNX Runtime (nomic-embed-text-v1.5)
    ├───▶ Document Processor (PDF, DOCX, MD, TXT)
    └───▶ Webhook Engine (Async delivery + retry)
```

See [`docs2/prdspecs/technical/01-architecture.md`](docs2/prdspecs/technical/01-architecture.md) for complete C4 diagrams (Levels 1-4).

## 📋 Core Features

### 1. Tenant Factory (Database Provisioning)
- Provisions isolated SQLite files (SMB tier) or PostgreSQL schemas (Enterprise tier)
- Runs Alembic migrations on new tenant databases
- Generates API keys with format: `lp_{tier}_{tenant_prefix}_{random_suffix}`
- Stores encryption keys in AWS Secrets Manager
- **Compliance**: CONST-01, CONST-02, CONST-03 (see [constitution.md](docs2/prdspecs/context/constitution.md))

### 2. Document Processor & Embedding Generator
- Extracts text from PDF, DOCX, MD, TXT (<50MB limit)
- Semantic chunking for documents >8192 tokens (512 tokens/chunk, 200 overlap)
- Generates 768-dimensional embeddings using local ONNX model
- Prefixes text with `"search_document: "` for optimal performance
- L2-normalizes all vectors to unit vectors
- Caches embeddings in Redis (TTL: 24h, key: SHA-256 of text)
- **Performance Target**: <200ms per chunk (p95)

### 3. TNCS Physics Engine (Alignment Calculation)
- Computes North Star composite: `w_m × mission + w_v × vision + w_val × values`
- Calculates alignment score: `cosine_similarity(signal, north_star)`
- Computes orbital distance: `1 - alignment_score`
- Tracks orbital velocity: `Δ(alignment_score) / Δt`
- Detects orbital decay (3 consecutive negative velocities)
- Triggers retention alerts and webhook notifications

### 4. Dashboard Visualization (Next.js)
- D3.js-based TNCS orbital diagram (North Star + employee trajectories)
- Real-time updates via WebSocket
- Role-based access control (Admin, Manager, Viewer)
- Alignment score trends, decay alerts, autonomy violations
- Feedback loop for disputing alignment scores

### 5. Webhook Engine (CRM Integration)
- Delivers alignment events to external CRM systems
- HMAC signature verification for payload integrity
- Retry logic with exponential backoff (1s, 2s, 4s, 8s, 16s, max 5 attempts)
- Logs all delivery attempts with http_status, duration, error_message

### 6. Janitor Service (GDPR Compliance)
- Soft delete with 30-day grace period (configurable: 7-90 days)
- Automatic hard deletion via Celery periodic task (every 6 hours)
- GDPR Right to Erasure (Article 17): 72-hour SLA for complete PII deletion
- Audit trail in `data_retention_log` table (retained indefinitely)
- Restore endpoint for recovering soft-deleted records

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (Enterprise tier)
- Redis 7+
- RabbitMQ (Celery broker)
- AWS account (S3, Secrets Manager, KMS)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/ChrisRoyse/tvwidget.git
   cd tvwidget
   ```

2. **Install dependencies**
   ```bash
   # Python backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt

   # Next.js dashboard (to be created)
   cd dashboard
   npm install
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your AWS credentials, database URLs, etc.
   ```

4. **Initialize databases**
   ```bash
   # Master registry (PostgreSQL)
   alembic upgrade head

   # Provision test tenant (SQLite)
   python scripts/provision_tenant.py --tier=starter --name="Test Company"
   ```

5. **Start services**
   ```bash
   # Terminal 1: FastAPI
   uvicorn app.main:app --reload --port 8000

   # Terminal 2: Celery worker
   celery -A app.celery worker --loglevel=info

   # Terminal 3: Celery beat (periodic tasks)
   celery -A app.celery beat --loglevel=info

   # Terminal 4: Next.js dashboard
   cd dashboard && npm run dev
   ```

6. **Access the platform**
   - API: http://localhost:8000
   - Dashboard: http://localhost:3000
   - API Docs: http://localhost:8000/docs

## 📚 Documentation

### 📖 Specification Documents (Phase 0 - Complete)

**Context & Planning**
- [`docs2/prdspecs/context/activeContext.md`](docs2/prdspecs/context/activeContext.md) - Current project state and team context
- [`docs2/prdspecs/context/progress.md`](docs2/prdspecs/context/progress.md) - Milestone tracking and deliverables
- [`docs2/prdspecs/context/constitution.md`](docs2/prdspecs/context/constitution.md) - Architectural principles and constraints

**Functional Specifications**
- [`docs2/prdspecs/functional/01-tenant-factory.md`](docs2/prdspecs/functional/01-tenant-factory.md) - Tenant provisioning and database isolation
- [`docs2/prdspecs/functional/02-knowledge-engine.md`](docs2/prdspecs/functional/02-knowledge-engine.md) - Document processing and embedding generation
- [`docs2/prdspecs/functional/03-tncs-physics.md`](docs2/prdspecs/functional/03-tncs-physics.md) - TNCS alignment calculation engine
- [`docs2/prdspecs/functional/04-dashboard-viz.md`](docs2/prdspecs/functional/04-dashboard-viz.md) - Next.js dashboard and visualization
- [`docs2/prdspecs/functional/05-transcription-relay.md`](docs2/prdspecs/functional/05-transcription-relay.md) - Salad API integration for audio transcription
- [`docs2/prdspecs/functional/06-webhook-engine.md`](docs2/prdspecs/functional/06-webhook-engine.md) - Webhook delivery and CRM integration
- [`docs2/prdspecs/functional/07-data-retention-janitor.md`](docs2/prdspecs/functional/07-data-retention-janitor.md) - GDPR compliance and data retention

**Technical Specifications**
- [`docs2/prdspecs/technical/01-architecture.md`](docs2/prdspecs/technical/01-architecture.md) - System architecture and data models (C4 diagrams)
- [`docs2/prdspecs/technical/02-api-contracts.md`](docs2/prdspecs/technical/02-api-contracts.md) - API endpoints, authentication, and contracts

**Summary**
- [`docs2/prdspecs/SPECIFICATION_FIXES_SUMMARY.md`](docs2/prdspecs/SPECIFICATION_FIXES_SUMMARY.md) - Recent specification updates and fixes

### 🔧 Development Guides (To Be Created)

- Implementation Guide (Phase 1)
- API Reference (OpenAPI/Swagger)
- Database Schema Reference
- Deployment Guide (AWS)
- Testing Strategy
- Security Hardening Checklist

## 🛠️ Claude Code & AI Agent Orchestration

This project uses **Claude Code with SPARC methodology** and **Claude-Flow MCP orchestration** for AI-assisted development:

### SPARC Development Workflow
```bash
# List available SPARC modes
npx claude-flow sparc modes

# Run specific mode
npx claude-flow sparc run spec-pseudocode "Implement JWT authentication"

# Full TDD workflow
npx claude-flow sparc tdd "Add user registration endpoint"

# Parallel execution
npx claude-flow sparc batch spec-pseudocode,architect "Webhook retry logic"

# Full pipeline
npx claude-flow sparc pipeline "GDPR erasure workflow"
```

### Available AI Agents (54 Total)
- **Core Development**: `coder`, `reviewer`, `tester`, `planner`, `researcher`
- **Swarm Coordination**: `hierarchical-coordinator`, `mesh-coordinator`, `adaptive-coordinator`
- **Specialized Development**: `backend-dev`, `mobile-dev`, `ml-developer`, `system-architect`
- **GitHub Integration**: `github-modes`, `pr-manager`, `code-review-swarm`, `issue-tracker`
- **Testing**: `tdd-london-swarm`, `production-validator`

See [`CLAUDE.md`](CLAUDE.md) for complete Claude Code configuration and agent usage.

## 🧪 Testing

### Test Strategy (To Be Implemented)
```bash
# Unit tests
pytest tests/unit/ -v

# Integration tests
pytest tests/integration/ -v

# End-to-end tests
pytest tests/e2e/ -v

# Test coverage report
pytest --cov=app --cov-report=html
```

### Test Pyramid
- **Unit Tests**: Services, repositories, utilities (70%)
- **Integration Tests**: API endpoints, database operations (20%)
- **E2E Tests**: Complete user flows (10%)

## 🔒 Security

### Constitutional Constraints
All implementations MUST comply with [`constitution.md`](docs2/prdspecs/context/constitution.md):

| Constraint | Implementation |
|------------|----------------|
| **CONST-01** | No shared customer data tables (only metadata in master registry) |
| **CONST-02** | Database-per-tenant (SQLite file or PostgreSQL schema) |
| **CONST-03** | Architecturally impossible cross-tenant queries |
| **CONST-04** | Local embedding generation only (ONNX Runtime) |
| **CONST-05** | No text to external APIs (only audio hashes to Salad) |
| **CONST-06** | Identical embedding model (nomic-embed-text-v1.5) on server + agents |
| **CONST-07** | AES-256 encryption at rest (SQLite: sqlcipher, PostgreSQL: RDS, S3: SSE-KMS) |
| **CONST-08** | TLS 1.3 for all network traffic |
| **CONST-09** | Secrets in AWS Secrets Manager (no env vars) |
| **CONST-10** | Idempotent pipeline (duplicate detection via signal_hash) |

### Security Hardening
- API key authentication (SHA-256 hashed)
- JWT authentication (HS256, 24-hour expiration)
- Role-based access control (Admin, Manager, Viewer)
- Rate limiting (per-tenant quotas)
- HMAC webhook signatures
- SQL injection prevention (Pydantic validation)
- XSS protection (CSP headers)

## 📦 Deployment

### AWS Infrastructure (Production)
- **Load Balancer**: Application Load Balancer (SSL/TLS termination)
- **API**: FastAPI on Auto Scaling Group (2-8 × t3.medium)
- **Workers**: Celery on CPU-optimized instances (2-8 × c5.xlarge)
- **Database**: RDS PostgreSQL Multi-AZ (db.t3.large)
- **Cache**: ElastiCache Redis Cluster (cache.t3.medium)
- **Storage**: S3 (documents), EFS (SQLite files)
- **Secrets**: AWS Secrets Manager + KMS

### Deployment Commands (To Be Implemented)
```bash
# Deploy to staging
./scripts/deploy.sh staging

# Deploy to production
./scripts/deploy.sh production

# Rollback to previous version
./scripts/rollback.sh production
```

See [`docs2/prdspecs/technical/01-architecture.md`](docs2/prdspecs/technical/01-architecture.md) Section 7 for complete deployment architecture.

## 🗺️ Roadmap

### Phase 0: Specification (✅ Complete)
- [x] Functional specifications (7 documents)
- [x] Technical architecture (C4 diagrams, data models)
- [x] API contracts (OpenAPI specifications)
- [x] Constitutional constraints
- [x] Human user authentication (JWT)
- [x] GDPR compliance (Janitor Service)
- [x] Feedback loop for disputes

### Phase 1: Core Platform (In Progress)
- [ ] Master Registry setup (PostgreSQL + Redis)
- [ ] Tenant Factory (SQLite + PostgreSQL provisioning)
- [ ] API authentication middleware (API key + JWT)
- [ ] Tenant-scoped database tables
- [ ] ONNX Runtime setup (nomic-embed-text-v1.5)
- [ ] Document processor + embedding generator
- [ ] TNCS Physics Engine (alignment calculation)
- [ ] Basic API endpoints (MVP)

### Phase 2: Dashboard & Visualization
- [ ] Next.js dashboard setup
- [ ] D3.js TNCS orbital diagram
- [ ] User authentication UI (login/logout)
- [ ] Alignment insights display
- [ ] Feedback loop UI (dispute submission)
- [ ] Webhook configuration UI

### Phase 3: Integration & Hardening
- [ ] Desktop Agent integration
- [ ] Salad API relay (audio transcription)
- [ ] Webhook delivery + retry logic
- [ ] Janitor Service (soft delete + GDPR erasure)
- [ ] Performance optimization (caching, indexing)
- [ ] Security audit + penetration testing

### Phase 4: Production Readiness
- [ ] AWS infrastructure deployment
- [ ] Load testing (1000+ tenants)
- [ ] Monitoring + alerting (CloudWatch, Sentry)
- [ ] Documentation (API reference, deployment guide)
- [ ] Beta user testing
- [ ] SOC 2 Type II compliance audit

## 🤝 Contributing

This is a proprietary project. External contributions are not accepted at this time.

For internal team members:
1. Branch from `main` with naming convention: `feature/{spec-id}-{description}`
2. Follow SPARC methodology for implementation
3. Ensure 90%+ test coverage
4. Submit PR with specification reference
5. Pass automated checks (tests, linting, type checking)
6. Require 2 approvals before merge

## 📄 License

**Proprietary**. All rights reserved.

This software is confidential and proprietary to Leapable, Inc. Unauthorized copying, distribution, modification, or use is strictly prohibited.

## 📞 Support

For internal team support:
- **Slack**: #leapable-platform
- **Email**: dev@leapable.com
- **Documentation**: [Internal Wiki](https://wiki.leapable.com)

---

**Built with Claude Code + SPARC Methodology**

*Privacy-first alignment tracking for modern organizations*
