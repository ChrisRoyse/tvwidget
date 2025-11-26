# Technical Specification: System Architecture & Data Models

**Spec ID:** TECH-ARCH-01
**Version:** 1.0
**Status:** Approved
**Last Updated:** 2025-11-26
**Implements:**
- SPEC-TENANT (Tenant Factory & Database Isolation)
- SPEC-TNCS (TNCS Physics Engine)
- SPEC-DASHBOARD (Dashboard Visualization)
- SPEC-RELAY (Transcription Relay)
- SPEC-WEBHOOK (Entanglement API)

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [System Context (C4 Level 1)](#2-system-context-c4-level-1)
3. [Container Architecture (C4 Level 2)](#3-container-architecture-c4-level-2)
4. [Component Architecture (C4 Level 3)](#4-component-architecture-c4-level-3)
5. [Data Models](#5-data-models)
6. [Component Contracts](#6-component-contracts)
7. [Deployment Architecture](#7-deployment-architecture)
8. [Implementation Notes](#8-implementation-notes)

---

## 1. Architecture Overview

The Leapable Web Platform implements a **privacy-first, multi-tenant SaaS architecture** with strict database isolation and local AI processing. The system uses a **database-per-tenant** pattern where each customer receives a completely isolated data store (SQLite for SMB/Starter tier, PostgreSQL schema for Enterprise tier).

### 1.1 Core Architectural Principles

1. **Tenant Isolation by Design**: No shared customer data tables; architectural impossibility of cross-tenant queries
2. **Privacy-First AI**: All embeddings generated locally using ONNX Runtime (CPU-only); no external API calls
3. **Mathematical Consistency**: Server and Desktop Agents share identical embedding model (nomic-embed-text-v1.5, 768 dimensions)
4. **Async Processing**: Long-running operations (document processing, embeddings) handled by Celery workers
5. **Stateless API Servers**: Horizontal scalability via load balancing; session state in Redis

### 1.2 Technology Stack

| Layer | Technology | Version | Rationale |
|-------|------------|---------|-----------|
| **API Framework** | FastAPI | Latest | Native async, automatic OpenAPI docs, Pydantic validation |
| **Frontend** | Next.js (React 18) | 14+ | SSR for fast loads, API routes, React 18 concurrent rendering |
| **Primary DB (Enterprise)** | PostgreSQL + pgvector | 15+ | ACID compliance, schema isolation, native vector search |
| **Secondary DB (SMB)** | SQLite + sqlite-vec | 3.40+ | Zero-config, file-level isolation, embedded vector search |
| **Cache** | Redis | 7+ | Session storage, rate limiting, pub/sub |
| **Task Queue** | Celery + RabbitMQ | Latest | Reliable async processing with retry logic |
| **ML Runtime** | ONNX Runtime (CPU) | 1.16+ | Local embedding generation, no GPU dependency |
| **Embedding Model** | nomic-embed-text-v1.5 | 768 dims, 8192 tokens | Privacy-first, multilingual, matches Desktop Agents |

---

## 2. System Context (C4 Level 1)

```mermaid
graph TB
    subgraph External Actors
        DA[Desktop Agents<br/>Records audio/text signals]
        ADM[Admin Users<br/>Configure platform]
        EMP[Employees<br/>View dashboards]
        CRM[CRM Systems<br/>Receive webhooks]
        SALAD[Salad API<br/>Audio transcription]
    end

    subgraph Leapable Web Platform
        CORE[Core Platform<br/>FastAPI + Next.js<br/>Multi-tenant SaaS]
    end

    DA -->|HTTPS/JSON<br/>Submit embeddings| CORE
    ADM -->|HTTPS/UI<br/>Configure MVV| CORE
    EMP -->|HTTPS/UI<br/>View alignment| CORE
    CORE -->|HTTPS/Webhooks<br/>Alignment events| CRM
    CORE -->|HTTPS/JSON<br/>Relay audio hashes| SALAD
    SALAD -->|HTTPS/JSON<br/>Return transcripts| CORE

    CORE -->|Encrypted| DB[(Tenant Databases<br/>PostgreSQL/SQLite)]
    CORE -->|Encrypted| S3[(Document Storage<br/>S3)]

    style CORE fill:#4A90E2,color:#fff
    style DA fill:#7ED321,color:#fff
    style CRM fill:#F5A623,color:#fff
    style SALAD fill:#F5A623,color:#fff
```

### 2.1 External Actors

**Desktop Agents**
- **Protocol**: HTTPS with API key authentication (X-API-Key header)
- **Operations**: Submit alignment signals (embeddings), query alignment scores, relay audio hashes
- **Data Flow**: Agent → Platform (embeddings), Platform → Agent (alignment scores, transcripts)

**Admin Users**
- **Protocol**: HTTPS with JWT session tokens
- **Operations**: Upload MVV documents, configure webhooks, manage tenant settings
- **Data Flow**: Browser → Platform (documents, config), Platform → Browser (status, visualizations)

**CRM Systems**
- **Protocol**: HTTPS webhooks with HMAC signatures
- **Operations**: Receive alignment events, risk alerts, orbital decay notifications
- **Data Flow**: Platform → CRM (POST requests with JSON payloads)

**Salad API**
- **Protocol**: HTTPS with Bearer token authentication
- **Operations**: Transcribe audio from hashes
- **Data Flow**: Platform → Salad (audio hash), Salad → Platform (transcript)

---

## 3. Container Architecture (C4 Level 2)

```mermaid
graph TB
    subgraph Load Balancer
        LB[Nginx<br/>SSL Termination<br/>Rate Limiting]
    end

    subgraph Application Layer
        API1[FastAPI Instance 1<br/>Async API Server]
        API2[FastAPI Instance 2<br/>Async API Server]
        WEB[Next.js App<br/>SSR Dashboard]
    end

    subgraph Worker Layer
        CELERY1[Celery Worker 1<br/>Document Processing]
        CELERY2[Celery Worker 2<br/>Webhook Delivery]
    end

    subgraph Data Layer
        REDIS[Redis Cluster<br/>Cache + Queue]
        PGMASTER[(PostgreSQL Master<br/>Enterprise Tenants)]
        PGREPLICA[(PostgreSQL Replica<br/>Read-Only)]
        SQLITE[(SQLite Files<br/>SMB Tenants<br/>EFS Mount)]
        S3[(S3 Bucket<br/>Documents)]
    end

    subgraph AI/ML
        ONNX[ONNX Runtime<br/>Embedding Engine<br/>nomic-embed-text-v1.5]
    end

    LB --> API1
    LB --> API2
    LB --> WEB

    API1 --> REDIS
    API2 --> REDIS
    API1 --> PGMASTER
    API2 --> PGMASTER
    API1 --> PGREPLICA
    API2 --> PGREPLICA
    API1 --> SQLITE
    API2 --> SQLITE

    CELERY1 --> REDIS
    CELERY2 --> REDIS
    CELERY1 --> PGMASTER
    CELERY2 --> PGMASTER
    CELERY1 --> S3
    CELERY1 --> ONNX

    WEB --> API1
    WEB --> API2

    style LB fill:#E74C3C,color:#fff
    style API1 fill:#3498DB,color:#fff
    style API2 fill:#3498DB,color:#fff
    style WEB fill:#9B59B6,color:#fff
    style CELERY1 fill:#16A085,color:#fff
    style CELERY2 fill:#16A085,color:#fff
    style REDIS fill:#E67E22,color:#fff
    style ONNX fill:#2ECC71,color:#fff
```

### 3.1 Container Descriptions

**Load Balancer (Nginx)**
- SSL/TLS termination (TLS 1.3)
- Request routing (round-robin across API instances)
- Rate limiting (per-tenant quotas)
- Health check monitoring (`/health` endpoint)

**FastAPI Instances**
- Async web framework with Pydantic validation
- Tenant context middleware (extracts tenant_id from API key)
- Database connection pooling (5-20 connections per tenant)
- Stateless design (no local session storage)

**Next.js App**
- Server-side rendering for admin dashboard
- API proxy to FastAPI backend
- D3.js-based TNCS visualization
- Real-time updates via WebSocket

**Celery Workers**
- Queue 1 (High Priority): Document processing, embedding generation
- Queue 2 (Medium Priority): Webhook delivery
- Queue 3 (Low Priority): Analytics aggregation
- Retry logic with exponential backoff

**Redis Cluster**
- Cache: Session tokens (TTL: 24h), API key lookups (TTL: 5min), North Star composites (TTL: 1h)
- Queue: Celery task broker
- Pub/Sub: Real-time dashboard updates

**PostgreSQL (Enterprise)**
- Master: Read/write for tenant schemas
- Replica: Read-only queries for analytics
- pgvector extension: Cosine similarity search
- Connection pooling: 5 min, 20 max per tenant

**SQLite (SMB)**
- File-per-tenant: `{SQLITE_DATA_DIR}/tenant_{uuid}.db`
- sqlcipher encryption: AES-256
- sqlite-vec extension: Vector similarity search
- File permissions: 600 (owner read/write only)

**S3 Storage**
- Uploaded documents (PDF, DOCX, MD, TXT)
- Encryption at rest: AES-256
- Access: IAM role-based, pre-signed URLs for uploads

**ONNX Runtime**
- Model: nomic-embed-text-v1.5 (768 dims, 8192 tokens)
- Inference: CPU-only (no GPU dependency)
- Performance: <200ms per document chunk target
- Deployment: Model file at `/models/nomic-embed-text-v1.5-quantized.onnx`

---

## 4. Component Architecture (C4 Level 3)

```mermaid
graph TB
    subgraph API Gateway & Middleware
        GATEWAY[API Gateway<br/>FastAPI Router]
        TENANT_MW[TenantContext<br/>Middleware]
        AUTH_MW[Authentication<br/>Middleware]
        RATE_MW[RateLimiting<br/>Middleware]
    end

    subgraph Services
        TF[TenantFactory<br/>Provisioning]
        DP[DocumentProcessor<br/>Text Extraction]
        EG[EmbeddingGenerator<br/>ONNX Inference]
        TNCS[TNCSPhysicsEngine<br/>Alignment Calc]
        WE[WebhookEngine<br/>Event Delivery]
    end

    subgraph Repositories
        TR[TenantRepo<br/>DB Abstraction]
        DR[DocumentRepo<br/>DB Abstraction]
        IR[InsightRepo<br/>DB Abstraction]
    end

    subgraph External Integrations
        SALAD[SaladAPIClient<br/>Transcription]
        SECRETS[SecretsManager<br/>AWS KMS]
    end

    GATEWAY --> AUTH_MW
    AUTH_MW --> RATE_MW
    RATE_MW --> TENANT_MW
    TENANT_MW --> TF
    TENANT_MW --> DP
    TENANT_MW --> TNCS
    TENANT_MW --> WE

    TF --> TR
    DP --> DR
    DP --> EG
    TNCS --> IR
    TNCS --> EG

    TF --> SECRETS
    DP --> S3[(S3 Storage)]
    TENANT_MW --> SALAD
    WE --> CELERY[(Celery Queue)]

    style GATEWAY fill:#E74C3C,color:#fff
    style TF fill:#3498DB,color:#fff
    style EG fill:#2ECC71,color:#fff
    style TNCS fill:#9B59B6,color:#fff
    style WE fill:#F39C12,color:#fff
```

### 4.1 Middleware Components

**API Gateway (FastAPI Router)**
- Routes requests to appropriate endpoint handlers
- OpenAPI documentation generation
- Request/response validation via Pydantic

**Authentication Middleware**
- Validates `X-API-Key` header
- Hashes incoming key (SHA-256)
- Queries tenant registry for match
- Returns 401 if invalid

**Tenant Context Middleware**
- Extracts tenant_id from API key prefix
- Resolves tenant database connection
- Injects `request.state.tenant_id` and `request.state.db_session`
- Ensures all downstream queries are tenant-scoped

**Rate Limiting Middleware**
- Redis-backed rate limiting
- Per-tenant quotas: Enterprise (1000 req/min), SMB (100 req/min)
- Returns 429 with `Retry-After` header on limit exceeded

### 4.2 Service Layer Components

**TenantFactory**
- Provisions new tenant databases on signup
- Creates SQLite files (SMB) or PostgreSQL schemas (Enterprise)
- Runs Alembic migrations on new databases
- Generates API keys with format `lp_{tier}_{tenant_prefix}_{random_suffix}`
- Stores encryption keys in AWS Secrets Manager

**DocumentProcessor**
- Extracts text from PDF, DOCX, MD, TXT
- Performs semantic chunking (only if >8192 tokens)
- Validates document format and size (<50MB)
- Stores documents in S3 with tenant-scoped paths
- Queues embedding generation tasks

**EmbeddingGenerator**
- Loads ONNX model (nomic-embed-text-v1.5) on startup
- Generates 768-dimensional embeddings
- Adds "search_document:" prefix for optimal performance
- L2-normalizes all embeddings to unit vectors
- Caches embeddings in Redis (TTL: 24h, key: SHA-256 of text)

**TNCSPhysicsEngine**
- Computes cosine similarity: `(A · B) / (||A|| × ||B||)`
- Calculates orbital distance: `1 - cosine_similarity`
- Generates North Star composite: `w_m × mission + w_v × vision + w_val × values`
- Computes orbital velocity: `Δ(alignment_score) / Δt`
- Detects orbital decay (3 consecutive negative velocities)

**WebhookEngine**
- Evaluates trigger rules (score thresholds, decay alerts)
- Delivers webhooks via Celery async queue
- Implements retry logic: exponential backoff (1s, 2s, 4s, 8s, 16s, max 5 attempts)
- Generates HMAC signatures for payload verification
- Logs delivery status (success/failure/timeout)

---

## 5. Data Models

### 5.1 Central Registry (Master DB)

**Table: tenants**
```sql
CREATE TABLE tenants (
    tenant_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    db_type VARCHAR(20) NOT NULL CHECK (db_type IN ('sqlite', 'postgresql')),
    db_connection_string TEXT NOT NULL,  -- Encrypted with master key
    tier VARCHAR(20) NOT NULL CHECK (tier IN ('starter', 'professional', 'enterprise')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    settings JSONB DEFAULT '{}'::jsonb,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'provisioning', 'suspended', 'deleted')),

    -- Indexes
    INDEX idx_tenants_slug (slug),
    INDEX idx_tenants_status (status)
);

-- NO customer data allowed in this table (only metadata)
```

**Table: api_keys**
```sql
CREATE TABLE api_keys (
    api_key_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    key_hash VARCHAR(64) NOT NULL UNIQUE,  -- SHA-256 hash of API key
    key_prefix VARCHAR(50) NOT NULL,  -- lp_{tier}_{tenant_prefix}
    name VARCHAR(255),
    scopes TEXT[] DEFAULT ARRAY['read', 'write'],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_used_at TIMESTAMP WITH TIME ZONE,
    expires_at TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT TRUE,

    -- Indexes
    INDEX idx_api_keys_hash (key_hash),
    INDEX idx_api_keys_tenant (tenant_id)
);
```

**Table: users** (Master Registry - Human User Authentication)
```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(tenant_id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,  -- bcrypt hash
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL CHECK (role IN ('admin', 'manager', 'viewer')),

    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    email_verified BOOLEAN DEFAULT FALSE,
    last_login_at TIMESTAMP WITH TIME ZONE,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Indexes
    INDEX idx_users_email (email),
    INDEX idx_users_tenant (tenant_id),
    UNIQUE (tenant_id, email)  -- Email unique per tenant
);

-- NO customer data in this table, only authentication metadata
```

**Table: user_sessions** (Master Registry - JWT Session Management)
```sql
CREATE TABLE user_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    jwt_token_hash VARCHAR(64) NOT NULL,  -- SHA-256 hash of JWT
    refresh_token_hash VARCHAR(64) NOT NULL UNIQUE,  -- SHA-256 hash of refresh token

    -- Session metadata
    ip_address INET,
    user_agent TEXT,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,

    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_used_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Indexes
    INDEX idx_user_sessions_user (user_id),
    INDEX idx_user_sessions_token (jwt_token_hash),
    INDEX idx_user_sessions_refresh (refresh_token_hash),
    INDEX idx_user_sessions_expires (expires_at)
);
```

### 5.2 Tenant-Scoped DB Tables

**Table: company_profile**
```sql
CREATE TABLE company_profile (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_name VARCHAR(255) NOT NULL,
    industry VARCHAR(100),
    employee_count_range VARCHAR(50),

    -- Mission/Vision/Values Text
    mission_statement TEXT,
    vision_statement TEXT,
    core_values JSONB,  -- Array of {name: str, description: str}

    -- Computed Vectors (768 dimensions)
    mission_vector VECTOR(768),
    vision_vector VECTOR(768),
    values_vectors JSONB,  -- Map {value_name: VECTOR(768)}
    north_star_composite VECTOR(768),

    -- Configuration
    vector_weights JSONB DEFAULT '{"mission": 0.30, "vision": 0.30, "values": 0.40}'::jsonb,
    autonomy_radius_default FLOAT DEFAULT 0.3 CHECK (autonomy_radius_default BETWEEN 0.1 AND 0.9),
    north_star_version INTEGER DEFAULT 1,
    north_star_last_updated TIMESTAMP WITH TIME ZONE,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Singleton constraint: only one row per tenant database
    CONSTRAINT singleton_company_profile CHECK (id = id)
);

-- Vector similarity index
CREATE INDEX idx_company_profile_north_star ON company_profile
USING ivfflat (north_star_composite vector_cosine_ops)
WITH (lists = 100);
```

**Table: vector_definitions**
```sql
CREATE TABLE vector_definitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_document_id UUID NOT NULL,  -- FK to source_documents
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,

    -- Embedding Vector
    embedding VECTOR(768) NOT NULL,

    -- Metadata
    vector_type VARCHAR(50) CHECK (vector_type IN ('mission', 'vision', 'value', 'document', 'signal')),
    value_association VARCHAR(100),  -- Name of specific value if vector_type='value'
    confidence_score FLOAT CHECK (confidence_score BETWEEN 0.0 AND 1.0),

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Indexes
    INDEX idx_vector_definitions_document (source_document_id),
    INDEX idx_vector_definitions_type (vector_type)
);

-- Vector similarity index for semantic search
CREATE INDEX idx_vector_definitions_embedding ON vector_definitions
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

**Table: source_documents**
```sql
CREATE TABLE source_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    file_hash VARCHAR(64) NOT NULL,  -- SHA-256 of file content
    s3_key TEXT NOT NULL,

    -- Processing Status
    processing_status VARCHAR(20) DEFAULT 'pending'
        CHECK (processing_status IN ('pending', 'processing', 'completed', 'failed')),
    processing_job_id UUID,
    processing_error TEXT,

    -- Extraction Metadata
    text_content TEXT,
    extraction_metadata JSONB,  -- {page_count, author, created_date, etc.}
    token_count INTEGER,
    chunk_count INTEGER DEFAULT 0,

    uploaded_by UUID,
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processed_at TIMESTAMP WITH TIME ZONE,

    -- Indexes
    INDEX idx_source_documents_status (processing_status),
    INDEX idx_source_documents_hash (file_hash)
);
```

**Table: alignment_insights**
```sql
CREATE TABLE alignment_insights (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL,
    orgunit_id UUID,  -- FK to org_units (if org hierarchy enabled)

    -- Timestamp
    assessment_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Alignment Scores
    composite_score FLOAT NOT NULL CHECK (composite_score BETWEEN 0.0 AND 1.0),
    mission_alignment FLOAT CHECK (mission_alignment BETWEEN 0.0 AND 1.0),
    vision_alignment FLOAT CHECK (vision_alignment BETWEEN 0.0 AND 1.0),
    values_alignment JSONB,  -- Map {value_name: score}

    -- Signal Metadata
    signal_type VARCHAR(50) NOT NULL
        CHECK (signal_type IN ('email', 'meeting', 'document', 'chat', 'manual')),
    signal_hash VARCHAR(64) NOT NULL UNIQUE,  -- SHA-256 of signal content (deduplication)
    signal_summary TEXT,

    -- TNCS Orbital Position
    orbital_position JSONB NOT NULL,  -- {angle: float, distance: float, velocity: float}
    decay_rate FLOAT,
    north_star_version INTEGER NOT NULL,

    -- Feedback
    is_disputed BOOLEAN DEFAULT FALSE,
    dispute_reason TEXT,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Indexes
    INDEX idx_alignment_insights_employee (employee_id, assessment_timestamp DESC),
    INDEX idx_alignment_insights_orgunit (orgunit_id, assessment_timestamp DESC),
    INDEX idx_alignment_insights_signal_hash (signal_hash)
);
```

**Table: sub_tenants**
```sql
CREATE TABLE sub_tenants (
    subtenant_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    north_star_vector_id UUID,  -- NULL = inherit from parent tenant
    settings JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

**Table: org_units**
```sql
CREATE TABLE org_units (
    orgunit_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subtenant_id UUID REFERENCES sub_tenants(subtenant_id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    manager_user_id UUID,  -- References users.user_id in Master DB (cross-database FK)
    autonomy_radius FLOAT DEFAULT 0.3 CHECK (autonomy_radius BETWEEN 0.1 AND 0.9),
    settings JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Note: manager_user_id references users table in Master Registry
    -- Enforced via application logic (not database FK due to cross-database constraint)
    CONSTRAINT valid_manager CHECK (manager_user_id IS NULL OR manager_user_id::text ~ '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$')
);
```

**Table: webhook_configurations**
```sql
CREATE TABLE webhook_configurations (
    webhook_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    url TEXT NOT NULL,
    auth_token_hash VARCHAR(64),  -- SHA-256 hash of bearer token

    -- Trigger Rules
    trigger_rules JSONB NOT NULL,  -- {score_threshold: float, event_types: [str]}

    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    validation_status VARCHAR(20) DEFAULT 'pending'
        CHECK (validation_status IN ('pending', 'valid', 'invalid')),
    last_delivery_attempt TIMESTAMP WITH TIME ZONE,
    consecutive_failures INTEGER DEFAULT 0,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID,

    -- Indexes
    INDEX idx_webhook_configurations_active (is_active)
);
```

**Table: webhook_delivery_log**
```sql
CREATE TABLE webhook_delivery_log (
    delivery_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    webhook_id UUID NOT NULL REFERENCES webhook_configurations(webhook_id) ON DELETE CASCADE,

    -- Request
    payload JSONB NOT NULL,
    signature VARCHAR(128),

    -- Response
    http_status_code INTEGER,
    response_body TEXT,
    duration_ms INTEGER,

    -- Status
    delivery_status VARCHAR(20) NOT NULL
        CHECK (delivery_status IN ('pending', 'success', 'failed', 'timeout')),
    retry_count INTEGER DEFAULT 0,
    error_message TEXT,

    attempted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Indexes
    INDEX idx_webhook_delivery_webhook (webhook_id, attempted_at DESC),
    INDEX idx_webhook_delivery_status (delivery_status)
);
```

**Table: relay_jobs**
```sql
CREATE TABLE relay_jobs (
    relay_job_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    audio_hash VARCHAR(64) NOT NULL,

    -- Status
    status VARCHAR(20) DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),

    -- Response
    transcript TEXT,
    word_count INTEGER,
    confidence_score FLOAT CHECK (confidence_score BETWEEN 0.0 AND 1.0),
    language_detected VARCHAR(10),

    -- Error Handling
    error_code VARCHAR(50),
    error_message TEXT,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,

    -- Indexes
    INDEX idx_relay_jobs_hash_date (audio_hash, DATE(created_at)),
    INDEX idx_relay_jobs_status (status),

    -- Deduplication constraint
    UNIQUE (audio_hash, DATE(created_at))
);
```

**Table: feedback_loop** (Tenant-Scoped - Dispute Management)
```sql
CREATE TABLE feedback_loop (
    feedback_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    insight_id UUID NOT NULL REFERENCES alignment_insights(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL,

    -- Dispute Details
    dispute_reason TEXT NOT NULL,
    dispute_category VARCHAR(50) CHECK (dispute_category IN ('incorrect_signal', 'wrong_interpretation', 'outdated_north_star', 'technical_error')),
    proposed_correction TEXT,

    -- Processing Status
    status VARCHAR(20) DEFAULT 'pending'
        CHECK (status IN ('pending', 'under_review', 'accepted', 'rejected', 'resolved')),
    reviewer_user_id UUID,  -- References users.user_id in Master DB
    review_notes TEXT,
    resolution_action VARCHAR(50),  -- 'recalculate', 'update_north_star', 'no_action', 'manual_override'

    -- Timestamps
    submitted_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    resolved_at TIMESTAMP WITH TIME ZONE,

    -- Indexes
    INDEX idx_feedback_loop_insight (insight_id),
    INDEX idx_feedback_loop_employee (employee_id),
    INDEX idx_feedback_loop_status (status)
);
```

**Table: data_retention_log** (Tenant-Scoped - GDPR Compliance Tracking)
```sql
CREATE TABLE data_retention_log (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Deletion Details
    entity_type VARCHAR(50) NOT NULL CHECK (entity_type IN ('alignment_insight', 'relay_job', 'source_document', 'employee_record')),
    entity_id UUID NOT NULL,
    deletion_reason VARCHAR(50) NOT NULL CHECK (deletion_reason IN ('soft_delete_expiry', 'gdpr_erasure', 'tenant_termination', 'manual_deletion')),

    -- Soft Delete Tracking
    soft_deleted_at TIMESTAMP WITH TIME ZONE,
    hard_deleted_at TIMESTAMP WITH TIME ZONE,
    grace_period_days INTEGER DEFAULT 30,

    -- Audit
    deleted_by_user_id UUID,  -- References users.user_id in Master DB
    deletion_metadata JSONB,  -- Original record snapshot (anonymized)

    -- Timestamps
    logged_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Indexes
    INDEX idx_data_retention_entity (entity_type, entity_id),
    INDEX idx_data_retention_soft_delete (soft_deleted_at),
    INDEX idx_data_retention_hard_delete (hard_deleted_at)
);
```

---

## 6. Component Contracts

### 6.1 TenantFactory

```python
from typing import Literal
from pydantic import BaseModel

class TenantDBConfig(BaseModel):
    tenant_id: str
    db_type: Literal["sqlite", "postgresql"]
    connection_string: str  # Encrypted
    status: Literal["active", "provisioning_failed"]

class TenantFactory:
    """
    Provisions isolated databases for new tenants.

    Critical Requirements:
    - MUST create isolated database (SQLite file OR PostgreSQL schema)
    - MUST run Alembic migrations on new database
    - MUST generate API key with format lp_{tier}_{tenant_prefix}_{suffix}
    - MUST store encryption keys in AWS Secrets Manager
    - MUST complete within 30 seconds
    """

    async def provision_tenant(
        self,
        tenant_id: str,
        tier: Literal["starter", "professional", "enterprise"],
        tenant_name: str
    ) -> TenantDBConfig:
        """
        Provisions a new tenant database with migrations and encryption.

        Args:
            tenant_id: UUID of tenant (from registration)
            tier: Subscription tier determining DB type
            tenant_name: Display name for tenant

        Returns:
            TenantDBConfig with connection details

        Raises:
            ProvisioningError: If provisioning fails mid-operation
            TimeoutError: If provisioning exceeds 30 seconds

        Implementation:
            1. Determine DB type based on tier (starter → SQLite, enterprise → PostgreSQL)
            2. Create isolated database (call _provision_sqlite or _provision_postgresql)
            3. Run Alembic migrations (stamp head)
            4. Generate and store encryption key in Secrets Manager
            5. Create API key and hash (SHA-256) for storage
            6. Insert tenant record in master registry
        """
        pass

    async def _provision_sqlite(
        self,
        tenant_id: str,
        tenant_name: str
    ) -> TenantDBConfig:
        """
        Creates SQLite file with sqlcipher encryption.

        Steps:
            1. Create directory: {SQLITE_DATA_DIR}/tenant_{tenant_id}/
            2. Create database file: tenant_{tenant_id}.db
            3. Generate AES-256 encryption key
            4. Store key in Secrets Manager: tenant_{tenant_id}_encryption_key
            5. Run migrations: alembic upgrade head
            6. Set file permissions: chmod 600
        """
        pass

    async def _provision_postgresql(
        self,
        tenant_id: str,
        tenant_name: str
    ) -> TenantDBConfig:
        """
        Creates PostgreSQL schema with dedicated role.

        Steps:
            1. Connect to PostgreSQL as admin
            2. CREATE SCHEMA tenant_{tenant_id}
            3. CREATE ROLE tenant_{tenant_id}_role WITH PASSWORD random_password
            4. GRANT ALL ON SCHEMA tenant_{tenant_id} TO tenant_{tenant_id}_role
            5. REVOKE ALL ON SCHEMA public FROM tenant_{tenant_id}_role
            6. Enable pgvector extension: CREATE EXTENSION IF NOT EXISTS vector
            7. Run migrations in schema context
            8. Store role password in Secrets Manager: tenant_{tenant_id}_db_credentials
        """
        pass
```

### 6.2 EmbeddingGenerator

```python
import numpy as np
from typing import List

class TextChunk(BaseModel):
    chunk_id: str
    text: str
    chunk_index: int

class EmbeddingGenerator:
    """
    Generates 768-dimensional embeddings using local ONNX model.

    Critical Requirements:
    - MUST use nomic-embed-text-v1.5 model (768 dims, 8192 tokens)
    - MUST add "search_document:" prefix to text
    - MUST L2-normalize all output vectors
    - MUST NOT send text to external APIs
    - SHOULD complete <200ms per chunk (p95)
    """

    def __init__(self, model_path: str):
        """
        Loads ONNX model on initialization.

        Args:
            model_path: Absolute path to nomic-embed-text-v1.5-quantized.onnx

        Raises:
            FileNotFoundError: If model file doesn't exist
            RuntimeError: If ONNX Runtime fails to load model
        """
        pass

    async def generate_embeddings(
        self,
        chunks: List[TextChunk]
    ) -> List[np.ndarray]:
        """
        Generates embeddings for multiple text chunks (batch processing).

        Args:
            chunks: List of text chunks to embed

        Returns:
            List of numpy arrays, each shape (768,), L2-normalized

        Raises:
            ValueError: If any chunk exceeds 8192 tokens
            EmbeddingGenerationError: If ONNX inference fails

        Implementation:
            1. Prefix each text with "search_document: "
            2. Tokenize using GPT-2 tokenizer
            3. Validate token count <= 8192
            4. Run ONNX inference (batch if possible)
            5. L2-normalize: v = v / ||v||
            6. Return list of normalized vectors
        """
        pass

    async def generate_single(self, text: str) -> np.ndarray:
        """
        Generates embedding for single text (convenience method).

        Args:
            text: Input text (max 8192 tokens after tokenization)

        Returns:
            numpy array shape (768,), L2-normalized
        """
        pass

    def compute_centroid(
        self,
        embeddings: List[np.ndarray],
        weights: List[float] = None
    ) -> np.ndarray:
        """
        Computes weighted centroid of multiple embeddings.

        Args:
            embeddings: List of vectors (each shape 768,)
            weights: Optional weights (default: equal weighting)

        Returns:
            Centroid vector, shape (768,), L2-normalized

        Used for: North Star composite calculation
        """
        pass

    def cosine_similarity(
        self,
        vec_a: np.ndarray,
        vec_b: np.ndarray
    ) -> float:
        """
        Computes cosine similarity between two vectors.

        Args:
            vec_a: First vector (shape 768,)
            vec_b: Second vector (shape 768,)

        Returns:
            Cosine similarity in range [0.0, 1.0]

        Formula: cos(θ) = (A · B) / (||A|| × ||B||)

        Note: If vectors are L2-normalized, this simplifies to dot product
        """
        pass
```

### 6.3 TNCSPhysicsEngine

```python
from datetime import datetime
from typing import Optional

class AlignmentResult(BaseModel):
    alignment_score: float  # 0.0-1.0
    orbital_distance: float  # 1 - alignment_score
    orbital_position: dict  # {angle: float, distance: float, velocity: float}
    north_star_version: int

class TNCSPhysicsEngine:
    """
    Computes TNCS physics: alignment scores, orbital positions, velocity, decay.

    Critical Requirements:
    - MUST compute cosine similarity against North Star
    - MUST calculate orbital distance as 1 - similarity
    - MUST track velocity as d(score)/dt
    - MUST detect orbital decay (3 consecutive negative velocities)
    """

    async def compute_alignment_score(
        self,
        signal_embedding: np.ndarray,
        tenant_id: str
    ) -> AlignmentResult:
        """
        Computes alignment score for a submitted signal.

        Args:
            signal_embedding: 768-dim vector from Desktop Agent
            tenant_id: Tenant context for North Star lookup

        Returns:
            AlignmentResult with score and orbital position

        Raises:
            NorthStarUndefinedError: If North Star not configured
            ValueError: If embedding dimensions != 768

        Implementation:
            1. Retrieve North Star from company_profile (tenant DB)
            2. Validate North Star is not NULL
            3. Compute cosine_similarity(signal_embedding, north_star)
            4. Compute orbital_distance = 1 - cosine_similarity
            5. Query last 2 insights for velocity calculation
            6. Compute velocity = Δ(score) / Δt
            7. Check for orbital decay (3 consecutive negative velocities)
            8. Return AlignmentResult
        """
        pass

    async def calculate_orbital_velocity(
        self,
        employee_id: str,
        window_hours: int = 168  # 7 days
    ) -> float:
        """
        Calculates orbital velocity for an employee.

        Args:
            employee_id: Employee UUID
            window_hours: Time window for velocity calculation (default: 7 days)

        Returns:
            Velocity in alignment_score_change per second
            Positive = improving alignment (moving closer to North Star)
            Negative = orbital decay (moving away from North Star)

        Implementation:
            1. Query last 2 alignment_insights for employee within window
            2. If <2 insights, return 0.0 (insufficient data)
            3. Compute Δ(score) = score_t2 - score_t1
            4. Compute Δt = (timestamp_t2 - timestamp_t1) in seconds
            5. Return velocity = Δ(score) / Δt
        """
        pass

    def detect_orbital_decay(
        self,
        velocity_history: List[float]
    ) -> bool:
        """
        Detects orbital decay pattern (3 consecutive negative velocities).

        Args:
            velocity_history: List of recent velocities (most recent first)

        Returns:
            True if decay detected (3 consecutive negatives)

        Used for: Triggering retention alerts, webhook notifications
        """
        pass

    async def compute_north_star_composite(
        self,
        mission_embeddings: List[np.ndarray],
        vision_embeddings: List[np.ndarray],
        values_embeddings: List[np.ndarray],
        weights: dict = {"mission": 0.30, "vision": 0.30, "values": 0.40}
    ) -> np.ndarray:
        """
        Computes North Star composite vector from MVV embeddings.

        Args:
            mission_embeddings: List of mission document chunk embeddings
            vision_embeddings: List of vision document chunk embeddings
            values_embeddings: List of values document chunk embeddings
            weights: MVV weights (must sum to 1.0)

        Returns:
            North Star composite vector (768 dims, L2-normalized)

        Implementation:
            1. Compute mission_centroid = mean(mission_embeddings)
            2. Compute vision_centroid = mean(vision_embeddings)
            3. Compute values_centroid = mean(values_embeddings)
            4. North_Star = weights["mission"] × mission_centroid +
                            weights["vision"] × vision_centroid +
                            weights["values"] × values_centroid
            5. L2-normalize: North_Star = North_Star / ||North_Star||
            6. Store in company_profile.north_star_composite
            7. Increment company_profile.north_star_version
        """
        pass
```

### 6.4 WebhookEngine

```python
from typing import Literal

class WebhookPayload(BaseModel):
    event_type: Literal["alignment_score", "orbital_decay", "autonomy_violation"]
    employee_id: str
    alignment_score: float
    orbital_distance: float
    velocity: float
    timestamp: datetime

class WebhookEngine:
    """
    Delivers webhooks for alignment events to external CRM systems.

    Critical Requirements:
    - MUST deliver asynchronously via Celery
    - MUST retry with exponential backoff (5 attempts max)
    - MUST generate HMAC signature for payload verification
    - MUST log all delivery attempts
    """

    async def trigger_webhook(
        self,
        webhook_id: str,
        payload: WebhookPayload
    ) -> None:
        """
        Triggers webhook delivery (queues Celery task).

        Args:
            webhook_id: UUID of webhook configuration
            payload: Event payload to deliver

        Implementation:
            1. Query webhook_configurations for URL, auth token, rules
            2. Evaluate trigger rules (e.g., score_threshold)
            3. If triggered, queue Celery task: deliver_webhook.delay(webhook_id, payload)
        """
        pass

    @celery_app.task(bind=True, max_retries=5)
    def deliver_webhook(
        self,
        webhook_id: str,
        payload: dict
    ) -> None:
        """
        Celery task: Delivers webhook with retry logic.

        Args:
            webhook_id: UUID of webhook configuration
            payload: JSON-serializable event data

        Retry Strategy:
            - Attempt 1: Immediate
            - Attempt 2: 1s delay
            - Attempt 3: 2s delay
            - Attempt 4: 4s delay
            - Attempt 5: 8s delay
            - After 5 failures: Mark webhook as failed, alert admin

        Implementation:
            1. Retrieve webhook URL and auth_token from webhook_configurations
            2. Generate HMAC signature: HMAC-SHA256(payload, auth_token)
            3. POST to webhook URL with headers:
               - Content-Type: application/json
               - X-Webhook-Signature: {hmac_signature}
               - X-Webhook-ID: {webhook_id}
            4. Timeout: 30 seconds
            5. If status_code in [200, 201, 202]: Success
            6. If status_code in [429, 500, 502, 503, 504]: Retry with backoff
            7. If status_code in [400, 401, 403, 404]: Do not retry (client error)
            8. Log delivery attempt in webhook_delivery_log
        """
        pass
```

---

## 7. Deployment Architecture

```mermaid
graph TB
    subgraph Internet
        USERS[Users/Agents]
    end

    subgraph AWS Region us-east-1
        subgraph VPC
            subgraph Public Subnet
                ALB[Application Load Balancer<br/>SSL/TLS Termination]
            end

            subgraph Private Subnet - Application
                ASG[Auto Scaling Group<br/>FastAPI Instances<br/>t3.medium × 2-4]
                NEXT[Next.js Instance<br/>t3.small]
            end

            subgraph Private Subnet - Workers
                CELERY_ASG[Celery Workers<br/>c5.xlarge × 2-4<br/>CPU-optimized for ONNX]
            end

            subgraph Private Subnet - Data
                RDS[(RDS PostgreSQL<br/>db.t3.large<br/>Multi-AZ)]
                REDIS_CLUSTER[(ElastiCache Redis<br/>cache.t3.medium<br/>Cluster Mode)]
                EFS[(EFS Mount<br/>SQLite Files)]
            end
        end

        subgraph Storage
            S3[(S3 Bucket<br/>Documents<br/>Encrypted at Rest)]
        end

        subgraph Secrets
            SECRETS[AWS Secrets Manager<br/>Encryption Keys<br/>DB Credentials]
            KMS[AWS KMS<br/>Master Encryption Key]
        end

        subgraph Observability
            CW[CloudWatch Logs]
            SENTRY[Sentry<br/>Error Tracking]
        end
    end

    USERS -->|HTTPS| ALB
    ALB -->|HTTP| ASG
    ALB -->|HTTP| NEXT

    ASG -->|Read/Write| RDS
    ASG -->|Cache| REDIS_CLUSTER
    ASG -->|Read/Write| EFS
    ASG -->|Upload| S3

    CELERY_ASG -->|Queue| REDIS_CLUSTER
    CELERY_ASG -->|Read/Write| RDS
    CELERY_ASG -->|Read| S3
    CELERY_ASG -->|ONNX Inference| CELERY_ASG

    ASG -->|Get Secrets| SECRETS
    CELERY_ASG -->|Get Secrets| SECRETS
    SECRETS -->|Encrypt| KMS

    ASG -->|Logs| CW
    CELERY_ASG -->|Logs| CW
    ASG -->|Errors| SENTRY

    style ALB fill:#E74C3C,color:#fff
    style ASG fill:#3498DB,color:#fff
    style CELERY_ASG fill:#16A085,color:#fff
    style RDS fill:#9B59B6,color:#fff
    style S3 fill:#F39C12,color:#fff
    style SECRETS fill:#E67E22,color:#fff
```

### 7.1 Infrastructure Components

**Application Load Balancer**
- SSL certificate: AWS Certificate Manager
- HTTP → HTTPS redirect
- Health check: `/health` endpoint (30s interval)
- Sticky sessions: Cookie-based (24h TTL)

**Auto Scaling Group (FastAPI)**
- Instance type: `t3.medium` (2 vCPU, 4 GB RAM)
- Scaling policy: Target CPU 70%
- Min: 2 instances, Max: 8 instances
- AMI: Amazon Linux 2 with Docker
- Launch config: Pull FastAPI image from ECR

**Celery Workers**
- Instance type: `c5.xlarge` (4 vCPU, 8 GB RAM, CPU-optimized)
- ONNX model pre-loaded on instance startup
- Scaling policy: Queue depth (>100 messages → scale up)
- Min: 2 workers, Max: 8 workers

**RDS PostgreSQL**
- Instance: `db.t3.large` (2 vCPU, 8 GB RAM)
- Multi-AZ: Enabled (automatic failover)
- Storage: 100 GB SSD (gp3), auto-scaling to 500 GB
- Backups: Daily automated, 7-day retention
- Encryption: AES-256 at rest

**ElastiCache Redis**
- Node: `cache.t3.medium` (2 vCPU, 3.22 GB RAM)
- Cluster mode: Enabled (3 shards, 2 replicas per shard)
- Encryption: In-transit and at-rest
- Eviction policy: `allkeys-lru`

**EFS (Elastic File System)**
- Performance mode: General Purpose
- Throughput mode: Bursting
- Encryption: AES-256 at rest
- Mount target: In each AZ for high availability
- Use case: SQLite database files for SMB tenants

**S3 Bucket**
- Storage class: Standard
- Encryption: SSE-KMS (Server-Side Encryption with KMS)
- Versioning: Enabled (accidental delete protection)
- Lifecycle policy: Move to Glacier after 90 days

**AWS Secrets Manager**
- Automatic rotation: Every 90 days
- Secrets stored:
  - Tenant database encryption keys
  - PostgreSQL role passwords
  - JWT secret key
  - Salad API key
  - Webhook auth tokens (hashed)

### 7.2 Network Configuration

**VPC CIDR:** `10.0.0.0/16`

**Subnets:**
- Public Subnet A: `10.0.1.0/24` (us-east-1a) - Load Balancer
- Private Subnet A: `10.0.10.0/24` (us-east-1a) - Application Tier
- Private Subnet B: `10.0.11.0/24` (us-east-1b) - Application Tier
- Private Subnet C: `10.0.20.0/24` (us-east-1a) - Data Tier
- Private Subnet D: `10.0.21.0/24` (us-east-1b) - Data Tier

**Security Groups:**
- `sg-alb`: Inbound 443 (HTTPS) from 0.0.0.0/0, Outbound to `sg-app`
- `sg-app`: Inbound 8000 from `sg-alb`, Outbound to `sg-data`, `sg-redis`
- `sg-workers`: Inbound none, Outbound to `sg-data`, `sg-redis`, S3
- `sg-data`: Inbound 5432 (PostgreSQL) from `sg-app`, `sg-workers`
- `sg-redis`: Inbound 6379 from `sg-app`, `sg-workers`

**NAT Gateway:** Provides internet access for private subnets (for external API calls like Salad)

---

## 8. Implementation Notes

### 8.1 ONNX Model Deployment

**Model Path:** `/models/nomic-embed-text-v1.5-quantized.onnx`

**Model Loading:**
```python
import onnxruntime as ort

session = ort.InferenceSession(
    "/models/nomic-embed-text-v1.5-quantized.onnx",
    providers=["CPUExecutionProvider"]  # CPU-only (no GPU)
)
```

**Performance Optimization:**
- Quantized model (INT8): 4x smaller, 2x faster inference
- Batch inference: Process multiple documents in single forward pass
- Model caching: Load once on worker startup (not per-request)
- Thread pool: 4 threads for ONNX Runtime (matches CPU cores)

### 8.2 Database Connection Pooling

**SQLAlchemy Configuration:**
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

# Per-tenant engine cache (in-memory)
tenant_engines = {}

def get_tenant_engine(tenant_id: str, connection_string: str):
    if tenant_id not in tenant_engines:
        engine = create_async_engine(
            connection_string,
            pool_size=5,  # Minimum connections
            max_overflow=15,  # Maximum 20 total connections
            pool_pre_ping=True,  # Verify connections before use
            pool_recycle=3600,  # Recycle connections after 1 hour
            echo=False  # Set to True for query debugging
        )
        tenant_engines[tenant_id] = engine
    return tenant_engines[tenant_id]
```

**Connection String Format:**
- **PostgreSQL:** `postgresql+asyncpg://tenant_{uuid}_role:password@host:5432/postgres?options=-c%20search_path%3Dtenant_{uuid}`
- **SQLite:** `sqlite+aiosqlite:///data/tenant_{uuid}.db?uri=true&encryption_key={aes_key}`

### 8.3 Celery Task Configuration

**Queue Configuration:**
```python
# celeryconfig.py
broker_url = "redis://redis-cluster:6379/0"
result_backend = "redis://redis-cluster:6379/1"

task_queues = {
    "high_priority": {"routing_key": "high"},  # Document processing, embeddings
    "medium_priority": {"routing_key": "medium"},  # Webhook delivery
    "low_priority": {"routing_key": "low"}  # Analytics aggregation
}

task_default_queue = "medium_priority"
task_default_exchange_type = "topic"
task_acks_late = True  # Acknowledge task after completion (not on receipt)
worker_prefetch_multiplier = 4  # Fetch 4 tasks at a time per worker
```

**Task Retry Configuration:**
```python
from celery import Task

class BaseTaskWithRetry(Task):
    autoretry_for = (ConnectionError, TimeoutError)
    retry_kwargs = {"max_retries": 5}
    retry_backoff = True  # Exponential backoff
    retry_backoff_max = 600  # Max 10 minutes
    retry_jitter = True  # Add random jitter to prevent thundering herd
```

### 8.4 Caching Strategy

**Redis Key Patterns:**
- `api_key:{hash}` → tenant_id (TTL: 5 minutes)
- `north_star:{tenant_id}` → North Star vector (TTL: 1 hour)
- `embedding:{text_hash}` → embedding vector (TTL: 24 hours)
- `session:{token}` → session data (TTL: 24 hours)

**Cache Invalidation:**
- North Star cache: Invalidate on MVV update or weight change
- Embedding cache: LRU eviction (auto)
- Session cache: Invalidate on logout

### 8.5 Security Implementation

**Encryption at Rest (SQLite):**
```python
from sqlcipher3 import dbapi2 as sqlite

conn = sqlite.connect("tenant_{uuid}.db")
encryption_key = get_secret("tenant_{uuid}_encryption_key")
conn.execute(f"PRAGMA key = '{encryption_key}'")
conn.execute("PRAGMA cipher_page_size = 4096")
conn.execute("PRAGMA kdf_iter = 64000")
```

**Encryption at Rest (PostgreSQL):**
- RDS encryption enabled (AWS-managed keys)
- Connection strings encrypted with master key before storage
- pgcrypto extension for field-level encryption if needed

**TLS Configuration:**
```nginx
# Nginx config
ssl_protocols TLSv1.3;
ssl_ciphers 'ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384';
ssl_prefer_server_ciphers on;
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 10m;
```

### 8.6 Observability Implementation

**Structured Logging:**
```python
import structlog

logger = structlog.get_logger()

logger.info(
    "alignment_computed",
    tenant_id=tenant_id,
    employee_id=employee_id,
    alignment_score=0.85,
    north_star_version=2,
    duration_ms=150
)
```

**Metrics (Prometheus):**
```python
from prometheus_client import Counter, Histogram

embedding_duration = Histogram(
    "embedding_generation_seconds",
    "Time to generate embeddings",
    buckets=[0.05, 0.1, 0.2, 0.5, 1.0]
)

api_requests = Counter(
    "api_requests_total",
    "Total API requests",
    ["method", "endpoint", "status_code", "tenant_id"]
)
```

**Error Tracking (Sentry):**
```python
import sentry_sdk

sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    environment=os.getenv("ENVIRONMENT"),
    traces_sample_rate=0.1,  # 10% of transactions
    profiles_sample_rate=0.1
)

# Automatic exception capture
try:
    result = await compute_alignment(signal_embedding, tenant_id)
except Exception as e:
    sentry_sdk.capture_exception(e)
    raise
```

### 8.7 Migration Strategy

**Alembic Configuration:**
```python
# alembic/env.py
from sqlalchemy import engine_from_config, pool

def run_migrations_for_tenant(tenant_id: str, connection_string: str):
    """Run migrations on a specific tenant database."""
    config = context.config
    config.set_main_option("sqlalchemy.url", connection_string)

    with engine.begin() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table=f"alembic_version_tenant_{tenant_id}"  # Tenant-specific version tracking
        )

        with context.begin_transaction():
            context.run_migrations()
```

**Migration Workflow:**
1. Create migration: `alembic revision --autogenerate -m "Add webhook_configurations table"`
2. Review generated migration in `alembic/versions/`
3. Test on dev database
4. Deploy to staging
5. Run on all tenant databases: Iterate through `tenants` table, call `run_migrations_for_tenant()`
6. Verify all tenants at same schema version

### 8.8 Constitution Compliance

This architecture implements all constraints from `constitution.md`:

| Constraint | Implementation |
|------------|----------------|
| **CONST-01** (No shared customer data) | Master registry contains ONLY tenant metadata (tenant_id, tier, created_at) |
| **CONST-02** (Database-per-tenant) | SQLite file per SMB tenant, PostgreSQL schema per Enterprise tenant |
| **CONST-03** (Architecturally impossible cross-tenant queries) | PostgreSQL roles limited to single schema, SQLite files isolated |
| **CONST-04** (Local embedding generation) | ONNX Runtime on Celery workers, no external API calls |
| **CONST-05** (No text to external APIs) | All text processing local, only audio hashes relayed to Salad |
| **CONST-06** (Identical embedding model) | Server uses same nomic-embed-text-v1.5 as Desktop Agents |
| **CONST-07** (AES-256 at rest) | SQLite: sqlcipher, PostgreSQL: RDS encryption, S3: SSE-KMS |
| **CONST-08** (TLS 1.3) | Nginx enforces TLS 1.3, HTTP redirects to HTTPS |
| **CONST-09** (Secrets in secrets manager) | All keys in AWS Secrets Manager, none in code/env vars |
| **CONST-10** (Idempotent pipeline) | Celery tasks use unique task_id, duplicate detection via signal_hash |

---

## Appendix A: Sequence Diagrams

### A.1 Document Upload → Processing → Embedding → Storage

```mermaid
sequenceDiagram
    participant A as Admin User
    participant API as FastAPI
    participant S3 as S3 Storage
    participant Q as Celery Queue
    participant W as Celery Worker
    participant ONNX as ONNX Runtime
    participant DB as Tenant DB

    A->>API: POST /v1/documents/upload (file)
    API->>API: Validate file (type, size)
    API->>S3: Upload file to tenant/ prefix
    S3-->>API: S3 key
    API->>DB: INSERT INTO source_documents (status=pending)
    API->>Q: Queue process_document task
    API-->>A: 201 Created {document_id, job_id}

    Q->>W: Dequeue process_document task
    W->>DB: UPDATE source_documents (status=processing)
    W->>S3: Download file
    W->>W: Extract text (PyPDF2/python-docx)
    W->>DB: UPDATE source_documents (text_content)

    alt Token count > 8192
        W->>W: Semantic chunking (512 tokens, 200 overlap)
    else Token count <= 8192
        W->>W: Single chunk (no chunking)
    end

    loop For each chunk
        W->>W: Prefix with "search_document: "
        W->>ONNX: Generate embedding (768 dims)
        ONNX-->>W: Embedding vector
        W->>W: L2-normalize vector
        W->>DB: INSERT INTO vector_definitions
    end

    W->>DB: UPDATE source_documents (status=completed)
    W->>Q: Emit document_processed event
```

### A.2 Desktop Agent Signal → Alignment Calculation → TNCS Update

```mermaid
sequenceDiagram
    participant DA as Desktop Agent
    participant API as FastAPI
    participant MW as TenantContext Middleware
    participant TNCS as TNCS Physics Engine
    participant DB as Tenant DB
    participant WE as Webhook Engine

    DA->>API: POST /v1/insights<br/>{employee_id, embedding, signal_type}
    API->>MW: Extract X-API-Key header
    MW->>MW: Validate API key (hash lookup)
    MW->>MW: Resolve tenant_id from key prefix
    MW->>DB: Get tenant DB connection
    MW->>API: Inject request.state.tenant_id, db_session

    API->>TNCS: compute_alignment_score(embedding, tenant_id)
    TNCS->>DB: SELECT north_star_composite FROM company_profile

    alt North Star undefined
        DB-->>TNCS: NULL
        TNCS-->>API: Raise NorthStarUndefinedError
        API-->>DA: 400 Bad Request
    else North Star exists
        DB-->>TNCS: north_star vector (768 dims)
        TNCS->>TNCS: cosine_similarity(signal, north_star)
        TNCS->>TNCS: orbital_distance = 1 - similarity

        TNCS->>DB: SELECT last 2 insights (for velocity)
        DB-->>TNCS: [insight_t1, insight_t2]
        TNCS->>TNCS: velocity = Δ(score) / Δt

        TNCS->>TNCS: Check decay (3 consecutive negative)
        TNCS->>DB: INSERT INTO alignment_insights
        TNCS-->>API: AlignmentResult {score, orbital_position}

        API->>WE: Check webhook triggers
        alt Webhook triggered
            WE->>WE: Queue delivery task
        end

        API-->>DA: 201 Created {insight_id, alignment_score, orbital_position}
    end
```

### A.3 Webhook Event Triggering → Retry Logic → CRM Delivery

```mermaid
sequenceDiagram
    participant TNCS as TNCS Physics Engine
    participant WE as Webhook Engine
    participant Q as Celery Queue
    participant W as Celery Worker
    participant CRM as CRM System
    participant LOG as Webhook Delivery Log

    TNCS->>WE: trigger_webhook(webhook_id, payload)
    WE->>WE: Evaluate trigger rules
    alt Rule matched
        WE->>Q: Queue deliver_webhook task
    end

    Q->>W: Dequeue deliver_webhook task
    W->>W: Generate HMAC signature
    W->>CRM: POST webhook URL<br/>Headers: X-Webhook-Signature

    alt Success (200/201/202)
        CRM-->>W: 200 OK
        W->>LOG: Insert (status=success, http_status=200)
    else Retriable Error (429/500/502/503/504)
        CRM-->>W: 500 Internal Server Error
        W->>LOG: Insert (status=failed, retry_count=1)
        W->>W: Wait 1 second (exponential backoff)
        W->>CRM: Retry POST

        alt Retry succeeds
            CRM-->>W: 200 OK
            W->>LOG: Update (status=success)
        else Retry fails again
            CRM-->>W: 500
            W->>W: Continue backoff (2s, 4s, 8s, 16s)

            alt Max retries exceeded (5 attempts)
                W->>LOG: Update (status=failed, retry_count=5)
                W->>W: Alert admin
            end
        end
    else Client Error (400/401/403/404)
        CRM-->>W: 400 Bad Request
        W->>LOG: Insert (status=failed, no retry)
        W->>W: Alert admin (invalid config)
    end
```

---

## Appendix B: Data Flow Diagram

```mermaid
flowchart LR
    subgraph Input
        A[Admin Upload<br/>MVV Documents]
        B[Desktop Agent<br/>Submit Embeddings]
        C[Salad API<br/>Return Transcripts]
    end

    subgraph Processing
        D[Document Processor<br/>Extract + Chunk]
        E[Embedding Generator<br/>ONNX Inference]
        F[TNCS Physics<br/>Alignment Calc]
        G[North Star<br/>Composite Gen]
    end

    subgraph Storage
        H[(Tenant DB<br/>Embeddings)]
        I[(Tenant DB<br/>Alignment Insights)]
        J[(Tenant DB<br/>North Star)]
    end

    subgraph Output
        K[Dashboard<br/>Visualization]
        L[Webhooks<br/>CRM Events]
        M[Desktop Agent<br/>Alignment Scores]
    end

    A --> D
    D --> E
    E --> H
    E --> G
    G --> J

    B --> F
    F --> J
    F --> E
    F --> I
    F --> M

    C --> B

    H --> K
    I --> K
    J --> K
    I --> L

    style E fill:#2ECC71,color:#fff
    style F fill:#9B59B6,color:#fff
    style J fill:#E74C3C,color:#fff
```

---

**End of Technical Specification**

*This document defines the complete system architecture, data models, and component contracts for the Leapable Web Platform. All implementations MUST adhere to the constraints defined in `constitution.md` and implement the functional requirements defined in SPEC-TENANT, SPEC-TNCS, SPEC-DASHBOARD, SPEC-RELAY, and SPEC-WEBHOOK.*
