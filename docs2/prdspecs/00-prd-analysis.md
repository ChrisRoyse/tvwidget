# PRD Analysis: Leapable Web Platform
## Complete Requirements Extraction & Decomposition

**Document Version:** 1.0.0
**Analysis Date:** 2025-11-25
**Source PRD:** Leapable_PRD_Widget.md v1.1.0
**Analyst:** AI Requirements Extraction Agent

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [User Types](#user-types)
3. [User Journeys](#user-journeys)
4. [Functional Domains](#functional-domains)
5. [Requirements Extraction](#requirements-extraction)
6. [Non-Functional Requirements](#non-functional-requirements)
7. [Edge Cases](#edge-cases)
8. [Tech Stack & Constraints](#tech-stack--constraints)
9. [Data Models](#data-models)
10. [API Endpoints](#api-endpoints)
11. [Implementation Phases](#implementation-phases)

---

## 1. Executive Summary

The Leapable Web Platform is an enterprise culture intelligence platform that quantifies organizational alignment through semantic vector embeddings and physics-based visualizations. The system employs strict tenant isolation, privacy-first local embedding generation, and the True North Constellation System (TNCS) for orbital mechanics-based alignment visualization.

**Core Differentiators:**
- Multi-tenant architecture with complete database isolation (Tenant Factory pattern)
- Local ONNX embedding generation (nomic-embed-text-v1.5, 768 dims, 8192 token context)
- Physics-based alignment visualization (orbital mechanics metaphor)
- Zero external API dependencies for embeddings (privacy-first)
- Mathematical consistency between server and Desktop Agents (shared embedding model)

**Key Metrics:**
- 8,192 token context window (handles full documents without chunking)
- 768-dimensional embeddings (mathematical consistency with Desktop Agents)
- <200ms embedding generation target
- Support for SQLite (SMB) and PostgreSQL (Enterprise) backends

---

## 2. User Types

| User Type | Description | Permission Level | Context |
|-----------|-------------|------------------|---------|
| **Desktop Agent** | Automated client application running on employee devices | System-level API access | Records audio hashes, submits alignment signals, behavioral data |
| **Admin User** | Organization administrator configuring platform | Full tenant access | Manages MVV (Mission/Vision/Values), uploads documents, configures webhooks |
| **End User (Employee)** | Individual contributor viewing alignment | Read-only dashboard access | Views personal alignment dashboard, submits feedback on assessments |
| **Manager** | Team lead monitoring org unit alignment | Org unit read access + config | Configures autonomy radius, reviews team alignment trends |
| **Executive** | C-level viewing organizational insights | Cross-org unit read access | Views aggregate alignment metrics, constellation visualizations |
| **External System (CRM)** | Third-party system receiving webhook data | Webhook consumer | Receives alignment scores, risk alerts via Entanglement API |
| **Salad API** | External transcription service | Relay partner | Receives audio hashes for speech-to-text processing |

---

## 3. User Journeys

### 3.1 Admin: Company Knowledge Setup
**Trigger:** New organization onboarding
**Journey:**
1. Admin logs into Visioneering Studio
2. Uploads strategy documents (PDF, DOCX, MD)
3. System processes documents → extracts text → generates embeddings
4. Admin configures MVV weights (mission: 30%, vision: 30%, values: 40%)
5. System calculates North Star composite vector
6. Admin reviews vector explorer visualization

**Success Criteria:** North Star vector computed and stored in tenant DB
**Failure Scenarios:**
- Document format unsupported → show error + supported formats
- Embedding generation fails → retry with exponential backoff
- Token count exceeds 8192 → automatic chunking triggered

### 3.2 Desktop Agent: Alignment Signal Submission
**Trigger:** Agent captures communication event (email, meeting transcript)
**Journey:**
1. Agent generates local embedding of communication text
2. Agent submits embedding + metadata to Web Platform via API
3. Platform computes cosine similarity against North Star
4. Platform calculates orbital position (distance, velocity, decay)
5. Platform stores alignment insight in tenant DB
6. Platform checks if score triggers webhook (if configured)

**Success Criteria:** Insight stored, orbital position computed
**Failure Scenarios:**
- API rate limit exceeded → 429 response with retry-after header
- Invalid embedding dimensions → 400 validation error
- Tenant DB unavailable → queue for retry

### 3.3 Employee: Dashboard Viewing
**Trigger:** Employee accesses personal dashboard
**Journey:**
1. Employee authenticates via SSO/JWT
2. Platform retrieves employee's alignment insights (time-windowed)
3. Platform renders TNCS orbital visualization (employee as planet orbiting North Star)
4. Employee sees alignment score trend, velocity indicator
5. Employee optionally submits feedback on specific assessments

**Success Criteria:** Visualization rendered with <3s load time
**Failure Scenarios:**
- No alignment data → show "Insufficient data" placeholder
- Session expired → redirect to auth, preserve dashboard URL

### 3.4 Admin: Webhook Configuration (Entanglement)
**Trigger:** Admin wants CRM integration
**Journey:**
1. Admin navigates to Entanglement settings
2. Admin creates webhook endpoint with URL, auth token, trigger rules
3. Platform validates endpoint with test request
4. Platform stores webhook config in tenant DB
5. Future alignment scores matching rules trigger webhook POST

**Success Criteria:** Webhook successfully delivers test payload
**Failure Scenarios:**
- Invalid URL format → validation error
- Endpoint unreachable → show connectivity error
- Webhook delivery fails → retry with exponential backoff, log failure

### 3.5 System: Transcription Relay
**Trigger:** Desktop Agent submits audio hash
**Journey:**
1. Agent POSTs audio hash to `/v1/transcription/relay`
2. Platform validates request, extracts tenant context
3. Platform relays hash to Salad API with tenant metadata
4. Salad API processes audio → returns transcript
5. Platform forwards transcript to Desktop Agent
6. Desktop Agent generates embedding locally

**Success Criteria:** Transcript delivered to Agent
**Failure Scenarios:**
- Salad API timeout → return 504, Agent retries
- Audio hash malformed → 400 validation error

---

## 4. Functional Domains

Based on PRD analysis, the platform comprises **8 primary functional domains**:

### 4.1 **Tenant Management & Database Isolation**
- Tenant provisioning (SQLite for SMB, PostgreSQL for Enterprise)
- API key-based tenant resolution
- Database connection pooling per tenant
- Encryption key management

### 4.2 **Document Processing & Embedding Generation**
- Document upload & extraction (PDF, DOCX, MD, TXT)
- Semantic chunking (only if >8192 tokens)
- Local ONNX embedding generation (nomic-embed-text-v1.5)
- Vector storage in tenant-isolated database

### 4.3 **Alignment Computation & TNCS Physics**
- Cosine similarity calculation (communication vs North Star)
- Orbital position calculation (distance, velocity, decay)
- North Star composite vector generation
- Mission/Vision/Value centroid aggregation

### 4.4 **Dashboard & Visualization**
- TNCS orbital mechanics rendering (D3.js)
- Real-time alignment score display
- Historical trend analysis
- Autonomy radius threshold visualization

### 4.5 **Transcription Relay**
- Audio hash relay to Salad API
- Transcript routing back to Desktop Agent
- Error handling & retry logic

### 4.6 **Webhook & Integration Engine (Entanglement)**
- Webhook configuration & validation
- Rule-based trigger evaluation
- Async webhook delivery (Celery queue)
- Retry logic with exponential backoff

### 4.7 **Authentication & Authorization**
- API key authentication (X-API-Key header)
- JWT session management (for UI)
- Role-based access control (Admin, Manager, Employee)
- Tenant context injection middleware

### 4.8 **Monitoring & Analytics**
- Processing pipeline status tracking
- Embedding generation performance metrics
- Webhook delivery success rates
- Database query performance

---

## 5. Requirements Extraction

### 5.1 Tenant Management Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-TENANT-01** | Each tenant MUST have a dedicated isolated database (SQLite file or PostgreSQL schema) | MUST | §3.2, §4.2 |
| **REQ-TENANT-02** | Cross-tenant queries MUST be architecturally impossible | MUST | §3.2 |
| **REQ-TENANT-03** | Tenant Factory MUST provision new databases on signup | MUST | §4.2.1 |
| **REQ-TENANT-04** | SQLite databases MUST use sqlcipher encryption at rest | MUST | §4.2.2 |
| **REQ-TENANT-05** | PostgreSQL schemas MUST have dedicated roles with schema-only access | MUST | §4.2.2 |
| **REQ-TENANT-06** | API keys MUST encode tier and tenant_id prefix (format: lp_{tier}_{prefix}_{suffix}) | MUST | §5.1.1 |
| **REQ-TENANT-07** | Tenant metadata registry MUST NOT contain customer data | MUST | §3.2 |
| **REQ-TENANT-08** | Database encryption keys MUST be stored in secrets manager, never in code | MUST | §4.2.2 |
| **REQ-TENANT-09** | Tenant database connection strings MUST be encrypted at rest | MUST | §4.2.2 |
| **REQ-TENANT-10** | System MUST support organizational hierarchy: Tenant → SubTenant → OrgUnit | MUST | §4.1 |

### 5.2 Document Processing & Embedding Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-EMBED-01** | All embeddings MUST be generated locally using ONNX Runtime (CPU) | MUST | §3.1, §3.3 |
| **REQ-EMBED-02** | Embedding model MUST be nomic-embed-text-v1.5 (768 dims, 8192 tokens) | MUST | §3.1, §6.2.4 |
| **REQ-EMBED-03** | NO text data may be sent to external APIs for embedding generation | MUST | §3.3 |
| **REQ-EMBED-04** | Embeddings MUST be stored exclusively in tenant-isolated databases | MUST | §3.3 |
| **REQ-EMBED-05** | System MUST support PDF, DOCX, TXT, and Markdown document formats | MUST | §6.2.2 |
| **REQ-EMBED-06** | Documents <8192 tokens MUST be embedded as single chunks (no chunking) | MUST | §6.2.3 |
| **REQ-EMBED-07** | Documents >8192 tokens MUST be chunked with 200-token overlap | MUST | §6.2.3 |
| **REQ-EMBED-08** | Chunking MUST preserve semantic coherence (split by headers/paragraphs) | SHOULD | §6.2.3 |
| **REQ-EMBED-09** | Embedding generation MUST use "search_document:" prefix for optimal performance | SHOULD | §6.2.4 |
| **REQ-EMBED-10** | All embeddings MUST be L2-normalized to unit vectors | MUST | §6.2.4 |
| **REQ-EMBED-11** | Document processing MUST be asynchronous via Celery task queue | MUST | §6.2.1 |
| **REQ-EMBED-12** | Processing pipeline MUST be idempotent (stages can be retried) | MUST | §6.2.1 |
| **REQ-EMBED-13** | Document metadata MUST include extraction metadata (page count, author, etc.) | SHOULD | §6.2.2 |

### 5.3 TNCS Physics & Alignment Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-TNCS-01** | Alignment score MUST be cosine similarity between signal and North Star (0.0-1.0) | MUST | §7.1 |
| **REQ-TNCS-02** | Orbital distance MUST be calculated as `1 - cosine_similarity` | MUST | §7.1 |
| **REQ-TNCS-03** | North Star composite MUST be weighted centroid of mission (30%), vision (30%), values (40%) | MUST | §6.2.5 |
| **REQ-TNCS-04** | Weights for MVV components MUST be configurable per tenant | SHOULD | §6.2.5 |
| **REQ-TNCS-05** | Orbital velocity MUST be calculated as d(alignment_score)/dt over time window | MUST | §7.1 |
| **REQ-TNCS-06** | Orbital decay MUST be computed when distance is increasing | MUST | §7.1 |
| **REQ-TNCS-07** | Autonomy radius MUST be configurable per OrgUnit (default: 0.3) | MUST | §4.1.2, §7.1 |
| **REQ-TNCS-08** | System MUST store orbital position as JSONB {angle, distance, velocity} | MUST | §5.2.4 |
| **REQ-TNCS-09** | Value-specific alignment scores MUST be computed for each core value | SHOULD | §5.2.4 |
| **REQ-TNCS-10** | North Star vector MUST be recomputed when MVV weights change | MUST | §6.2.5 |

### 5.4 Dashboard & Visualization Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-DASH-01** | Dashboard MUST render TNCS orbital visualization using D3.js | MUST | §8, §6.1.1 |
| **REQ-DASH-02** | Visualization MUST show entities as planets orbiting North Star (Sun) | MUST | §7.0, §8 |
| **REQ-DASH-03** | Dashboard MUST display composite alignment score (0.0-1.0) | MUST | §5.2.4 |
| **REQ-DASH-04** | Dashboard MUST show alignment trend over configurable time window | SHOULD | §8 |
| **REQ-DASH-05** | Autonomy radius threshold MUST be visualized as orbital boundary | SHOULD | §7.1 |
| **REQ-DASH-06** | Initial dashboard load MUST complete <3 seconds on 3G | SHOULD | Appendix B |
| **REQ-DASH-07** | Dashboard MUST support real-time updates via WebSocket | SHOULD | §6.1.1 |
| **REQ-DASH-08** | Vector Explorer MUST support dimensionality reduction visualization | SHOULD | §6.1.1 |

### 5.5 Transcription Relay Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-RELAY-01** | System MUST accept audio hashes from Desktop Agents | MUST | §9 |
| **REQ-RELAY-02** | System MUST relay audio hashes to Salad API with tenant metadata | MUST | §9 |
| **REQ-RELAY-03** | System MUST route transcripts back to originating Desktop Agent | MUST | §9 |
| **REQ-RELAY-04** | Relay errors MUST be logged with full context for debugging | MUST | §9 |
| **REQ-RELAY-05** | Salad API timeouts (>30s) MUST return 504 to Desktop Agent | SHOULD | §9 |

### 5.6 Webhook & Entanglement Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-WEBHOOK-01** | Admins MUST be able to configure webhook endpoints (URL, auth, rules) | MUST | §10 |
| **REQ-WEBHOOK-02** | Webhook delivery MUST be asynchronous via Celery queue | MUST | §10 |
| **REQ-WEBHOOK-03** | Webhook payloads MUST include alignment scores, risk alerts, employee IDs | MUST | §10 |
| **REQ-WEBHOOK-04** | Failed webhook deliveries MUST retry with exponential backoff | MUST | §10 |
| **REQ-WEBHOOK-05** | Webhook configuration MUST support rule-based triggers (score thresholds) | SHOULD | §10 |
| **REQ-WEBHOOK-06** | System MUST validate webhook endpoints with test request on creation | SHOULD | §10 |
| **REQ-WEBHOOK-07** | Webhook delivery failures MUST be logged with HTTP response details | MUST | §10 |

### 5.7 Authentication & Authorization Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-AUTH-01** | All API endpoints MUST require X-API-Key header (except /health) | MUST | §5.1.2 |
| **REQ-AUTH-02** | API keys MUST be hashed (SHA-256) before database storage | MUST | §5.1.2 |
| **REQ-AUTH-03** | Tenant resolution middleware MUST inject tenant context into request | MUST | §5.1.2 |
| **REQ-AUTH-04** | Invalid API keys MUST return 401 Unauthorized | MUST | §5.1.2 |
| **REQ-AUTH-05** | UI sessions MUST use JWT with 24-hour expiration (configurable) | SHOULD | §11 |
| **REQ-AUTH-06** | System MUST support role-based access (Admin, Manager, Employee) | MUST | §2.1.2 |
| **REQ-AUTH-07** | Session tokens MUST be invalidated on logout | SHOULD | §11 |

### 5.8 Data Schema Domain

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| **REQ-SCHEMA-01** | company_profile table MUST store MVV text and computed vectors | MUST | §5.2.1 |
| **REQ-SCHEMA-02** | vector_definitions table MUST store chunked embeddings with source refs | MUST | §5.2.2 |
| **REQ-SCHEMA-03** | alignment_insights table MUST store cosine similarity results + orbital data | MUST | §5.2.4 |
| **REQ-SCHEMA-04** | feedback_loop table MUST store employee disputes on alignment assessments | MUST | §5.2.3 |
| **REQ-SCHEMA-05** | All vector fields MUST use VECTOR(768) type (pgvector/sqlite-vec) | MUST | §5.2.1 |
| **REQ-SCHEMA-06** | Vector similarity indexes MUST use ivfflat for performance | SHOULD | §5.2.1 |
| **REQ-SCHEMA-07** | alignment_insights MUST include signal_hash for deduplication | MUST | §5.2.4 |
| **REQ-SCHEMA-08** | All timestamps MUST be TIMESTAMP WITH TIME ZONE | MUST | §5.2.1 |

---

## 6. Non-Functional Requirements

### 6.1 Performance

| ID | Category | Requirement | Metric | Priority |
|----|----------|-------------|--------|----------|
| **NFR-PERF-01** | Embedding | Embedding generation MUST complete within 200ms per document (p95) | <200ms p95 | MUST |
| **NFR-PERF-02** | API | API response time MUST be <200ms (p95) for all endpoints | <200ms p95 | SHOULD |
| **NFR-PERF-03** | Dashboard | Initial dashboard load MUST complete <3s on 3G connection | <3s | SHOULD |
| **NFR-PERF-04** | Database | Database queries MUST complete <100ms (p95) | <100ms p95 | SHOULD |
| **NFR-PERF-05** | Batch Processing | Document processing pipeline MUST handle 100 docs/hour per tenant | 100 docs/hr | SHOULD |

### 6.2 Security

| ID | Category | Requirement | Priority |
|----|----------|-------------|----------|
| **NFR-SEC-01** | Encryption | All data at rest MUST be encrypted with AES-256 | MUST |
| **NFR-SEC-02** | Transport | All data in transit MUST use TLS 1.3 | MUST |
| **NFR-SEC-03** | Privacy | NO text data may be sent to external APIs for embedding | MUST |
| **NFR-SEC-04** | Isolation | Cross-tenant data access MUST be architecturally impossible | MUST |
| **NFR-SEC-05** | Secrets | Encryption keys MUST be managed via secrets manager (AWS KMS) | MUST |
| **NFR-SEC-06** | API Keys | API keys MUST be stored as SHA-256 hashes | MUST |
| **NFR-SEC-07** | Input Validation | All user input MUST be validated and sanitized | MUST |

### 6.3 Reliability

| ID | Category | Requirement | Priority |
|----|----------|-------------|----------|
| **NFR-REL-01** | Availability | System MUST maintain 99.9% uptime (excluding maintenance) | SHOULD |
| **NFR-REL-02** | Retry Logic | Failed operations MUST retry with exponential backoff | MUST |
| **NFR-REL-03** | Idempotency | Processing pipeline stages MUST be idempotent | MUST |
| **NFR-REL-04** | Graceful Degradation | System MUST degrade gracefully when external services fail | SHOULD |
| **NFR-REL-05** | Error Logging | All errors MUST be logged with full context to Sentry | MUST |

### 6.4 Scalability

| ID | Category | Requirement | Priority |
|----|----------|-------------|----------|
| **NFR-SCALE-01** | Concurrency | System MUST support 100 concurrent API requests per tenant | SHOULD |
| **NFR-SCALE-02** | Database Pool | Connection pool MUST scale to 5 connections + 10 overflow per tenant | SHOULD |
| **NFR-SCALE-03** | Async Queue | Celery workers MUST scale horizontally for batch processing | SHOULD |
| **NFR-SCALE-04** | Storage | System MUST support tenants with 10GB+ document storage | SHOULD |

### 6.5 Observability

| ID | Category | Requirement | Priority |
|----|----------|-------------|----------|
| **NFR-OBS-01** | Logging | All operations MUST log at appropriate levels (DEBUG/INFO/WARN/ERROR) | MUST |
| **NFR-OBS-02** | Metrics | System MUST track embedding generation time, API latency, queue depth | SHOULD |
| **NFR-OBS-03** | Error Tracking | All exceptions MUST be sent to Sentry with context | MUST |
| **NFR-OBS-04** | Health Checks | System MUST expose /health endpoint for uptime monitoring | MUST |

---

## 7. Edge Cases

### 7.1 Tenant Management Edge Cases

| ID | Scenario | Expected Behavior | Related Req |
|----|----------|-------------------|-------------|
| **EC-TENANT-01** | Tenant database provisioning fails mid-operation (schema created but migration fails) | Rollback schema creation, mark tenant as "provisioning_failed", retry with idempotency | REQ-TENANT-03 |
| **EC-TENANT-02** | API key matches multiple tenants due to hash collision | Reject API key generation, regenerate with new random suffix | REQ-TENANT-06 |
| **EC-TENANT-03** | Tenant downgrade from Enterprise (PostgreSQL) to Starter (SQLite) | Migrate data to SQLite file, verify data integrity, delete PostgreSQL schema | REQ-TENANT-01 |
| **EC-TENANT-04** | Connection pool exhausted for high-traffic tenant | Queue requests with timeout, return 503 Service Unavailable with retry-after header | NFR-SCALE-02 |

### 7.2 Document Processing Edge Cases

| ID | Scenario | Expected Behavior | Related Req |
|----|----------|-------------------|-------------|
| **EC-DOC-01** | PDF document is password-protected | Return 400 error "Document is encrypted and cannot be processed" | REQ-EMBED-05 |
| **EC-DOC-02** | Document text extraction yields empty string (scanned PDF) | Return 400 error "No extractable text found. Please upload text-based documents or use OCR." | REQ-EMBED-05 |
| **EC-DOC-03** | Document exceeds 50MB size limit | Return 413 Payload Too Large before processing | Appendix B |
| **EC-DOC-04** | Embedding model file missing/corrupted on server | Return 500 error, log critical alert, prevent new document uploads | REQ-EMBED-01 |
| **EC-DOC-05** | Document contains text in non-Latin script (Arabic, Chinese) | Process normally (nomic model supports multilingual), store as-is | REQ-EMBED-02 |
| **EC-DOC-06** | Document chunks exceed 8192 tokens even after chunking | Truncate to 8192 tokens with warning logged | REQ-EMBED-07 |

### 7.3 TNCS Physics Edge Cases

| ID | Scenario | Expected Behavior | Related Req |
|----|----------|-------------------|-------------|
| **EC-TNCS-01** | Employee has zero alignment signals (no data) | Display "Insufficient data" placeholder in dashboard, do not render orbital position | REQ-DASH-03 |
| **EC-TNCS-02** | Cosine similarity returns NaN due to zero-vector input | Log error, skip insight storage, alert monitoring | REQ-TNCS-01 |
| **EC-TNCS-03** | North Star vector undefined (no MVV configured) | Block alignment computation, return 400 to Desktop Agent with error message | REQ-TNCS-03 |
| **EC-TNCS-04** | Alignment score exactly 0.0 (orthogonal vectors) | Treat as valid, place entity at maximum orbital distance | REQ-TNCS-02 |
| **EC-TNCS-05** | Orbital velocity calculation requires >2 data points but only 1 exists | Set velocity to 0.0, log warning | REQ-TNCS-05 |

### 7.4 Webhook Edge Cases

| ID | Scenario | Expected Behavior | Related Req |
|----|----------|-------------------|-------------|
| **EC-WEBHOOK-01** | Webhook endpoint returns 500 Internal Server Error | Retry with exponential backoff (1s, 2s, 4s, 8s), log failure after 5 attempts | REQ-WEBHOOK-04 |
| **EC-WEBHOOK-02** | Webhook delivery takes >30s (timeout) | Cancel request, mark as failed, retry | REQ-WEBHOOK-04 |
| **EC-WEBHOOK-03** | Webhook URL becomes unreachable after initial validation | Continue retries, send admin alert after 10 consecutive failures | REQ-WEBHOOK-06 |
| **EC-WEBHOOK-04** | Webhook payload exceeds 1MB (massive JSON) | Truncate payload to summary, log warning | REQ-WEBHOOK-03 |

### 7.5 Authentication Edge Cases

| ID | Scenario | Expected Behavior | Related Req |
|----|----------|-------------------|-------------|
| **EC-AUTH-01** | API key sent in request body instead of X-API-Key header | Return 401 with message "API key must be provided in X-API-Key header" | REQ-AUTH-01 |
| **EC-AUTH-02** | Tenant database credentials rotated but connection pool still uses old creds | Invalidate cached pool entry, re-initialize with new credentials from secrets manager | REQ-TENANT-08 |
| **EC-AUTH-03** | Multiple concurrent requests from same API key | Allow concurrent requests (no rate limiting specified in PRD) | REQ-AUTH-01 |

---

## 8. Tech Stack & Constraints

### 8.1 Technology Stack (from PRD §3.1)

| Layer | Technology | Version | Rationale |
|-------|------------|---------|-----------|
| **Backend API** | Python with FastAPI | 3.11+ | Async I/O, native numpy/scipy for vector math |
| **Frontend** | Next.js (React) | 14+ (React 18) | SSR, API routes, bundle splitting |
| **Primary DB** | PostgreSQL | 15+ | Schema isolation, JSONB, pgvector extension |
| **Secondary DB** | SQLite | 3.40+ | Zero-config, file-level isolation for SMB |
| **Vector Store** | pgvector / sqlite-vec | Native | Embedded in tenant DB, no external deps |
| **Cache Layer** | Redis | 7+ | Session mgmt, rate limiting, pub/sub |
| **Task Queue** | Celery + Redis | Latest | Async document processing, webhooks |
| **ML Runtime** | ONNX Runtime | CPU | Local embedding generation |
| **Embedding Model** | nomic-embed-text-v1.5 | 768 dims, 8192 tokens | Privacy-first, matches Desktop Agent |

### 8.2 Architectural Constraints (from PRD §3.2, §3.3)

| Constraint ID | Constraint | Category | Enforceability |
|---------------|------------|----------|----------------|
| **CONST-01** | NO shared master tables may contain customer data | Database Isolation | MUST |
| **CONST-02** | Each tenant MUST receive dedicated SQLite file OR PostgreSQL schema | Database Isolation | MUST |
| **CONST-03** | Cross-tenant queries MUST be architecturally impossible | Database Isolation | MUST |
| **CONST-04** | ALL embeddings MUST be generated server-side using local ONNX model | Privacy | MUST |
| **CONST-05** | NO text data may be sent to external APIs for embedding | Privacy | MUST |
| **CONST-06** | Server and Desktop Agent MUST use identical embedding model (nomic-embed-text-v1.5) | Mathematical Consistency | MUST |
| **CONST-07** | All data at rest MUST be encrypted with AES-256 | Security | MUST |
| **CONST-08** | All data in transit MUST use TLS 1.3 | Security | MUST |
| **CONST-09** | Encryption keys MUST be stored in secrets manager (AWS KMS) | Security | MUST |
| **CONST-10** | Document processing pipeline MUST be idempotent | Reliability | MUST |

### 8.3 Anti-Patterns (Security & Architecture)

| Anti-Pattern | Reason | Enforcement |
|--------------|--------|-------------|
| ❌ Storing embeddings in shared vector database (Pinecone, Weaviate) | Violates tenant isolation | Code review, architecture audit |
| ❌ Sending text to OpenAI/Cohere APIs for embeddings | Violates privacy-first constraint | Code review, network policy |
| ❌ Storing encryption keys in environment variables | Security risk | Secrets manager enforcement |
| ❌ Using shared connection pool across tenants | Could leak data between tenants | Connection pool design review |
| ❌ Hardcoding MVV weights instead of per-tenant config | Prevents customization | Config validation tests |
| ❌ Synchronous document processing in API request | Blocks request, poor UX | Async queue requirement |
| ❌ Storing plaintext API keys in database | Security vulnerability | Hash enforcement via DB schema |

### 8.4 System Requirements (from Appendix C)

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| **RAM** | 4 GB available | 8 GB available |
| **Disk** | 1 GB for model | 2 GB total |
| **CPU** | 4 cores with AVX2 | 8+ cores |
| **Inference Time** | 200-500ms per embedding | 100-200ms |

### 8.5 Environment Variables (from Appendix B)

**Core Configuration:**
- `DATABASE_ADMIN_URL` - PostgreSQL admin connection string
- `SQLITE_DATA_DIR` - Path to SQLite database files
- `REDIS_URL` - Redis connection string

**External Services:**
- `SALAD_API_URL` - Salad transcription API endpoint
- `SALAD_API_KEY` - Salad API authentication key

**Embedding Model:**
- `EMBEDDING_MODEL_PATH` - Path to ONNX model file
- `EMBEDDING_MODEL_NAME` - Model identifier (nomic-ai/nomic-embed-text-v1.5)
- `EMBEDDING_DIMENSION` - 768
- `EMBEDDING_MAX_SEQ_LENGTH` - 8192

**Security:**
- `JWT_SECRET_KEY` - JWT signing key
- `ENCRYPTION_MASTER_KEY` - Master encryption key
- `AWS_KMS_KEY_ARN` - AWS KMS key ARN for secrets

**Feature Flags:**
- `ENABLE_WEBHOOK_ENGINE` - true/false
- `ENABLE_TRANSCRIPTION_RELAY` - true/false
- `MAX_DOCUMENT_SIZE_MB` - 50

**Observability:**
- `SENTRY_DSN` - Sentry error tracking DSN
- `LOG_LEVEL` - INFO/DEBUG/WARN/ERROR

---

## 9. Data Models

### 9.1 Organizational Hierarchy Models

**Tenant** (Level 1):
```python
{
    "tenant_id": "UUID",
    "name": "string",
    "slug": "string",  # URL-safe
    "db_type": "sqlite | postgresql",
    "db_connection_string": "encrypted_string",
    "tier": "starter | professional | enterprise",
    "created_at": "timestamp",
    "settings": "dict"
}
```

**SubTenant** (Level 2):
```python
{
    "subtenant_id": "UUID",
    "tenant_id": "UUID",  # FK to Tenant
    "name": "string",
    "north_star_vector_id": "UUID | null",  # Override parent MVV
    "settings": "dict"
}
```

**OrgUnit** (Level 3):
```python
{
    "orgunit_id": "UUID",
    "subtenant_id": "UUID",  # FK to SubTenant
    "name": "string",
    "manager_user_id": "UUID | null",
    "autonomy_radius": "float (default: 0.3)",
    "settings": "dict"
}
```

### 9.2 Tenant-Scoped Data Models

**company_profile** (§5.2.1):
- One record per tenant (singleton)
- Stores MVV text and computed vectors
- Fields: id, company_name, industry, employee_count_range, mission_statement, vision_statement, core_values (JSONB), mission_vector (VECTOR(768)), vision_vector (VECTOR(768)), values_vectors (JSONB), north_star_composite (VECTOR(768)), vector_weights (JSONB)

**vector_definitions** (§5.2.2):
- Many records per tenant (one per document chunk)
- Stores chunked embeddings with source references
- Fields: id, source_document_id (FK), chunk_index, chunk_text, embedding (VECTOR(768)), vector_type, value_association, confidence_score, created_at

**alignment_insights** (§5.2.4):
- High volume (one per assessed interaction)
- Stores cosine similarity results + TNCS orbital data
- Fields: id, employee_id, orgunit_id (FK), assessment_timestamp, composite_score, mission_alignment, vision_alignment, values_alignment (JSONB), signal_type, signal_hash, orbital_position (JSONB), decay_rate, is_disputed

**feedback_loop** (§5.2.3):
- Stores employee feedback/disputes on assessments
- Fields: id, insight_id (FK), employee_id, feedback_type, original_score, employee_assessment, context_provided, resolution_status, resolved_at

---

## 10. API Endpoints

Based on PRD §12.2, the following API endpoints are defined:

| Method | Endpoint | Description | Auth Required | Request Payload | Response |
|--------|----------|-------------|---------------|-----------------|----------|
| **POST** | `/v1/documents/upload` | Upload strategy document for processing | Yes (API Key) | Multipart form-data (file) | 201: {document_id, status, processing_job_id} |
| **GET** | `/v1/documents` | List uploaded documents with processing status | Yes | Query params: page, limit | 200: {documents: [], pagination} |
| **GET** | `/v1/documents/{id}/vectors` | Get vector chunks for a specific document | Yes | Path param: document_id | 200: {chunks: [{chunk_index, text, embedding, type}]} |
| **PUT** | `/v1/company/profile` | Update company MVV configuration & weights | Yes (Admin) | JSON: {mission, vision, values, weights} | 200: {profile, north_star_updated: bool} |
| **GET** | `/v1/company/north-star` | Get current North Star vector metadata | Yes | None | 200: {composite_vector, weights, component_centroids} |
| **POST** | `/v1/transcription/relay` | Submit audio hash for transcription relay | Yes | JSON: {audio_hash, metadata} | 202: {relay_job_id} |
| **GET** | `/v1/insights` | Query alignment insights (paginated) | Yes | Query: employee_id, orgunit_id, start_date, end_date, page, limit | 200: {insights: [], pagination} |
| **POST** | `/v1/insights` | Submit new alignment insight from Desktop Agent | Yes | JSON: {employee_id, embedding, signal_type, timestamp} | 201: {insight_id, alignment_score, orbital_position} |
| **POST** | `/v1/webhooks` | Create webhook configuration | Yes (Admin) | JSON: {url, auth_token, trigger_rules} | 201: {webhook_id, validation_status} |
| **GET** | `/v1/webhooks` | List configured webhooks | Yes (Admin) | None | 200: {webhooks: []} |
| **GET** | `/health` | Health check endpoint | No | None | 200: {status: "healthy"} |

---

## 11. Implementation Phases

### Phase 1: Foundation & Tenant Management
**Priority:** MUST
**Dependencies:** None
**Duration Estimate:** 2-3 weeks

**Tasks:**
1. Database schema design (PostgreSQL + SQLite variants)
2. Tenant Factory implementation (provisioning logic)
3. API key generation & authentication middleware
4. Tenant context injection & connection pooling
5. Health check endpoint

**Deliverables:**
- Tenant provisioning API functional
- API authentication working
- Database migrations written

### Phase 2: Document Processing & Embedding Engine
**Priority:** MUST
**Dependencies:** Phase 1 complete
**Duration Estimate:** 3-4 weeks

**Tasks:**
1. ONNX model integration (nomic-embed-text-v1.5)
2. Document extraction (PDF/DOCX/MD/TXT)
3. Semantic chunking logic
4. Embedding generation service
5. Celery task queue setup
6. North Star calculation algorithm
7. Visioneering Studio UI (document upload, status tracking)

**Deliverables:**
- `/v1/documents/upload` endpoint functional
- Background processing pipeline working
- North Star vector computation validated

### Phase 3: TNCS Physics & Alignment Computation
**Priority:** MUST
**Dependencies:** Phase 2 complete
**Duration Estimate:** 2-3 weeks

**Tasks:**
1. Cosine similarity computation service
2. Orbital position calculation (distance, velocity, decay)
3. `/v1/insights` POST endpoint (Desktop Agent submission)
4. Alignment insights storage
5. Time-series aggregation queries

**Deliverables:**
- Desktop Agents can submit embeddings
- Alignment scores computed correctly
- Insights queryable via API

### Phase 4: Dashboard & Visualization
**Priority:** SHOULD
**Dependencies:** Phase 3 complete
**Duration Estimate:** 3-4 weeks

**Tasks:**
1. D3.js TNCS orbital visualization
2. Dashboard layout (Next.js)
3. Authentication UI (JWT-based)
4. Real-time updates (WebSocket)
5. Historical trend charts
6. Vector explorer (dimensionality reduction viz)

**Deliverables:**
- Dashboard UI functional
- TNCS visualization rendering correctly
- SSR optimized for <3s load time

### Phase 5: Webhook Engine (Entanglement)
**Priority:** SHOULD
**Dependencies:** Phase 3 complete
**Duration Estimate:** 2 weeks

**Tasks:**
1. Webhook configuration API (`POST /v1/webhooks`)
2. Rule-based trigger evaluation
3. Celery async webhook delivery
4. Retry logic with exponential backoff
5. Webhook validation (test request)
6. Delivery logging & monitoring

**Deliverables:**
- Webhook configuration UI functional
- CRM integrations working
- Retry logic validated

### Phase 6: Transcription Relay
**Priority:** SHOULD
**Dependencies:** Phase 1 complete
**Duration Estimate:** 1 week

**Tasks:**
1. `/v1/transcription/relay` endpoint
2. Salad API integration
3. Error handling & timeout logic
4. Transcript routing back to Desktop Agent

**Deliverables:**
- Transcription relay functional
- Salad API integration tested

### Phase 7: Feedback Loop & Admin Tools
**Priority:** COULD
**Dependencies:** Phase 4 complete
**Duration Estimate:** 2 weeks

**Tasks:**
1. Feedback submission UI
2. Feedback loop table & queries
3. Admin review workflow
4. Disputed insights flagging

**Deliverables:**
- Employees can dispute assessments
- Admins can review feedback

### Phase 8: Observability & Monitoring
**Priority:** SHOULD
**Dependencies:** Phases 2-6 complete
**Duration Estimate:** 1-2 weeks

**Tasks:**
1. Sentry integration
2. Metrics collection (embedding time, API latency)
3. Dashboard for ops monitoring
4. Alerting rules (webhook failures, DB connection issues)

**Deliverables:**
- Error tracking operational
- Performance metrics visible
- Alerts configured

---

## Appendix: Requirements Traceability Matrix

| Functional Domain | # Requirements | Priority Breakdown | Related User Journeys |
|-------------------|----------------|--------------------|-----------------------|
| Tenant Management | 10 | 10 MUST | Admin: Onboarding |
| Document Processing | 13 | 9 MUST, 4 SHOULD | Admin: Knowledge Setup |
| TNCS Physics | 10 | 8 MUST, 2 SHOULD | Desktop Agent: Signal Submission |
| Dashboard | 8 | 4 MUST, 4 SHOULD | Employee: Dashboard Viewing |
| Transcription Relay | 5 | 3 MUST, 2 SHOULD | System: Relay |
| Webhook Engine | 7 | 5 MUST, 2 SHOULD | Admin: Webhook Config |
| Authentication | 7 | 5 MUST, 2 SHOULD | All Users |
| Data Schema | 8 | 7 MUST, 1 SHOULD | - |

**Total Requirements:** 68
**MUST-HAVE:** 51 (75%)
**SHOULD-HAVE:** 17 (25%)

---

*End of PRD Analysis Document*
