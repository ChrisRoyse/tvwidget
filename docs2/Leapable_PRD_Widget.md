# PRODUCT REQUIREMENTS DOCUMENT
## Leapable Web Platform
### "The Core" & True North Constellation System (TNCS) Engine

---

| Field | Value |
|-------|-------|
| **Document Version** | 1.1.0 |
| **Status** | Draft for Engineering Review |
| **Classification** | Internal - Engineering |
| **Last Updated** | 2024-11-26 |
| **Target Audience** | Senior Full-Stack Engineers (Python/React) |
| **Tech Stack** | FastAPI (Python) / Next.js (React) / SQLite/PostgreSQL |
| **Website** | https://Leapable.ai |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [System Context & Boundaries](#2-system-context--boundaries)
3. [Technical Constraints & Non-Negotiables](#3-technical-constraints--non-negotiables)
4. [Architecture Overview: The Tenant Factory Model](#4-architecture-overview-the-tenant-factory-model)
5. [Data Schema & Isolation Strategy](#5-data-schema--isolation-strategy)
6. [Feature: Company Knowledge Engine](#6-feature-company-knowledge-engine)
7. [Feature: TNCS Physics Engine](#7-feature-tncs-physics-engine)
8. [Feature: The Dashboard (Cockpit)](#8-feature-the-dashboard-cockpit)
9. [Feature: Transcription Relay Infrastructure](#9-feature-transcription-relay-infrastructure)
10. [Feature: Entanglement API & Webhook Engine](#10-feature-entanglement-api--webhook-engine)
11. [Security Specifications & Compliance](#11-security-specifications--compliance)
12. [API Reference](#12-api-reference)
13. [Appendices](#13-appendices)

---

## 1. Executive Summary

### 1.1 Product Vision

Leapable is an enterprise culture intelligence platform that transforms organizational values from static documents into measurable, real-time signals. The Web Platform serves as the central nervous system, coordinating data flows between Desktop Agents, processing organizational semantics, and surfacing actionable insights through an intuitive physics-based visualization model.

### 1.2 Core Value Proposition

The platform enables organizations to quantify cultural alignment by leveraging the Teleological Vectors framework, where company values are represented as semantic embeddings and employee behaviors are measured against these vectors using cosine similarity calculations. This transforms abstract cultural concepts into concrete, defensible metrics.

### 1.3 Key Differentiators

- **Privacy-First Architecture:** All embeddings computed and stored locally within tenant-isolated databases using local ONNX inference
- **True North Constellation System:** Physics-based visualization showing organizational alignment as orbital mechanics
- **Entanglement Integration:** Native CRM push capabilities for customer retention workflows
- **Tenant Factory Model:** Zero data commingling through strict database isolation per customer
- **Unified Embedding Model:** Server and Desktop Agent use identical embedding models (nomic-embed-text-v1.5) ensuring mathematical consistency
- **Long Context Support:** 8,192 token context window handles full emails and documents without chunking

---

## 2. System Context & Boundaries

### 2.1 System Context Diagram

The Web Platform operates as the hub in a hub-and-spoke architecture, interfacing with multiple external systems and internal components.

#### 2.1.1 External Actors

| Actor | Interaction Type | Data Flow |
|-------|------------------|-----------|
| Desktop Agents | Inbound REST/WebSocket | Audio hashes, alignment scores, behavioral signals |
| Salad API | Outbound HTTP | Audio hash relay for transcription processing |
| CRM Systems | Outbound Webhooks | Alignment scores, risk alerts, insights |
| Admin Users | Web UI (Next.js) | Configuration, monitoring, analytics |
| End Users | Web UI (Next.js) | Dashboard views, feedback submission |

#### 2.1.2 System Boundaries

The Web Platform is responsible for:
- Tenant management and isolation
- Document ingestion and semantic processing
- Vector embedding generation and storage (using local ONNX model)
- Alignment score computation and aggregation
- Real-time visualization data preparation
- Outbound webhook orchestration

The platform is **explicitly not responsible** for:
- Audio recording (handled by Desktop Agents)
- Speech-to-text conversion (handled by Salad API)
- CRM record management (handled by target systems)

---

## 3. Technical Constraints & Non-Negotiables

The following constraints are architecturally binding and must be strictly adhered to throughout implementation.

### 3.1 Technology Stack Requirements

| Layer | Technology | Rationale |
|-------|------------|-----------|
| Backend API | Python 3.11+ with FastAPI | High-performance async I/O, native numpy/scipy integration for vector math |
| Frontend | Next.js 14+ (React 18) | SSR capabilities, API routes, optimized bundle splitting |
| Primary DB | PostgreSQL 15+ (Enterprise) | Schema-level isolation, JSONB support, pgvector extension |
| Secondary DB | SQLite 3.40+ (SMB) | Zero-config deployment, file-level isolation |
| Vector Store | Native (pgvector/sqlite-vec) | Embedded within tenant DB, no external dependencies |
| Cache Layer | Redis 7+ | Session management, rate limiting, pub/sub |
| Task Queue | Celery + Redis | Async document processing, webhook delivery |
| ML Runtime | ONNX Runtime (CPU) | Local embedding generation for privacy and consistency |
| Embedding Model | nomic-embed-text-v1.5 | 768 dimensions, 8192 token context, matches Desktop Agent |

### 3.2 Database Isolation Mandate

> **CRITICAL:** This is the foundational architectural constraint.

- No shared master tables may contain customer data
- Each tenant receives either a dedicated SQLite file (SMB/Starter tier) or a dedicated PostgreSQL schema (Enterprise tier)
- The platform acts as a "Tenant Factory" spinning up isolated data stores on customer signup
- Cross-tenant queries are architecturally impossible by design

### 3.3 Embedding Locality & Model Consistency

All semantic embeddings are generated server-side using the **same model as the Desktop Agent** (nomic-embed-text-v1.5 via ONNX Runtime) and stored exclusively within the tenant's isolated database. This ensures:

1. **Mathematical Consistency:** Server-generated constellation vectors use identical embedding dimensions (768) and semantic space as Desktop Agent communication vectors
2. **Privacy Compliance:** No text data is sent to external APIs for embedding generation
3. **Cost Efficiency:** Eliminates per-request API costs for embedding generation
4. **Offline Capability:** Embedding generation works without external API dependencies
5. **Long Context Support:** 8,192 token window handles most documents without chunking

---

## 4. Architecture Overview: The Tenant Factory Model

### 4.1 Organizational Hierarchy Model

The platform implements a three-level organizational hierarchy that maps to real-world corporate structures.

#### 4.1.1 Hierarchy Definition

| Level | Entity | Description | Example |
|-------|--------|-------------|---------|
| L1 | Tenant | Top-level customer account with isolated database | Acme Corporation |
| L2 | Sub-Tenant | Business unit or division within tenant | Acme Engineering, Acme Sales |
| L3 | OrgUnit | Team or department within sub-tenant | Frontend Team, Enterprise Sales |

#### 4.1.2 Hierarchy Data Model

```python
# Python Pydantic models for hierarchy
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime

class Tenant(BaseModel):
    tenant_id: UUID
    name: str
    slug: str  # URL-safe identifier
    db_type: Literal["sqlite", "postgresql"]
    db_connection_string: str  # Encrypted at rest
    tier: Literal["starter", "professional", "enterprise"]
    created_at: datetime
    settings: dict  # Tenant-specific configuration

class SubTenant(BaseModel):
    subtenant_id: UUID
    tenant_id: UUID  # Foreign key to parent
    name: str
    north_star_vector_id: Optional[UUID]  # Override parent MVV
    settings: dict

class OrgUnit(BaseModel):
    orgunit_id: UUID
    subtenant_id: UUID
    name: str
    manager_user_id: Optional[UUID]
    autonomy_radius: float = 0.3  # Default orbital tolerance
    settings: dict
```

### 4.2 Tenant Factory: Database Provisioning

#### 4.2.1 Provisioning Workflow

When a new customer completes signup, the following sequence executes:

1. Signup service receives validated customer data and payment confirmation
2. Tenant Factory service generates unique tenant_id (UUIDv4)
3. Based on tier selection, Factory provisions either SQLite file or PostgreSQL schema
4. Schema migrations applied to new database from latest version
5. Encryption keys generated and stored in secrets manager
6. Tenant record created in central registry (metadata only, no customer data)

#### 4.2.2 Tenant Factory Implementation

```python
# services/tenant_factory.py
import os
import secrets
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from cryptography.fernet import Fernet

class TenantFactory:
    """
    Responsible for provisioning isolated databases for new tenants.
    Implements the 'Tenant Factory' pattern with strict isolation guarantees.
    """
    
    def __init__(self, config: Config):
        self.sqlite_base_path = Path(config.SQLITE_DATA_DIR)
        self.pg_admin_dsn = config.PG_ADMIN_DSN
        self.secrets_client = SecretsManagerClient(config)
    
    async def provision_tenant(
        self, 
        tenant_id: str, 
        tier: str,
        tenant_name: str
    ) -> TenantDBConfig:
        """
        Provision a new isolated database for a tenant.
        
        Args:
            tenant_id: UUID string for the new tenant
            tier: 'starter'|'professional' -> SQLite, 'enterprise' -> PostgreSQL
        
        Returns:
            TenantDBConfig with connection details (encrypted)
        """
        if tier in ("starter", "professional"):
            return await self._provision_sqlite(tenant_id, tenant_name)
        elif tier == "enterprise":
            return await self._provision_postgresql(tenant_id, tenant_name)
        else:
            raise ValueError(f"Unknown tier: {tier}")
    
    async def _provision_sqlite(
        self, 
        tenant_id: str, 
        tenant_name: str
    ) -> TenantDBConfig:
        """Create isolated SQLite database file for SMB tenants."""
        
        # Generate secure filename (not guessable)
        db_filename = f"{tenant_id}_{secrets.token_hex(8)}.db"
        db_path = self.sqlite_base_path / db_filename
        
        # Create database with encryption key
        encryption_key = Fernet.generate_key()
        
        # Initialize SQLite with sqlcipher for encryption at rest
        connection_string = f"sqlite+pysqlcipher://:{encryption_key.decode()}@/{db_path}"
        
        engine = create_engine(connection_string)
        
        # Apply base schema
        await self._apply_migrations(engine, "sqlite")
        
        # Store encryption key in secrets manager
        await self.secrets_client.store_secret(
            key=f"tenant/{tenant_id}/db_key",
            value=encryption_key.decode()
        )
        
        return TenantDBConfig(
            tenant_id=tenant_id,
            db_type="sqlite",
            connection_string=connection_string,
            db_path=str(db_path)
        )
    
    async def _provision_postgresql(
        self, 
        tenant_id: str,
        tenant_name: str
    ) -> TenantDBConfig:
        """Create isolated PostgreSQL schema for enterprise tenants."""
        
        # Schema name derived from tenant_id (sanitized)
        schema_name = f"tenant_{tenant_id.replace('-', '_')}"
        
        # Connect as admin to create schema
        admin_engine = create_engine(self.pg_admin_dsn)
        
        with admin_engine.connect() as conn:
            # Create isolated schema
            conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name}"))
            
            # Create dedicated role for this tenant
            role_name = f"role_{schema_name}"
            role_password = secrets.token_urlsafe(32)
            
            conn.execute(text(f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '{role_name}') THEN
                        CREATE ROLE {role_name} WITH LOGIN PASSWORD '{role_password}';
                    END IF;
                END
                $$;
            """))
            
            # Grant schema access only to tenant role
            conn.execute(text(f"GRANT USAGE ON SCHEMA {schema_name} TO {role_name}"))
            conn.execute(text(f"GRANT ALL ON ALL TABLES IN SCHEMA {schema_name} TO {role_name}"))
            conn.execute(text(f"ALTER DEFAULT PRIVILEGES IN SCHEMA {schema_name} GRANT ALL ON TABLES TO {role_name}"))
            
            # Enable pgvector extension for this schema
            conn.execute(text(f"CREATE EXTENSION IF NOT EXISTS vector"))
            
            conn.commit()
        
        # Build tenant-specific connection string
        tenant_dsn = self._build_tenant_dsn(schema_name, role_name, role_password)
        
        # Apply migrations to new schema
        tenant_engine = create_engine(tenant_dsn)
        await self._apply_migrations(tenant_engine, "postgresql", schema_name)
        
        # Store credentials securely
        await self.secrets_client.store_secret(
            key=f"tenant/{tenant_id}/db_credentials",
            value=json.dumps({
                "role": role_name,
                "password": role_password,
                "schema": schema_name
            })
        )
        
        return TenantDBConfig(
            tenant_id=tenant_id,
            db_type="postgresql",
            connection_string=tenant_dsn,
            schema_name=schema_name
        )
```

---

## 5. Data Schema & Isolation Strategy

### 5.1 Request Routing Architecture

Every API request must be routed to the correct tenant database. This is accomplished through a middleware layer that extracts tenant context from the API key and establishes the appropriate database connection.

#### 5.1.1 API Key Structure

```python
# API Key Format: lp_{tier}_{tenant_id_prefix}_{random_suffix}
# Example: lp_ent_a1b2c3d4_xK9mN2pQ

# Encoded in the key:
# - lp: Leapable prefix (identifies our keys)
# - tier: str|pro|ent (starter/professional/enterprise)
# - tenant_id_prefix: First 8 chars of tenant UUID
# - random_suffix: 8 char cryptographic random string
```

#### 5.1.2 Tenant Resolution Middleware

```python
# middleware/tenant_context.py
from fastapi import Request, HTTPException, Depends
from functools import lru_cache
import hashlib

class TenantContextMiddleware:
    """
    FastAPI middleware that resolves tenant context from API key
    and injects the correct database session into the request.
    """
    
    def __init__(self, tenant_registry: TenantRegistry, db_pool: TenantDBPool):
        self.registry = tenant_registry
        self.db_pool = db_pool
    
    async def __call__(self, request: Request, call_next):
        # Extract API key from header
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            raise HTTPException(status_code=401, detail="Missing API key")
        
        # Resolve tenant from API key
        tenant = await self._resolve_tenant(api_key)
        if not tenant:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        # Get tenant-specific database session
        db_session = await self.db_pool.get_session(tenant.tenant_id)
        
        # Inject into request state
        request.state.tenant = tenant
        request.state.db = db_session
        
        try:
            response = await call_next(request)
            return response
        finally:
            # Always close the session
            await db_session.close()
    
    @lru_cache(maxsize=1000)
    async def _resolve_tenant(self, api_key: str) -> Optional[Tenant]:
        """
        Resolve tenant from API key with caching.
        Cache is invalidated on key rotation.
        """
        # Hash the key for lookup (keys stored hashed)
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        # Query central registry (metadata only)
        return await self.registry.get_tenant_by_key_hash(key_hash)


class TenantDBPool:
    """
    Manages database connection pools for all active tenants.
    Implements lazy initialization and connection recycling.
    """
    
    def __init__(self, secrets_client: SecretsManagerClient):
        self._pools: Dict[str, AsyncEngine] = {}
        self._locks: Dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self.secrets = secrets_client
    
    async def get_session(self, tenant_id: str) -> AsyncSession:
        """Get a database session for the specified tenant."""
        
        if tenant_id not in self._pools:
            async with self._locks[tenant_id]:
                # Double-check after acquiring lock
                if tenant_id not in self._pools:
                    await self._initialize_pool(tenant_id)
        
        engine = self._pools[tenant_id]
        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        return async_session()
    
    async def _initialize_pool(self, tenant_id: str):
        """Initialize connection pool for a tenant."""
        
        # Retrieve encrypted connection string from registry
        tenant_config = await self.registry.get_tenant_config(tenant_id)
        
        # Decrypt connection credentials
        credentials = await self.secrets.get_secret(f"tenant/{tenant_id}/db_credentials")
        
        # Build connection string with decrypted credentials
        dsn = self._build_dsn(tenant_config, credentials)
        
        # Create async engine with appropriate pool size
        engine = create_async_engine(
            dsn,
            pool_size=5,
            max_overflow=10,
            pool_recycle=3600
        )
        
        self._pools[tenant_id] = engine
```

### 5.2 Core Schema Definitions

The following tables exist within each tenant's isolated database. Schema is identical across SQLite and PostgreSQL with minor syntax adaptations.

#### 5.2.1 Company Profile Table

```sql
-- Table: company_profile
-- Purpose: Stores tenant's organizational metadata and MVV configuration
-- Cardinality: One record per tenant (singleton within tenant DB)

CREATE TABLE company_profile (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Basic Information
    company_name VARCHAR(255) NOT NULL,
    industry VARCHAR(100),
    employee_count_range VARCHAR(50),  -- '1-50', '51-200', '201-1000', '1000+'
    
    -- Mission, Vision, Values (MVV) - The "North Star"
    mission_statement TEXT,
    vision_statement TEXT,
    core_values JSONB,  -- Array of {name, description, weight}
    
    -- Computed Vectors (stored after embedding generation)
    mission_vector VECTOR(768),        -- nomic-embed-text-v1.5 embedding
    vision_vector VECTOR(768),
    values_vectors JSONB,              -- {value_name: [vector]}
    north_star_composite VECTOR(768),  -- Weighted combination
    
    -- Configuration
    embedding_model VARCHAR(100) DEFAULT 'nomic-embed-text-v1.5',
    vector_weights JSONB DEFAULT '{"mission": 0.3, "vision": 0.3, "values": 0.4}',
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_vector_update TIMESTAMP WITH TIME ZONE
);

-- Index for vector similarity searches
CREATE INDEX idx_company_north_star ON company_profile 
USING ivfflat (north_star_composite vector_cosine_ops) WITH (lists = 100);
```

#### 5.2.2 Vector Definitions Table

```sql
-- Table: vector_definitions
-- Purpose: Stores chunked document embeddings for semantic search and alignment
-- Cardinality: Many records per tenant (one per document chunk)

CREATE TABLE vector_definitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Source Document Reference
    source_document_id UUID NOT NULL REFERENCES source_documents(id),
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    
    -- Vector Data
    embedding VECTOR(768) NOT NULL,
    embedding_model VARCHAR(100) NOT NULL DEFAULT 'nomic-embed-text-v1.5',
    
    -- Classification
    vector_type VARCHAR(50) NOT NULL,  -- 'mission', 'vision', 'value', 'strategy', 'policy'
    value_association VARCHAR(100),     -- If type='value', which core value
    confidence_score FLOAT,             -- Model confidence in classification
    
    -- Semantic Metadata
    key_concepts JSONB,                 -- Extracted concepts/entities
    sentiment_score FLOAT,              -- -1.0 to 1.0
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    UNIQUE(source_document_id, chunk_index)
);

-- Vector similarity index
CREATE INDEX idx_vector_embedding ON vector_definitions 
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Query optimization indexes
CREATE INDEX idx_vector_type ON vector_definitions(vector_type);
CREATE INDEX idx_vector_value_assoc ON vector_definitions(value_association);
```

#### 5.2.3 Feedback Loop Table

```sql
-- Table: feedback_loop
-- Purpose: Stores employee feedback on alignment assessments for model refinement
-- Cardinality: Many records per tenant (one per feedback submission)

CREATE TABLE feedback_loop (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Reference to assessed insight
    insight_id UUID NOT NULL REFERENCES alignment_insights(id),
    
    -- Feedback Source
    employee_id UUID NOT NULL,
    orgunit_id UUID NOT NULL REFERENCES org_units(id),
    
    -- Feedback Data
    feedback_type VARCHAR(50) NOT NULL,  -- 'dispute', 'confirm', 'context'
    original_score FLOAT NOT NULL,        -- Score that was assessed
    employee_assessment VARCHAR(50),      -- 'accurate', 'too_low', 'too_high', 'irrelevant'
    context_provided TEXT,                -- Free-form explanation
    suggested_score FLOAT,                -- Employee's suggested score (optional)
    
    -- Resolution
    resolution_status VARCHAR(50) DEFAULT 'pending',  -- 'pending', 'reviewed', 'incorporated', 'dismissed'
    resolution_notes TEXT,
    resolved_by UUID,
    resolved_at TIMESTAMP WITH TIME ZONE,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    device_context JSONB                  -- Desktop agent metadata
);

-- Index for feedback review workflow
CREATE INDEX idx_feedback_status ON feedback_loop(resolution_status, created_at);
CREATE INDEX idx_feedback_employee ON feedback_loop(employee_id);
CREATE INDEX idx_feedback_orgunit ON feedback_loop(orgunit_id);
```

#### 5.2.4 Alignment Insights Table

```sql
-- Table: alignment_insights
-- Purpose: Stores computed alignment scores from Desktop Agent signals
-- Cardinality: High volume - one record per assessed interaction

CREATE TABLE alignment_insights (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Organizational Context
    employee_id UUID NOT NULL,
    orgunit_id UUID NOT NULL REFERENCES org_units(id),
    subtenant_id UUID NOT NULL REFERENCES sub_tenants(id),
    
    -- Assessment Window
    assessment_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    window_start TIMESTAMP WITH TIME ZONE NOT NULL,
    window_end TIMESTAMP WITH TIME ZONE NOT NULL,
    
    -- Alignment Scores (Cosine Similarity Results)
    composite_score FLOAT NOT NULL,       -- 0.0 to 1.0
    mission_alignment FLOAT,
    vision_alignment FLOAT,
    values_alignment JSONB,               -- {value_name: score}
    
    -- Source Signal Metadata
    signal_type VARCHAR(50) NOT NULL,     -- 'conversation', 'document', 'meeting'
    signal_hash VARCHAR(64) NOT NULL,     -- SHA-256 of source (for dedup)
    signal_summary TEXT,                  -- Brief context (no raw transcripts)
    
    -- TNCS Physics Computed Fields
    orbital_position JSONB,               -- {angle, distance, velocity}
    decay_rate FLOAT,                     -- Current orbital decay
    
    -- Flags
    is_disputed BOOLEAN DEFAULT FALSE,
    dispute_count INTEGER DEFAULT 0,
    
    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processing_version VARCHAR(20)        -- Algorithm version for reproducibility
);

-- Time-series optimization
CREATE INDEX idx_insights_time ON alignment_insights(orgunit_id, assessment_timestamp DESC);
CREATE INDEX idx_insights_employee ON alignment_insights(employee_id, assessment_timestamp DESC);
CREATE INDEX idx_insights_disputed ON alignment_insights(is_disputed) WHERE is_disputed = TRUE;
```

---

## 6. Feature: Company Knowledge Engine

### 6.0 Feature Overview

The Company Knowledge Engine transforms static organizational documents (strategy decks, value statements, policy documents) into queryable semantic vectors that form the foundation of the alignment measurement system. This feature encompasses the Visioneering Studio UI and the server-side processing pipeline.

### 6.1 Visioneering Studio: User Interface

#### 6.1.1 UI Components

The Visioneering Studio is a React-based interface enabling administrators to upload, manage, and configure organizational knowledge documents.

| Component | Purpose | Technical Implementation |
|-----------|---------|-------------------------|
| DocumentUploader | Drag-drop file upload with progress | react-dropzone + tus-js-client for resumable uploads |
| DocumentLibrary | Grid/list view of uploaded docs | React Query + infinite scroll virtualization |
| ProcessingStatus | Real-time processing pipeline status | WebSocket subscription to job queue |
| VectorExplorer | Visual exploration of generated vectors | D3.js dimensionality reduction visualization |
| NorthStarConfig | MVV weight configuration sliders | Controlled inputs with debounced API updates |
| ValueMapper | Associate chunks with core values | Interactive tagging interface |

### 6.2 Server-Side Document Processing

#### 6.2.1 Processing Pipeline Overview

Document processing follows a multi-stage pipeline executed asynchronously via Celery workers. Each stage is idempotent and can be retried independently.

| Stage | Name | Description | Output |
|-------|------|-------------|--------|
| 1 | Extraction | Parse document format, extract raw text | Raw text + metadata |
| 2 | Chunking | Split text into semantic chunks (if >8192 tokens) | List of text chunks |
| 3 | Classification | Categorize chunks (mission/vision/value) | Chunk + type labels |
| 4 | Embedding | Generate vector embeddings (local ONNX) | 768-dim vectors |
| 5 | Aggregation | Compute North Star composite | Weighted centroid |

> **Note:** With the 8,192 token context window, most business documents can be embedded without chunking. Chunking only occurs for very large documents.

#### 6.2.2 Document Extraction

```python
# services/document_processor/extraction.py
from pathlib import Path
from typing import Tuple
import fitz  # PyMuPDF
from docx import Document as DocxDocument
import markdown
from bs4 import BeautifulSoup

class DocumentExtractor:
    """
    Extracts raw text from various document formats.
    Handles PDF, DOCX, TXT, and Markdown files.
    """
    
    SUPPORTED_TYPES = {'.pdf', '.docx', '.txt', '.md'}
    
    async def extract(self, file_path: Path) -> Tuple[str, dict]:
        """
        Extract text and metadata from document.
        
        Returns:
            Tuple of (extracted_text, metadata_dict)
        """
        suffix = file_path.suffix.lower()
        
        if suffix == '.pdf':
            return await self._extract_pdf(file_path)
        elif suffix == '.docx':
            return await self._extract_docx(file_path)
        elif suffix == '.txt':
            return await self._extract_text(file_path)
        elif suffix == '.md':
            return await self._extract_markdown(file_path)
        else:
            raise ValueError(f"Unsupported file type: {suffix}")
    
    async def _extract_pdf(self, file_path: Path) -> Tuple[str, dict]:
        """Extract text from PDF using PyMuPDF."""
        doc = fitz.open(file_path)
        
        text_blocks = []
        for page_num, page in enumerate(doc):
            text = page.get_text("text")
            text_blocks.append(text)
        
        metadata = {
            "page_count": len(doc),
            "title": doc.metadata.get("title", ""),
            "author": doc.metadata.get("author", ""),
            "creation_date": doc.metadata.get("creationDate", "")
        }
        
        doc.close()
        return "\n\n".join(text_blocks), metadata
    
    async def _extract_docx(self, file_path: Path) -> Tuple[str, dict]:
        """Extract text from DOCX preserving structure."""
        doc = DocxDocument(file_path)
        
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                if para.style.name.startswith('Heading'):
                    level = para.style.name[-1] if para.style.name[-1].isdigit() else '1'
                    paragraphs.append(f"{'#' * int(level)} {para.text}")
                else:
                    paragraphs.append(para.text)
        
        for table in doc.tables:
            for row in table.rows:
                row_text = ' | '.join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    paragraphs.append(row_text)
        
        metadata = {
            "paragraph_count": len(doc.paragraphs),
            "table_count": len(doc.tables)
        }
        
        return "\n\n".join(paragraphs), metadata
    
    async def _extract_markdown(self, file_path: Path) -> Tuple[str, dict]:
        """Extract text from Markdown, preserving structure."""
        raw_md = file_path.read_text(encoding='utf-8')
        
        html = markdown.markdown(raw_md)
        soup = BeautifulSoup(html, 'html.parser')
        
        metadata = {
            "raw_length": len(raw_md),
            "heading_count": len(soup.find_all(['h1', 'h2', 'h3', 'h4']))
        }
        
        return raw_md, metadata
```

#### 6.2.3 Semantic Chunking

```python
# services/document_processor/chunking.py
from dataclasses import dataclass
from typing import List, Tuple, Optional
from transformers import AutoTokenizer
import re

@dataclass
class TextChunk:
    index: int
    text: str
    token_count: int
    start_char: int
    end_char: int
    context_header: str  # Nearest heading for context

class SemanticChunker:
    """
    Splits documents into semantically coherent chunks optimized for embedding.
    
    With nomic-embed-text-v1.5's 8,192 token context window, most documents
    can be processed without chunking. This class only chunks documents
    that exceed the context limit.
    """
    
    def __init__(
        self, 
        model_name: str = "nomic-ai/nomic-embed-text-v1.5",
        max_seq_length: int = 8192,
        chunk_overlap: int = 200,
        min_chunk_size: int = 100
    ):
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.max_seq_length = max_seq_length
        self.overlap = chunk_overlap
        self.min_size = min_chunk_size
    
    def _count_tokens(self, text: str) -> int:
        """Count tokens using the nomic tokenizer."""
        return len(self.tokenizer.encode(text, add_special_tokens=False))
    
    def needs_chunking(self, text: str) -> bool:
        """Check if document exceeds context window."""
        return self._count_tokens(text) > self.max_seq_length
    
    def chunk_document(self, text: str) -> List[TextChunk]:
        """
        Split document into chunks only if necessary.
        
        Most documents (~1000 words / ~1300 tokens) fit within the
        8,192 token context window and are returned as a single chunk.
        """
        token_count = self._count_tokens(text)
        
        # If document fits in context window, return as single chunk
        if token_count <= self.max_seq_length:
            return [TextChunk(
                index=0,
                text=text,
                token_count=token_count,
                start_char=0,
                end_char=len(text),
                context_header="Full Document"
            )]
        
        # Otherwise, chunk the document
        return self._chunk_large_document(text)
    
    def _chunk_large_document(self, text: str) -> List[TextChunk]:
        """Split large documents by sections and paragraphs."""
        chunks = []
        current_header = "Document Start"
        
        sections = self._split_by_headers(text)
        
        for header, section_text in sections:
            current_header = header or current_header
            section_tokens = self._count_tokens(section_text)
            
            if section_tokens <= self.max_seq_length:
                # Section fits, add as single chunk
                chunks.append(TextChunk(
                    index=len(chunks),
                    text=section_text,
                    token_count=section_tokens,
                    start_char=0,
                    end_char=len(section_text),
                    context_header=current_header
                ))
            else:
                # Section too large, split by paragraphs
                para_chunks = self._split_section(section_text, current_header)
                for chunk in para_chunks:
                    chunk.index = len(chunks)
                    chunks.append(chunk)
        
        # Add overlap between chunks
        chunks = self._add_overlap(chunks)
        
        return chunks
    
    def _split_by_headers(self, text: str) -> List[Tuple[Optional[str], str]]:
        """Split text by markdown-style headers."""
        header_pattern = r'^(#{1,4})\s+(.+)$'
        
        sections = []
        current_header = None
        current_text = []
        
        for line in text.split('\n'):
            match = re.match(header_pattern, line)
            if match:
                if current_text:
                    sections.append((current_header, '\n'.join(current_text)))
                current_header = match.group(2).strip()
                current_text = []
            else:
                current_text.append(line)
        
        if current_text:
            sections.append((current_header, '\n'.join(current_text)))
        
        return sections
    
    def _add_overlap(self, chunks: List[TextChunk]) -> List[TextChunk]:
        """Add overlapping context between adjacent chunks."""
        if len(chunks) <= 1:
            return chunks
        
        overlapped = []
        for i, chunk in enumerate(chunks):
            if i > 0:
                prev_tokens = self.tokenizer.encode(
                    chunks[i-1].text, 
                    add_special_tokens=False
                )
                overlap_tokens = prev_tokens[-self.overlap:]
                overlap_text = self.tokenizer.decode(overlap_tokens)
                chunk.text = f"[...] {overlap_text}\n\n{chunk.text}"
                chunk.token_count += self.overlap
            
            overlapped.append(chunk)
        
        return overlapped
```

#### 6.2.4 Embedding Generation

```python
# services/document_processor/embeddings.py
import numpy as np
from typing import List, Optional
from pathlib import Path
import onnxruntime as ort
from transformers import AutoTokenizer
from dataclasses import dataclass

@dataclass
class EmbeddingConfig:
    """Configuration for the nomic-embed-text-v1.5 model."""
    model_name: str = "nomic-ai/nomic-embed-text-v1.5"
    onnx_model_path: str = "/models/nomic-embed-text-v1.5-quantized.onnx"
    embedding_dim: int = 768
    max_seq_length: int = 8192
    batch_size: int = 8  # Smaller batches due to longer sequences

class EmbeddingGenerator:
    """
    Generates vector embeddings for text using local ONNX Runtime.
    
    Uses nomic-embed-text-v1.5, the same model as the Desktop Agent,
    ensuring mathematical consistency when computing cosine similarity
    between server-generated constellation vectors and desktop-generated 
    communication vectors.
    
    Key Features:
    - 768-dimensional output vectors (matching Desktop Agent)
    - 8,192 token context window (handles full emails/documents)
    - Quantized INT8 model for efficient CPU inference
    - No external API dependencies (privacy-first)
    """
    
    def __init__(self, config: Optional[EmbeddingConfig] = None):
        self.config = config or EmbeddingConfig()
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.config.model_name,
            trust_remote_code=True
        )
        
        # Initialize ONNX Runtime session
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        sess_options.intra_op_num_threads = 4
        
        self.session = ort.InferenceSession(
            self.config.onnx_model_path,
            sess_options,
            providers=['CPUExecutionProvider']
        )
        
        self.embedding_dim = self.config.embedding_dim
    
    async def generate_embeddings(
        self, 
        chunks: List['TextChunk']
    ) -> List[np.ndarray]:
        """
        Generate embeddings for a list of text chunks.
        
        Args:
            chunks: List of TextChunk objects to embed
            
        Returns:
            List of 768-dimensional numpy arrays (unit normalized)
        """
        embeddings = []
        
        for i in range(0, len(chunks), self.config.batch_size):
            batch = chunks[i:i + self.config.batch_size]
            batch_texts = [chunk.text for chunk in batch]
            
            batch_embeddings = await self._generate_batch(batch_texts)
            embeddings.extend(batch_embeddings)
        
        return embeddings
    
    async def generate_single(self, text: str) -> np.ndarray:
        """Generate embedding for a single text string."""
        embeddings = await self._generate_batch([text])
        return embeddings[0]
    
    async def _generate_batch(self, texts: List[str]) -> List[np.ndarray]:
        """Generate embeddings for a batch of texts using ONNX Runtime."""
        
        # Add task prefix for optimal performance (nomic recommendation)
        prefixed_texts = [f"search_document: {text}" for text in texts]
        
        # Tokenize batch
        encoded = self.tokenizer(
            prefixed_texts,
            padding=True,
            truncation=True,
            max_length=self.config.max_seq_length,
            return_tensors="np"
        )
        
        # Prepare inputs
        inputs = {
            "input_ids": encoded["input_ids"].astype(np.int64),
            "attention_mask": encoded["attention_mask"].astype(np.int64),
        }
        
        # Add token_type_ids if model expects them
        if "token_type_ids" in encoded:
            inputs["token_type_ids"] = encoded["token_type_ids"].astype(np.int64)
        
        # Run inference
        outputs = self.session.run(None, inputs)
        
        # Extract embeddings (mean pooling over tokens)
        token_embeddings = outputs[0]  # Shape: (batch_size, seq_len, hidden_dim)
        attention_mask = encoded["attention_mask"]
        
        # Apply attention mask for mean pooling
        embeddings = self._mean_pooling(token_embeddings, attention_mask)
        
        # Normalize to unit vectors
        embeddings = self._normalize(embeddings)
        
        return [emb for emb in embeddings]
    
    def _mean_pooling(
        self, 
        token_embeddings: np.ndarray, 
        attention_mask: np.ndarray
    ) -> np.ndarray:
        """Apply mean pooling to token embeddings."""
        mask_expanded = np.expand_dims(attention_mask, -1)
        mask_expanded = np.broadcast_to(mask_expanded, token_embeddings.shape)
        
        sum_embeddings = np.sum(token_embeddings * mask_expanded, axis=1)
        sum_mask = np.clip(np.sum(mask_expanded, axis=1), a_min=1e-9, a_max=None)
        
        return sum_embeddings / sum_mask
    
    def _normalize(self, embeddings: np.ndarray) -> np.ndarray:
        """Normalize embeddings to unit vectors."""
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        return embeddings / np.clip(norms, a_min=1e-9, a_max=None)
    
    def compute_centroid(
        self, 
        embeddings: List[np.ndarray],
        weights: List[float] = None
    ) -> np.ndarray:
        """
        Compute weighted centroid of embedding vectors.
        Used for North Star composite calculation.
        """
        if not embeddings:
            raise ValueError("Cannot compute centroid of empty list")
        
        if weights is None:
            weights = [1.0 / len(embeddings)] * len(embeddings)
        
        weights = np.array(weights)
        weights = weights / weights.sum()
        
        stacked = np.stack(embeddings)
        centroid = np.average(stacked, axis=0, weights=weights)
        
        # Normalize to unit vector
        centroid = centroid / np.linalg.norm(centroid)
        
        return centroid
    
    def cosine_similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """Compute cosine similarity between two unit vectors."""
        return float(np.dot(vec_a, vec_b))
```

#### 6.2.5 North Star Vector Calculation

```python
# services/document_processor/north_star.py
from typing import Dict, List
import numpy as np
from dataclasses import dataclass

@dataclass
class NorthStarResult:
    composite_vector: np.ndarray
    mission_centroid: np.ndarray
    vision_centroid: np.ndarray
    value_centroids: Dict[str, np.ndarray]
    weights_used: Dict[str, float]

class NorthStarCalculator:
    """
    Computes the "North Star" composite vector from MVV components.
    This vector represents the organization's ideal alignment target.
    """
    
    def __init__(self, embedding_generator: EmbeddingGenerator):
        self.embedder = embedding_generator
    
    async def calculate_north_star(
        self,
        classified_chunks: List['ClassifiedChunk'],
        weights: Dict[str, float] = None
    ) -> NorthStarResult:
        """
        Calculate the North Star composite vector from classified document chunks.
        """
        if weights is None:
            weights = {
                "mission": 0.30,
                "vision": 0.30,
                "values": 0.40
            }
        
        mission_chunks = [c for c in classified_chunks if c.vector_type == 'mission']
        vision_chunks = [c for c in classified_chunks if c.vector_type == 'vision']
        value_chunks = [c for c in classified_chunks if c.vector_type == 'value']
        
        mission_centroid = await self._calculate_centroid(mission_chunks)
        vision_centroid = await self._calculate_centroid(vision_chunks)
        
        value_centroids = {}
        values_by_name = self._group_by_value(value_chunks)
        for value_name, chunks in values_by_name.items():
            value_centroids[value_name] = await self._calculate_centroid(chunks)
        
        if value_centroids:
            values_aggregate = self.embedder.compute_centroid(
                list(value_centroids.values())
            )
        else:
            values_aggregate = np.zeros(self.embedder.embedding_dim)
        
        components = []
        component_weights = []
        
        if mission_centroid is not None:
            components.append(mission_centroid)
            component_weights.append(weights["mission"])
        
        if vision_centroid is not None:
            components.append(vision_centroid)
            component_weights.append(weights["vision"])
        
        if np.any(values_aggregate):
            components.append(values_aggregate)
            component_weights.append(weights["values"])
        
        composite = self.embedder.compute_centroid(components, component_weights)
        
        return NorthStarResult(
            composite_vector=composite,
            mission_centroid=mission_centroid,
            vision_centroid=vision_centroid,
            value_centroids=value_centroids,
            weights_used=weights
        )
    
    async def _calculate_centroid(
        self, 
        chunks: List['ClassifiedChunk']
    ) -> np.ndarray:
        """Calculate centroid for a group of chunks."""
        if not chunks:
            return None
        
        embeddings = [chunk.embedding for chunk in chunks]
        weights = [chunk.confidence_score or 1.0 for chunk in chunks]
        
        return self.embedder.compute_centroid(embeddings, weights)
    
    def _group_by_value(
        self, 
        chunks: List['ClassifiedChunk']
    ) -> Dict[str, List['ClassifiedChunk']]:
        """Group value chunks by their associated core value."""
        grouped = {}
        for chunk in chunks:
            value_name = chunk.value_association or "unassigned"
            if value_name not in grouped:
                grouped[value_name] = []
            grouped[value_name].append(chunk)
        return grouped
```

---

## 7. Feature: TNCS Physics Engine

### 7.0 Physics Model Overview

The True North Constellation System (TNCS) models organizational alignment using orbital mechanics metaphors. The company's Mission, Vision, and Values (MVV) form the "Sun" at the center, while teams and individuals orbit at distances proportional to their alignment scores.

### 7.1 Core Physics Concepts

| Concept | Definition | Calculation Basis |
|---------|------------|-------------------|
| North Star (Sun) | Central point representing ideal alignment | Company MVV composite vector |
| Orbital Distance | Distance from Sun (lower = better aligned) | `1 - cosine_similarity(entity, north_star)` |
| Orbital Velocity | Rate of alignment change over time | `d(alignment_score)/dt` averaged over window |
| Orbital Decay | Rate at which entity drifts away from Sun | Negative velocity when distance increasing |
| Autonomy Radius | Acceptable orbital distance tolerance | Manager-configured threshold per OrgUnit |

---

## 8. Feature: The Dashboard (Cockpit)

The Cockpit is the primary interface for managers and executives to monitor organizational alignment with real-time TNCS visualizations.

---

## 9. Feature: Transcription Relay Infrastructure

The Web Platform acts as a relay between Desktop Agents and Salad's transcription API for audio processing.

---

## 10. Feature: Entanglement API & Webhook Engine

Entanglement pushes alignment data to external CRM systems via configurable webhooks.

---

## 11. Security Specifications & Compliance

### 11.1 Data Encryption

All data at rest is encrypted using AES-256, and all data in transit uses TLS 1.3.

### 11.2 Embedding Privacy

- All embeddings generated locally using ONNX Runtime
- No text data sent to external APIs for embedding generation
- Embeddings stored exclusively in tenant-isolated databases

---

## 12. API Reference

### 12.1 API Overview

All API endpoints are versioned under `/v1/` and require authentication via `X-API-Key` header.

### 12.2 Endpoint Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/v1/documents/upload` | Upload strategy document for processing |
| GET | `/v1/documents` | List uploaded documents with status |
| GET | `/v1/documents/{id}/vectors` | Get vector chunks for a document |
| PUT | `/v1/company/profile` | Update company MVV configuration |
| GET | `/v1/company/north-star` | Get current North Star vector metadata |
| POST | `/v1/transcription/relay` | Submit audio for transcription relay |
| GET | `/v1/insights` | Query alignment insights (paginated) |
| POST | `/v1/webhooks` | Create webhook configuration |

---

## 13. Appendices

### Appendix A: Glossary

| Term | Definition |
|------|------------|
| **Alignment Score** | Cosine similarity between an entity's signal embedding and the North Star vector (0.0-1.0) |
| **North Star** | Composite 768-dimensional vector representing ideal organizational alignment |
| **TNCS** | True North Constellation System - the physics-based visualization model |

### Appendix B: Environment Variables

```bash
# Core Configuration
DATABASE_ADMIN_URL=postgresql://admin:xxx@localhost:5432/leapable
SQLITE_DATA_DIR=/var/data/tenants/sqlite
REDIS_URL=redis://localhost:6379/0

# External Services
SALAD_API_URL=https://api.salad.com/v1
SALAD_API_KEY=xxx

# Embedding Model (Local ONNX)
EMBEDDING_MODEL_PATH=/models/nomic-embed-text-v1.5-quantized.onnx
EMBEDDING_MODEL_NAME=nomic-ai/nomic-embed-text-v1.5
EMBEDDING_DIMENSION=768
EMBEDDING_MAX_SEQ_LENGTH=8192

# Security
JWT_SECRET_KEY=xxx
ENCRYPTION_MASTER_KEY=xxx
AWS_KMS_KEY_ARN=arn:aws:kms:us-east-1:xxx:key/xxx

# Feature Flags
ENABLE_WEBHOOK_ENGINE=true
ENABLE_TRANSCRIPTION_RELAY=true
MAX_DOCUMENT_SIZE_MB=50

# Observability
SENTRY_DSN=https://xxx@sentry.io/xxx
LOG_LEVEL=INFO
```

### Appendix C: Server System Requirements

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| **RAM** | 4 GB available | 8 GB available |
| **Disk** | 1 GB for model | 2 GB total |
| **CPU** | 4 cores with AVX2 | 8+ cores |
| **Inference Time** | 200-500ms per embedding | 100-200ms |

### Appendix D: Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2024-11-26 | System Architect | Initial PRD release |
| 1.1.0 | 2024-11-26 | System Architect | Updated to nomic-embed-text-v1.5 (768 dims, 8192 tokens, local ONNX) |

---

*— End of Document —*
