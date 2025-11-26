# Decision Log

All architectural and implementation decisions made during the PRD-to-Specification phase, following the Constitutional Principles outlined in `constitution.md`.

---

## DEC-001: Embedding Model Selection
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #4 (Knowledge Engine Spec)
**Decision:** Use **nomic-embed-text-v1.5** (768 dimensions, 8192 token context) via ONNX Runtime

### Context
Server must generate embeddings to compare against Desktop Agent's embeddings for alignment scoring. Mathematical consistency requires identical model architecture.

### Options Considered
1. **OpenAI text-embedding-ada-002**
   - Pros: High quality, well-documented, 1536 dimensions
   - Cons: External API dependency, privacy concerns, $0.0001/1k tokens, dimension mismatch with Desktop Agent

2. **sentence-transformers/all-mpnet-base-v2**
   - Pros: Local deployment, 768 dims (matches Desktop Agent)
   - Cons: Only 512 token context (requires aggressive chunking)

3. **nomic-embed-text-v1.5** ⭐ SELECTED
   - Pros: 768 dims (exact match), 8192 token context, local ONNX, zero API costs, privacy-first
   - Cons: 1GB RAM footprint, requires ONNX Runtime setup

### Rationale
- **Mathematical Consistency:** Identical model = identical vectors → valid cosine similarity comparison
- **Privacy-First:** No external API calls (aligns with GDPR/HIPAA requirements)
- **Long Context:** 8192 tokens handles most documents without chunking (reduces preprocessing complexity)
- **Cost Efficiency:** Zero per-request costs (only infrastructure costs)
- **Desktop Agent Compatibility:** Same model used by Desktop Agent (verified from PRD)

### Consequences
- **Performance:** Embedding generation ~200ms per chunk (p95) on CPU
- **Infrastructure:** Server RAM requirement: +1GB for ONNX model
- **Compatibility Lock:** Cannot change model without breaking Desktop Agent alignment calculations
- **Optimization Opportunity:** Can quantize to FP16 (reduces to ~500MB with <2% accuracy loss)

### Related Tasks
- TASK-002: Knowledge engine implementation must include ONNX Runtime setup
- TASK-014: Integration tests must verify embedding dimension = 768

---

## DEC-002: Database Isolation Strategy
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #3 (Tenant Factory Spec)
**Decision:** **Database-per-tenant** architecture (PostgreSQL schema isolation OR SQLite file-per-tenant)

### Context
PRD mandates "databases MUST NOT share customer data tables" (Constitutional Principle #3). Need architectural pattern to enforce data isolation at database layer.

### Options Considered
1. **Shared Tables with tenant_id Column**
   - Pros: Simple connection pooling, easy cross-tenant analytics
   - Cons: High risk of query bugs exposing data across tenants (violates Constitution)

2. **Logical Separation in Single Database**
   - Pros: Single connection pool, easier backups
   - Cons: Still shares resources, complex access control, risky for compliance

3. **Physical Database Per Tenant** ⭐ SELECTED
   - PostgreSQL: Separate schema per tenant with dedicated role
   - SQLite: Separate file per tenant
   - Pros: Absolute data isolation, clear tenant boundaries, GDPR/HIPAA compliant
   - Cons: Connection pooling complexity, per-tenant migrations, complex cross-tenant queries

### Rationale
- **Constitutional Mandate:** "No shared customer data tables" (Principle #3) requires architectural enforcement
- **Compliance:** GDPR Article 32 (data segregation), HIPAA Technical Safeguards
- **PostgreSQL Schemas:** Provide enterprise-grade multi-tenancy with row-level security and dedicated roles
- **SQLite Files:** Enable zero-config SMB deployment (single-tenant mode)
- **Blast Radius:** Tenant corruption/deletion affects only that tenant's schema/file

### Consequences
- **Connection Pooling:** Must maintain pool per tenant (max 10 connections per tenant pool)
- **Migrations:** Alembic migrations run per tenant schema (async task)
- **Backups:** Per-tenant backup granularity (enables tenant-specific restore)
- **Analytics:** Cross-tenant reporting requires federation or ETL to data warehouse
- **Complexity:** TenantDBPool service must manage dynamic connection pools

### Related Tasks
- TASK-001: PostgreSQL setup with schema-per-tenant configuration
- TASK-002: Create tenant-scoped tables in isolated schemas
- TASK-003: SQLite support for SMB deployments
- TASK-005: TenantDBPool service implementation

---

## DEC-003: TNCS Physics Model
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #5 (TNCS Physics Spec)
**Decision:** **Orbital mechanics metaphor** with cosine similarity driving orbit radius

### Context
Need intuitive visualization of organizational alignment that C-suite executives can understand without technical background. PRD specifies "TNCS system" for alignment scoring.

### Options Considered
1. **Simple Percentage Alignment**
   - Pros: Easy to understand (e.g., "87% aligned")
   - Cons: Doesn't convey trajectory (improving vs declining), lacks visual metaphor

2. **Heatmap/Color Coding**
   - Pros: Visual, shows distribution
   - Cons: Static snapshot, doesn't show dynamics over time

3. **Orbital Mechanics Metaphor** ⭐ SELECTED
   - Sun = North Star (ideal MVV)
   - Employees = Planets orbiting at distance proportional to `1 - cosine_similarity`
   - Orbital velocity = Δ alignment over time (decay if negative)
   - Autonomy radius = Tolerance threshold for acceptable alignment
   - Pros: Intuitive physics metaphor, shows dynamics, visually compelling
   - Cons: Requires D3.js force simulation, adds computational overhead

### Rationale
- **Executive Communication:** "Your team is orbiting the North Star" resonates better than "82.3% embedding similarity"
- **Trajectory Visibility:** Orbital decay (negative velocity) flags declining alignment before crisis
- **Autonomy Concept:** Radius provides natural tolerance (planets can orbit at distance and still be "in system")
- **Visual Appeal:** D3.js force-directed graph creates engaging dashboard

### Consequences
- **Computational Cost:** Physics calculations add ~50ms overhead per alignment computation
- **Frontend Complexity:** Requires D3.js v7+ force simulation integration
- **User Education:** Metaphor requires training materials ("What does orbit radius mean?")
- **Real-time Updates:** WebSocket connection needed for live orbital updates

### Related Tasks
- TASK-TNCS: TNCS physics engine implementation (Phase 3)
- TASK-DASHBOARD: D3.js orbital visualization (Phase 4)

---

## DEC-004: Implementation Phases
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #11 (Task Decomposition)
**Decision:** **8 phases over 14-20 weeks** (Foundation → Document Processing → Physics → Dashboard → Relay → Webhooks → Testing → Deployment)

### Context
Project scope includes 6 functional components + infrastructure + testing. Need realistic timeline that balances speed with quality.

### Options Considered
1. **Big Bang (8 weeks, all components in parallel)**
   - Pros: Fastest to MVP
   - Cons: High integration risk, difficult to test incrementally

2. **Waterfall (24 weeks, strictly sequential)**
   - Pros: Minimal risk, thorough testing
   - Cons: Too slow for startup environment

3. **Phased Incremental (14-20 weeks)** ⭐ SELECTED
   - Phase 1: Foundation (4 weeks)
   - Phase 2: Document Processing (3 weeks)
   - Phase 3: TNCS Physics (3 weeks)
   - Phase 4: Dashboard (3 weeks)
   - Phase 5: Transcription Relay (1 week)
   - Phase 6: Webhooks (2 weeks)
   - Phase 7: Testing (2 weeks)
   - Phase 8: Deployment (2 weeks)
   - Pros: Incremental validation, clear milestones, manageable complexity
   - Cons: Requires disciplined sprint execution

### Rationale
- **Risk Mitigation:** Each phase delivers working software (can validate before next phase)
- **Foundation First:** Database + auth must be solid before building on top
- **Complexity Ordering:** Simple components (relay) after complex (TNCS physics)
- **Testing Phase:** Dedicated 2 weeks for hardening (not "test as you go" wishful thinking)
- **Buffer Time:** 14-20 week range accounts for unknowns (Salad API integration, ONNX quirks)

### Consequences
- **Milestone Pressure:** Each phase has fixed deliverable (demo to stakeholders)
- **Dependency Management:** Phase N+1 cannot start until Phase N passes integration tests
- **Resource Planning:** Need dedicated backend dev for full 20 weeks
- **Scope Creep Risk:** Must defer non-Phase-1 features to later phases (strict scope control)

### Related Tasks
- TASK-001 to TASK-015: Phase 1 tasks (Foundation)
- Phase 2-8 tasks: To be decomposed after Phase 1 completion

---

## DEC-005: API Authentication Strategy
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #10 (API Contracts Spec)
**Decision:** **Bearer token authentication** with tenant-scoped API keys (SHA-256 hashed in database)

### Context
Desktop Agent needs to authenticate API requests. Must be simple for client integration while maintaining security.

### Options Considered
1. **OAuth 2.0 Client Credentials Flow**
   - Pros: Industry standard, token expiration, refresh tokens
   - Cons: Complex for Desktop Agent (no web browser), requires token endpoint

2. **JWT Tokens**
   - Pros: Stateless, contains claims
   - Cons: Revocation difficult, requires key rotation strategy

3. **API Key (Bearer Token)** ⭐ SELECTED
   - Format: `Authorization: Bearer tv_live_32CharAlphanumeric`
   - Storage: SHA-256 hash in `tenant_api_keys` table
   - Scope: Tenant-level (one key per tenant)
   - Pros: Simple client integration, easy revocation, stateless validation
   - Cons: No built-in expiration (must implement rotation policy)

### Rationale
- **Desktop Agent Simplicity:** No OAuth dance, just send header
- **Security:** SHA-256 hashing prevents key exposure from database breach
- **Tenant Isolation:** Key maps to single tenant schema (enforces data isolation)
- **Revocation:** Delete row in `tenant_api_keys` table (instant invalidation)
- **Prefix Convention:** `tv_live_` prefix enables key scanning in logs (security monitoring)

### Consequences
- **Key Rotation:** Must implement rotation policy (recommend 90-day rotation)
- **Brute Force Risk:** Must implement rate limiting (100 req/min per tenant)
- **Logging:** API keys must be redacted in logs (log first 8 chars only: `tv_live_abc12345...`)
- **Key Distribution:** Must provide secure key delivery to customers (email encrypted PDF?)

### Related Tasks
- TASK-006: API key authentication middleware implementation
- TASK-007: Tenant context resolution from API key
- TASK-010: Rate limiting middleware (prevent brute force)

---

## DEC-006: Transcription Relay Simplification
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #7 (Transcription Relay Spec)
**Decision:** **Simple pass-through** to Salad API (no rate limiting, no batching, no retries)

### Context
PRD specifies "relay Desktop Agent audio to Salad API for transcription" but doesn't mandate additional complexity. Need to decide on added-value features.

### Options Considered
1. **Smart Relay (batching, retries, rate limiting)**
   - Pros: More resilient, could optimize Salad API costs
   - Cons: Adds complexity, not in PRD, Desktop Agent already handles retries

2. **Simple Pass-Through** ⭐ SELECTED
   - Desktop Agent → Server → Salad API → Server → Desktop Agent
   - No buffering, no retries, no rate limiting
   - Server logs request/response for observability
   - Pros: Minimal code, fails fast, clear responsibility (Desktop Agent owns retry logic)
   - Cons: No added resilience

### Rationale
- **YAGNI Principle:** PRD doesn't require smart relay features
- **Desktop Agent Responsibility:** Client already implements retry logic (don't duplicate)
- **Fail Fast:** If Salad API is down, Desktop Agent should know immediately (not masked by server retries)
- **Observability:** Server logs provide visibility without adding logic

### Consequences
- **Salad API Dependency:** Server uptime directly tied to Salad API uptime
- **No Buffering:** Can't smooth out Salad API rate limits (Desktop Agent handles)
- **Simple Implementation:** Relay endpoint = 1 file, ~100 LOC
- **Future Optimization:** Can add batching later if Salad API costs become issue

### Related Tasks
- TASK-RELAY: Transcription relay endpoint implementation (Phase 5)
- TASK-OBSERVABILITY: Logging for relay requests (Phase 1, TASK-013)

---

## DEC-007: Webhook Retry Strategy
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #8 (Webhook/Entanglement Spec)
**Decision:** **Exponential backoff with 3 retries** (1s, 5s, 25s), then dead-letter queue

### Context
Webhook delivery to customer endpoints can fail (network issues, endpoint downtime). Need retry policy that balances reliability with resource usage.

### Options Considered
1. **No Retries (fire-and-forget)**
   - Pros: Simple, no resource overhead
   - Cons: Customer misses events if endpoint temporarily down

2. **Infinite Retries**
   - Pros: Guarantees eventual delivery
   - Cons: Resource exhaustion, can't detect permanently dead endpoints

3. **Exponential Backoff (3 retries)** ⭐ SELECTED
   - Retry schedule: 1s, 5s, 25s (total 31s)
   - After 3 failures: Move to dead-letter queue (DLQ)
   - DLQ: Customer can reprocess via API endpoint
   - Pros: Balances reliability and resource usage, handles transient failures
   - Cons: 31s delay for persistent failures (acceptable for async webhooks)

### Rationale
- **Transient Failures:** Exponential backoff handles temporary network blips
- **Resource Limits:** 3 retries prevents infinite queue growth
- **Customer Control:** DLQ allows customer to reprocess failed events (audit trail)
- **Observability:** Retry count logged per event (can alert on high failure rates)

### Consequences
- **Redis Queue:** Requires persistent Redis queue (not in-memory)
- **Worker Process:** Background worker to process webhook queue
- **DLQ Storage:** PostgreSQL table to store failed events (retention: 7 days)
- **Customer API:** Endpoint to query/reprocess DLQ events

### Related Tasks
- TASK-011: Redis setup for webhook queue (Phase 1)
- TASK-WEBHOOK: Webhook engine with retry logic (Phase 6)

---

## DEC-008: Technology Stack
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #9 (Architecture Spec)
**Decision:** **FastAPI + SQLAlchemy + PostgreSQL + Redis + ONNX Runtime**

### Context
Need to select backend framework, ORM, database, cache, and ML runtime. Must balance developer productivity with performance.

### Options Considered

#### Web Framework
1. **Django REST Framework**
   - Pros: Batteries-included, admin panel, mature
   - Cons: Slower than async frameworks, heavyweight for API-only server

2. **FastAPI** ⭐ SELECTED
   - Pros: Async/await native, automatic OpenAPI docs, Pydantic validation, fast (Starlette + uvicorn)
   - Cons: Newer ecosystem (less mature than Django)

#### ORM
1. **Django ORM**
   - Pros: Mature, admin panel
   - Cons: Tied to Django, synchronous

2. **SQLAlchemy 2.0** ⭐ SELECTED
   - Pros: Async support, flexible, industry standard, Alembic migrations
   - Cons: Steeper learning curve than Django ORM

#### Database
1. **MySQL**
   - Pros: Widely used
   - Cons: Weaker JSON support, no schema-per-tenant feature

2. **PostgreSQL 15+** ⭐ SELECTED
   - Pros: Schema isolation (perfect for tenant-per-schema), JSON/JSONB support, pgvector extension (future), pgcrypto for encryption
   - Cons: Slightly more complex setup than MySQL

#### Cache/Queue
1. **In-memory Python queues**
   - Pros: Simple
   - Cons: Not distributed, lost on restart

2. **Redis 7+** ⭐ SELECTED
   - Pros: Distributed rate limiting, persistent queues, pub/sub for webhooks
   - Cons: Additional infrastructure dependency

#### ML Runtime
1. **TensorFlow Serving**
   - Pros: Enterprise-grade
   - Cons: Heavyweight for single model

2. **ONNX Runtime** ⭐ SELECTED
   - Pros: Lightweight, CPU-optimized, supports nomic-embed-text-v1.5, cross-platform
   - Cons: Less mature than TensorFlow ecosystem

### Rationale
- **FastAPI:** Async/await critical for I/O-bound operations (database, ONNX inference, webhook delivery)
- **SQLAlchemy:** Async ORM with Alembic migrations (tenant-scoped schema management)
- **PostgreSQL:** Schema-per-tenant native support (perfect for DEC-002 isolation strategy)
- **Redis:** Distributed rate limiting and webhook queue (horizontal scaling)
- **ONNX Runtime:** Matches nomic-embed-text-v1.5 deployment target (DEC-001)

### Consequences
- **Python 3.11+:** Required for async/await performance improvements
- **Async Discipline:** All I/O operations must use `await` (no blocking calls)
- **Migration Strategy:** Alembic migrations run per tenant schema (async task)
- **Infrastructure:** PostgreSQL + Redis + ONNX Runtime in production

### Related Tasks
- TASK-001: PostgreSQL setup
- TASK-008: FastAPI application bootstrap
- TASK-011: Redis setup

---

## DEC-009: Frontend Technology (Dashboard)
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #6 (Dashboard Spec)
**Decision:** **React 18 + D3.js v7 + TailwindCSS** (SPA with WebSocket for real-time updates)

### Context
Dashboard must display TNCS orbital visualization, alignment scores, and real-time updates. Need modern frontend stack.

### Options Considered
1. **Server-Side Rendered (SSR) with Jinja2 templates**
   - Pros: Simple, no build step
   - Cons: Poor UX for real-time updates, can't do D3.js physics simulation

2. **React SPA** ⭐ SELECTED
   - React 18 for UI
   - D3.js v7 for orbital force simulation
   - TailwindCSS for styling
   - WebSocket for real-time alignment updates
   - Pros: Rich interactivity, real-time updates, D3.js integration
   - Cons: Requires build step (Vite), more complex deployment

### Rationale
- **D3.js Requirement:** Orbital mechanics visualization requires D3.js force simulation (server rendering not feasible)
- **Real-time Updates:** WebSocket + React state management provides live orbital position updates
- **TailwindCSS:** Rapid prototyping without custom CSS (aligns with startup velocity needs)
- **Vite Build:** Fast build times, HMR for development productivity

### Consequences
- **Build Step:** Frontend requires `npm run build` (CI/CD must include build)
- **Static Hosting:** Can serve React build from S3 + CloudFront (separate from FastAPI server)
- **WebSocket Connection:** FastAPI server must implement WebSocket endpoint for real-time updates
- **CORS Configuration:** FastAPI must allow CORS for React dev server (localhost:5173)

### Related Tasks
- TASK-DASHBOARD: React dashboard implementation (Phase 4)
- TASK-WEBSOCKET: WebSocket endpoint for real-time updates (Phase 4)

---

## DEC-010: Error Handling & Observability
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #10 (API Contracts Spec)
**Decision:** **Structured logging (JSON) + Sentry (error tracking) + Prometheus metrics**

### Context
Need observability stack to debug production issues, track performance, and alert on errors.

### Options Considered
1. **Print statements + CloudWatch logs**
   - Pros: Simple
   - Cons: Unstructured, difficult to query, no error grouping

2. **Structured Logging + Sentry + Prometheus** ⭐ SELECTED
   - Logging: structlog (JSON format) → CloudWatch Logs
   - Errors: Sentry (error grouping, stack traces, release tracking)
   - Metrics: Prometheus (latency histograms, request counts, ONNX inference time)
   - Pros: Queryable logs, error grouping, performance dashboards
   - Cons: Additional services (Sentry paid tier if >5k events/month)

### Rationale
- **Structured Logging:** JSON format enables log querying (find all errors for tenant X)
- **Sentry:** Groups errors by stack trace (identify recurring issues)
- **Prometheus:** Histogram metrics for latency (p50, p95, p99 tracking)
- **Integration:** FastAPI middleware for automatic request/response logging

### Consequences
- **Sentry Setup:** Requires Sentry account + DSN configuration
- **Prometheus Exporter:** FastAPI must expose `/metrics` endpoint
- **Log Volume:** JSON logs larger than plain text (CloudWatch costs)
- **PII Redaction:** Must scrub API keys, email addresses from logs (GDPR compliance)

### Related Tasks
- TASK-013: Logging and observability setup (Phase 1)

---

## DEC-011: SQLite Support for SMB
**Date:** 2025-11-26
**Status:** ✅ Final
**Decision Maker:** Agent #3 (Tenant Factory Spec)
**Decision:** **Optional SQLite file-per-tenant** for single-tenant deployments (small businesses)

### Context
Some customers may want self-hosted deployment without PostgreSQL complexity. Need lightweight option.

### Options Considered
1. **PostgreSQL Only**
   - Pros: Single code path
   - Cons: High barrier for SMB self-hosting

2. **SQLite Support** ⭐ SELECTED
   - File-per-tenant: `tenant_{id}.db`
   - Same SQLAlchemy ORM (database-agnostic code)
   - Pros: Zero-config deployment, perfect for single-tenant SMB
   - Cons: Additional testing burden (test both PostgreSQL + SQLite)

### Rationale
- **SMB Market:** Small businesses want "docker run" simplicity (no PostgreSQL setup)
- **SQLAlchemy Abstraction:** ORM code works for both PostgreSQL and SQLite (minimal changes)
- **File Isolation:** SQLite files provide physical tenant isolation (aligns with DEC-002)
- **Optional Feature:** Default to PostgreSQL, SQLite opt-in via env var

### Consequences
- **Testing:** Integration tests must run against both databases
- **Migration Complexity:** Alembic migrations must support both dialects
- **Feature Parity:** Must test that SQLite FTS works for document search
- **Performance:** SQLite slower for >10k documents (acceptable for SMB)

### Related Tasks
- TASK-003: Implement SQLite support (Phase 1)

---

## DEC-012: Document Chunking Strategy
**Date:** 2025-11-26
**Status:** ✅ Final (implied from Knowledge Engine spec)
**Decision Maker:** Agent #4 (Knowledge Engine Spec)
**Decision:** **Recursive character splitting** with 1000 char chunks, 200 char overlap

### Context
Documents exceed 8192 token limit (nomic-embed-text-v1.5). Need chunking strategy that preserves semantic coherence.

### Options Considered
1. **Fixed-size chunking (no overlap)**
   - Pros: Simple
   - Cons: Breaks sentences mid-thought, poor retrieval quality

2. **Recursive character splitting** ⭐ SELECTED
   - 1000 character chunks
   - 200 character overlap (preserves context across boundaries)
   - Respect sentence boundaries (nltk sentence tokenizer)
   - Pros: Preserves semantic units, overlap improves retrieval
   - Cons: Variable chunk count per document

### Rationale
- **Semantic Coherence:** Sentence boundaries preserved (better retrieval)
- **Overlap:** 200 char overlap ensures context continuity
- **Token Budget:** 1000 chars ≈ 250 tokens (well under 8192 limit with safety margin)

### Consequences
- **Chunk Count:** Large documents (50 pages) → ~100 chunks → 100 embedding calls (~20s)
- **Storage:** Each chunk stored as separate row in `document_chunks` table
- **Retrieval:** Top-K search returns chunks (must link back to source document)

### Related Tasks
- TASK-002: Knowledge engine document processing (Phase 2)

---

## Summary of Decisions

| ID | Decision | Status | Impact |
|---|---|---|---|
| DEC-001 | nomic-embed-text-v1.5 for embeddings | ✅ Final | High - affects all ML features |
| DEC-002 | Database-per-tenant isolation | ✅ Final | Critical - constitutional mandate |
| DEC-003 | TNCS orbital mechanics metaphor | ✅ Final | High - core product differentiator |
| DEC-004 | 8 phases over 14-20 weeks | ✅ Final | Medium - timeline planning |
| DEC-005 | Bearer token API authentication | ✅ Final | High - security model |
| DEC-006 | Simple transcription relay | ✅ Final | Low - reduces complexity |
| DEC-007 | Exponential backoff (3 retries) | ✅ Final | Medium - webhook reliability |
| DEC-008 | FastAPI + SQLAlchemy + PostgreSQL | ✅ Final | Critical - tech stack |
| DEC-009 | React + D3.js + TailwindCSS | ✅ Final | High - dashboard UX |
| DEC-010 | Structured logging + Sentry | ✅ Final | Medium - observability |
| DEC-011 | SQLite support for SMB | ✅ Final | Low - optional feature |
| DEC-012 | Recursive chunking (1000 char) | ✅ Final | Medium - retrieval quality |

**Total Decisions:** 12
**Status:** All decisions finalized and ready for implementation
**Reversible Decisions:** DEC-006, DEC-011 (can change without breaking core architecture)
**Irreversible Decisions:** DEC-001, DEC-002, DEC-008 (architectural foundations)

---

**Next Review:** After Phase 1 completion (Week 4) - validate decisions against reality
