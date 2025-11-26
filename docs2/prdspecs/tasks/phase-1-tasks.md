# Phase 1 Task Decomposition: Foundation & Tenant Management

**Phase ID:** PHASE-01
**Phase Name:** Foundation (Weeks 1-4)
**Version:** 1.0
**Status:** Ready
**Last Updated:** 2025-11-26

---

## Overview

Phase 1 establishes the foundational architecture for the Leapable Web Platform. This phase focuses on database provisioning, tenant isolation, authentication systems, and core API infrastructure. All tasks in this phase are **critical path** items that unlock subsequent development phases.

**Success Criteria:**
- Tenant provisioning completes in <30 seconds (p95)
- Cross-tenant access architecturally impossible
- API key authentication operational
- Health checks and observability in place
- Development environment deployable

**Duration:** 4 weeks
**Total Tasks:** 15
**Critical Path Tasks:** 10

---

## Task Dependency Graph

```
TASK-001 (PostgreSQL)
    ├─→ TASK-002 (Tenant Schemas)
    │       ├─→ TASK-004 (TenantFactory)
    │       │       ├─→ TASK-005 (TenantDBPool)
    │       │       └─→ TASK-006 (API Key Auth)
    │       └─→ TASK-007 (Tenant Context)
    └─→ TASK-003 (SQLite Support)
            └─→ TASK-004

TASK-006, TASK-007
    └─→ TASK-008 (FastAPI Bootstrap)
            ├─→ TASK-009 (Health Check)
            ├─→ TASK-010 (Rate Limiting)
            └─→ TASK-012 (Error Standardization)

TASK-011 (Redis) → TASK-010

TASK-013 (Logging) → All Tasks
TASK-014 (Integration Tests) → All API Tasks
TASK-015 (Deployment) → All Tasks
```

---

<parameter name="content"># Phase 1 Task Decomposition: Foundation & Tenant Management

**Phase ID:** PHASE-01
**Phase Name:** Foundation (Weeks 1-4)
**Version:** 1.0
**Status:** Ready
**Last Updated:** 2025-11-26

---

## Overview

Phase 1 establishes the foundational architecture for the Leapable Web Platform. This phase focuses on database provisioning, tenant isolation, authentication systems, and core API infrastructure. All tasks in this phase are **critical path** items that unlock subsequent development phases.

**Success Criteria:**
- Tenant provisioning completes in <30 seconds (p95)
- Cross-tenant access architecturally impossible
- API key authentication operational
- Health checks and observability in place
- Development environment deployable

**Duration:** 4 weeks
**Total Tasks:** 15
**Critical Path Tasks:** 10

---

## Task Dependency Graph

```
TASK-001 (PostgreSQL)
    ├─→ TASK-002 (Tenant Schemas)
    │       ├─→ TASK-004 (TenantFactory)
    │       │       ├─→ TASK-005 (TenantDBPool)
    │       │       └─→ TASK-006 (API Key Auth)
    │       └─→ TASK-007 (Tenant Context)
    └─→ TASK-003 (SQLite Support)
            └─→ TASK-004

TASK-006, TASK-007
    └─→ TASK-008 (FastAPI Bootstrap)
            ├─→ TASK-009 (Health Check)
            ├─→ TASK-010 (Rate Limiting)
            └─→ TASK-012 (Error Standardization)

TASK-011 (Redis) → TASK-010

TASK-013 (Logging) → All Tasks
TASK-014 (Integration Tests) → All API Tasks
TASK-015 (Deployment) → All Tasks
```

---

## TASK-001: Setup PostgreSQL Database with Schema Migrations

<task_spec id="TASK-001" version="1.0">

<metadata>
  <title>Setup PostgreSQL Database with Schema Migrations</title>
  <status>ready</status>
  <implements>
    <requirement_ref>REQ-TENANT-01</requirement_ref>
    <requirement_ref>REQ-TENANT-05</requirement_ref>
    <requirement_ref>REQ-TENANT-07</requirement_ref>
  </implements>
  <depends_on></depends_on>
  <estimated_complexity>medium</estimated_complexity>
  <estimated_hours>8-12</estimated_hours>
</metadata>

<context>
Create the central PostgreSQL registry database for tenant metadata and configure Alembic for schema version control. This is the foundation for all tenant isolation architecture.
</context>

<prerequisites>
  <check>PostgreSQL 15+ installed locally or accessible via connection string</check>
  <check>Python 3.10+ environment configured</check>
  <check>Alembic and asyncpg libraries installable</check>
  <check>pgvector extension available (check with CREATE EXTENSION IF NOT EXISTS vector)</check>
</prerequisites>

<scope>
  <in_scope>
    - Create leapable_registry database
    - Configure Alembic with async PostgreSQL support
    - Create tenants table migration
    - Create api_keys table migration
    - Enable pgvector extension
    - Create indexes for performance
    - Configure environment variable management
  </in_scope>
  <out_of_scope>
    - Tenant-scoped table schemas (TASK-002)
    - SQLite database configuration (TASK-003)
    - Connection pooling logic (TASK-005)
  </out_of_scope>
</scope>

<pseudo_code>
Setup:
  1. Create PostgreSQL database: leapable_registry
  2. Install dependencies:
     - alembic
     - asyncpg
     - sqlalchemy[asyncio]
  3. Initialize Alembic: alembic init migrations
  4. Configure alembic.ini:
     - sqlalchemy.url = postgresql+asyncpg://user:pass@localhost/leapable_registry
     - Use env vars for credentials

Migration 001_create_registry_tables.py:
  def upgrade():
    # Tenants table
    op.create_table(
      'tenants',
      sa.Column('tenant_id', sa.UUID(), primary_key=True, server_default=sa.text('gen_random_uuid()')),
      sa.Column('name', sa.String(255), nullable=False),
      sa.Column('slug', sa.String(100), unique=True, nullable=False),
      sa.Column('db_type', sa.Enum('sqlite', 'postgresql', name='db_type_enum'), nullable=False),
      sa.Column('db_connection_string', sa.Text(), nullable=False),  # Encrypted
      sa.Column('tier', sa.Enum('starter', 'professional', 'enterprise', name='tier_enum'), nullable=False),
      sa.Column('status', sa.String(20), default='active', nullable=False),
      sa.Column('settings', sa.JSON(), default={}),
      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False),
      sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False)
    )

    # Indexes
    op.create_index('idx_tenants_slug', 'tenants', ['slug'])
    op.create_index('idx_tenants_status', 'tenants', ['status'])

    # API Keys table
    op.create_table(
      'api_keys',
      sa.Column('api_key_id', sa.UUID(), primary_key=True, server_default=sa.text('gen_random_uuid()')),
      sa.Column('tenant_id', sa.UUID(), sa.ForeignKey('tenants.tenant_id', ondelete='CASCADE'), nullable=False),
      sa.Column('key_hash', sa.String(64), unique=True, nullable=False),  # SHA-256
      sa.Column('key_prefix', sa.String(50), nullable=False),  # lp_{tier}_{prefix}
      sa.Column('name', sa.String(255)),
      sa.Column('scopes', sa.ARRAY(sa.String()), default=['read', 'write']),
      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('NOW()'), nullable=False),
      sa.Column('last_used_at', sa.TIMESTAMP(timezone=True)),
      sa.Column('expires_at', sa.TIMESTAMP(timezone=True)),
      sa.Column('is_active', sa.Boolean(), default=True, nullable=False)
    )

    # Indexes
    op.create_index('idx_api_keys_hash', 'api_keys', ['key_hash'])
    op.create_index('idx_api_keys_tenant', 'api_keys', ['tenant_id'])
    op.create_index('idx_api_keys_prefix', 'api_keys', ['key_prefix'])

    # Enable pgvector
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')

  def downgrade():
    op.drop_table('api_keys')
    op.drop_table('tenants')
    op.execute('DROP TYPE IF EXISTS db_type_enum')
    op.execute('DROP TYPE IF EXISTS tier_enum')

Environment Configuration (src/core/config.py):
  from pydantic_settings import BaseSettings

  class Settings(BaseSettings):
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "leapable_registry"

    @property
    def DATABASE_URL(self) -> str:
      return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    class Config:
      env_file = ".env"

Database Connection Manager (src/core/database/connection.py):
  from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
  from sqlalchemy.orm import sessionmaker

  engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_size=5,
    max_overflow=10
  )

  async_session_maker = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
  )

  async def get_registry_session() -> AsyncSession:
    async with async_session_maker() as session:
      yield session
</pseudo_code>

<files_to_create>
  <file path="alembic.ini">Alembic configuration with async PostgreSQL</file>
  <file path="migrations/env.py">Alembic environment setup for async migrations</file>
  <file path="migrations/versions/001_create_registry_tables.py">Initial migration for tenants and api_keys</file>
  <file path="src/core/config.py">Environment configuration with Pydantic Settings</file>
  <file path="src/core/database/__init__.py">Database package init</file>
  <file path="src/core/database/connection.py">Registry database connection manager</file>
  <file path="src/core/database/models.py">SQLAlchemy models for Tenant and APIKey</file>
  <file path=".env.example">Example environment variables</file>
  <file path="requirements.txt">Python dependencies</file>
</files_to_create>

<validation_criteria>
  <criterion>alembic upgrade head runs without errors</criterion>
  <criterion>tenants table exists with all columns and correct types</criterion>
  <criterion>api_keys table exists with foreign key constraint to tenants</criterion>
  <criterion>pgvector extension is enabled (SELECT * FROM pg_extension WHERE extname='vector')</criterion>
  <criterion>Indexes exist on tenant_id, key_hash, slug, and status columns</criterion>
  <criterion>db_type_enum and tier_enum types created</criterion>
  <criterion>Environment variables loaded from .env file correctly</criterion>
  <criterion>Connection to database succeeds with async session</criterion>
</validation_criteria>

<test_commands>
  <command>alembic upgrade head</command>
  <command>psql -d leapable_registry -c "\dt"</command>
  <command>psql -d leapable_registry -c "\d tenants"</command>
  <command>psql -d leapable_registry -c "\d api_keys"</command>
  <command>psql -d leapable_registry -c "SELECT * FROM pg_extension WHERE extname='vector'"</command>
  <command>python -c "from src.core.database.connection import get_registry_session; print('Connection test passed')"</command>
</test_commands>

</task_spec>

---

## TASK-002: Create Tenant-Scoped Table Migrations

<task_spec id="TASK-002" version="1.0">

<metadata>
  <title>Create Tenant-Scoped Database Table Migrations</title>
  <status>ready</status>
  <implements>
    <requirement_ref>REQ-TENANT-01</requirement_ref>
    <requirement_ref>REQ-TENANT-10</requirement_ref>
  </implements>
  <depends_on>
    <task_ref>TASK-001</task_ref>
  </depends_on>
  <estimated_complexity>high</estimated_complexity>
  <estimated_hours>16-20</estimated_hours>
</metadata>

<context>
Create Alembic migrations for the tenant-scoped database schema that will be applied to each isolated tenant database (PostgreSQL schemas or SQLite files). These tables store customer data and must NEVER exist in the central registry.
</context>

<prerequisites>
  <check>TASK-001 completed (registry database setup)</check>
  <check>pgvector extension available</check>
  <check>Understanding of tenant isolation requirements</check>
</prerequisites>

<scope>
  <in_scope>
    - Migration 002: company_profile table with vector columns
    - Migration 003: source_documents table
    - Migration 004: vector_definitions table with pgvector/sqlite-vec
    - Migration 005: alignment_insights table
    - Migration 006: sub_tenants and org_units tables
    - Migration 007: webhook_configurations and webhook_delivery_log
    - Migration 008: relay_jobs table
    - HNSW vector indexes for performance
  </in_scope>
  <out_of_scope>
    - Actual tenant provisioning logic (TASK-004)
    - Data seeding or fixtures
    - Multi-region support
  </out_of_scope>
</scope>

<pseudo_code>
Migration Strategy:
  - Create separate migration files for tenant schema
  - Migrations will be applied to each tenant database independently
  - Support both PostgreSQL (VECTOR type) and SQLite (BLOB for vectors)

Migration 002_create_company_profile.py:
  def upgrade():
    op.create_table(
      'company_profile',
      sa.Column('id', sa.UUID(), primary_key=True, server_default=text('gen_random_uuid()')),
      sa.Column('company_name', sa.String(255), nullable=False),
      sa.Column('industry', sa.String(100)),
      sa.Column('employee_count_range', sa.String(50)),

      # MVV Text
      sa.Column('mission_statement', sa.Text()),
      sa.Column('vision_statement', sa.Text()),
      sa.Column('core_values', sa.JSON()),  # [{name, description}]

      # Computed Vectors (768 dimensions)
      sa.Column('mission_vector', Vector(768)),  # pgvector type
      sa.Column('vision_vector', Vector(768)),
      sa.Column('values_vectors', sa.JSON()),  # {value_name: vector_id}
      sa.Column('north_star_composite', Vector(768)),

      # Configuration
      sa.Column('vector_weights', sa.JSON(), default={"mission": 0.30, "vision": 0.30, "values": 0.40}),
      sa.Column('autonomy_radius_default', sa.Float(), default=0.3),
      sa.Column('north_star_version', sa.Integer(), default=1),
      sa.Column('north_star_last_updated', sa.TIMESTAMP(timezone=True)),

      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()'), nullable=False),
      sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()'), nullable=False)
    )

    # Vector similarity index
    op.execute('''
      CREATE INDEX idx_company_profile_north_star
      ON company_profile
      USING ivfflat (north_star_composite vector_cosine_ops)
      WITH (lists = 100)
    ''')

Migration 003_create_source_documents.py:
  def upgrade():
    op.create_table(
      'source_documents',
      sa.Column('id', sa.UUID(), primary_key=True),
      sa.Column('filename', sa.String(255), nullable=False),
      sa.Column('file_type', sa.String(50), nullable=False),
      sa.Column('file_size_bytes', sa.BigInteger(), nullable=False),
      sa.Column('file_hash', sa.String(64), nullable=False),  # SHA-256
      sa.Column('s3_key', sa.Text(), nullable=False),

      # Processing Status
      sa.Column('processing_status', sa.String(20), default='pending'),
      sa.Column('processing_job_id', sa.UUID()),
      sa.Column('processing_error', sa.Text()),

      # Extraction Metadata
      sa.Column('text_content', sa.Text()),
      sa.Column('extraction_metadata', sa.JSON()),
      sa.Column('token_count', sa.Integer()),
      sa.Column('chunk_count', sa.Integer(), default=0),

      sa.Column('uploaded_by', sa.UUID()),
      sa.Column('uploaded_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()')),
      sa.Column('processed_at', sa.TIMESTAMP(timezone=True))
    )

    op.create_index('idx_source_documents_status', 'source_documents', ['processing_status'])
    op.create_index('idx_source_documents_hash', 'source_documents', ['file_hash'])

Migration 004_create_vector_definitions.py:
  def upgrade():
    op.create_table(
      'vector_definitions',
      sa.Column('id', sa.UUID(), primary_key=True),
      sa.Column('source_document_id', sa.UUID(), sa.ForeignKey('source_documents.id'), nullable=False),
      sa.Column('chunk_index', sa.Integer(), nullable=False),
      sa.Column('chunk_text', sa.Text(), nullable=False),

      # Embedding Vector (768 dimensions)
      sa.Column('embedding', Vector(768), nullable=False),

      # Metadata
      sa.Column('vector_type', sa.String(50)),  # mission, vision, value, document, signal
      sa.Column('value_association', sa.String(100)),
      sa.Column('confidence_score', sa.Float()),

      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()'))
    )

    op.create_index('idx_vector_definitions_document', 'vector_definitions', ['source_document_id'])
    op.create_index('idx_vector_definitions_type', 'vector_definitions', ['vector_type'])

    # HNSW index for fast vector similarity search
    op.execute('''
      CREATE INDEX idx_vector_definitions_embedding
      ON vector_definitions
      USING ivfflat (embedding vector_cosine_ops)
      WITH (lists = 100)
    ''')

Migration 005_create_alignment_insights.py:
  def upgrade():
    op.create_table(
      'alignment_insights',
      sa.Column('id', sa.UUID(), primary_key=True),
      sa.Column('employee_id', sa.UUID(), nullable=False),
      sa.Column('orgunit_id', sa.UUID()),

      sa.Column('assessment_timestamp', sa.TIMESTAMP(timezone=True), server_default=text('NOW()')),

      # Alignment Scores
      sa.Column('composite_score', sa.Float(), nullable=False),
      sa.Column('mission_alignment', sa.Float()),
      sa.Column('vision_alignment', sa.Float()),
      sa.Column('values_alignment', sa.JSON()),  # {value_name: score}

      # Signal Metadata
      sa.Column('signal_type', sa.String(50), nullable=False),  # email, meeting, document, chat
      sa.Column('signal_hash', sa.String(64), unique=True, nullable=False),  # SHA-256
      sa.Column('signal_summary', sa.Text()),

      # TNCS Orbital Position
      sa.Column('orbital_position', sa.JSON(), nullable=False),  # {angle, distance, velocity}
      sa.Column('decay_rate', sa.Float()),
      sa.Column('north_star_version', sa.Integer(), nullable=False),

      # Feedback
      sa.Column('is_disputed', sa.Boolean(), default=False),
      sa.Column('dispute_reason', sa.Text()),

      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()'))
    )

    op.create_index('idx_alignment_insights_employee', 'alignment_insights', ['employee_id', 'assessment_timestamp'])
    op.create_index('idx_alignment_insights_orgunit', 'alignment_insights', ['orgunit_id', 'assessment_timestamp'])
    op.create_index('idx_alignment_insights_signal_hash', 'alignment_insights', ['signal_hash'])

Migration 006_create_organizational_hierarchy.py:
  def upgrade():
    op.create_table(
      'sub_tenants',
      sa.Column('subtenant_id', sa.UUID(), primary_key=True),
      sa.Column('name', sa.String(255), nullable=False),
      sa.Column('north_star_vector_id', sa.UUID()),  # NULL = inherit parent
      sa.Column('settings', sa.JSON(), default={}),
      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()'))
    )

    op.create_table(
      'org_units',
      sa.Column('orgunit_id', sa.UUID(), primary_key=True),
      sa.Column('subtenant_id', sa.UUID(), sa.ForeignKey('sub_tenants.subtenant_id', ondelete='CASCADE')),
      sa.Column('name', sa.String(255), nullable=False),
      sa.Column('manager_user_id', sa.UUID()),
      sa.Column('autonomy_radius', sa.Float(), default=0.3),
      sa.Column('settings', sa.JSON(), default={}),
      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()'))
    )

Migration 007_create_webhook_system.py:
  def upgrade():
    op.create_table(
      'webhook_configurations',
      sa.Column('webhook_id', sa.UUID(), primary_key=True),
      sa.Column('name', sa.String(255), nullable=False),
      sa.Column('url', sa.Text(), nullable=False),
      sa.Column('auth_token_hash', sa.String(64)),  # SHA-256

      sa.Column('trigger_rules', sa.JSON(), nullable=False),

      sa.Column('is_active', sa.Boolean(), default=True),
      sa.Column('validation_status', sa.String(20), default='pending'),
      sa.Column('last_delivery_attempt', sa.TIMESTAMP(timezone=True)),
      sa.Column('consecutive_failures', sa.Integer(), default=0),

      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()')),
      sa.Column('created_by', sa.UUID())
    )

    op.create_index('idx_webhook_configurations_active', 'webhook_configurations', ['is_active'])

    op.create_table(
      'webhook_delivery_log',
      sa.Column('delivery_id', sa.UUID(), primary_key=True),
      sa.Column('webhook_id', sa.UUID(), sa.ForeignKey('webhook_configurations.webhook_id', ondelete='CASCADE')),

      sa.Column('payload', sa.JSON(), nullable=False),
      sa.Column('signature', sa.String(128)),

      sa.Column('http_status_code', sa.Integer()),
      sa.Column('response_body', sa.Text()),
      sa.Column('duration_ms', sa.Integer()),

      sa.Column('delivery_status', sa.String(20), nullable=False),
      sa.Column('retry_count', sa.Integer(), default=0),
      sa.Column('error_message', sa.Text()),

      sa.Column('attempted_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()'))
    )

    op.create_index('idx_webhook_delivery_webhook', 'webhook_delivery_log', ['webhook_id', 'attempted_at'])
    op.create_index('idx_webhook_delivery_status', 'webhook_delivery_log', ['delivery_status'])

Migration 008_create_relay_jobs.py:
  def upgrade():
    op.create_table(
      'relay_jobs',
      sa.Column('relay_job_id', sa.UUID(), primary_key=True),
      sa.Column('audio_hash', sa.String(64), nullable=False),  # SHA-256

      sa.Column('status', sa.String(20), default='pending'),

      sa.Column('transcript', sa.Text()),
      sa.Column('word_count', sa.Integer()),
      sa.Column('confidence_score', sa.Float()),
      sa.Column('language_detected', sa.String(10)),

      sa.Column('error_code', sa.String(50)),
      sa.Column('error_message', sa.Text()),

      sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=text('NOW()')),
      sa.Column('completed_at', sa.TIMESTAMP(timezone=True))
    )

    # Composite index for deduplication (same hash, same day)
    op.create_index('idx_relay_jobs_hash_date', 'relay_jobs', ['audio_hash', sa.text("DATE(created_at)")])
    op.create_index('idx_relay_jobs_status', 'relay_jobs', ['status'])

    # Unique constraint for deduplication
    op.create_unique_constraint('uq_relay_jobs_hash_date', 'relay_jobs', ['audio_hash', sa.text("DATE(created_at)")])
</pseudo_code>

<files_to_create>
  <file path="migrations/versions/002_create_company_profile.py">Company profile table with vectors</file>
  <file path="migrations/versions/003_create_source_documents.py">Document metadata table</file>
  <file path="migrations/versions/004_create_vector_definitions.py">Vector embeddings table with HNSW index</file>
  <file path="migrations/versions/005_create_alignment_insights.py">Alignment scores and TNCS data</file>
  <file path="migrations/versions/006_create_organizational_hierarchy.py">SubTenants and OrgUnits</file>
  <file path="migrations/versions/007_create_webhook_system.py">Webhooks and delivery logs</file>
  <file path="migrations/versions/008_create_relay_jobs.py">Transcription relay jobs</file>
  <file path="src/core/database/models_tenant.py">SQLAlchemy models for tenant tables</file>
</files_to_create>

<validation_criteria>
  <criterion>All 7 tenant-scoped migrations run successfully on fresh PostgreSQL schema</criterion>
  <criterion>All tables have appropriate indexes and foreign key constraints</criterion>
  <criterion>Vector columns use pgvector VECTOR(768) type</criterion>
  <criterion>HNSW/IVFFlat indexes created on vector columns</criterion>
  <criterion>Timestamp columns use timezone-aware types</criterion>
  <criterion>JSON columns use JSONB for PostgreSQL</criterion>
  <criterion>No tenant_id column exists (architectural isolation enforced)</criterion>
  <criterion>Unique constraints on signal_hash and relay job deduplication work</criterion>
</validation_criteria>

<test_commands>
  <command>alembic upgrade 002  # Test company_profile migration</command>
  <command>alembic upgrade 008  # Test all migrations</command>
  <command>psql -d test_tenant_schema -c "\d company_profile"</command>
  <command>psql -d test_tenant_schema -c "\d vector_definitions"</command>
  <command>psql -d test_tenant_schema -c "SELECT indexname FROM pg_indexes WHERE tablename = 'vector_definitions'"</command>
  <command>python -m pytest tests/test_tenant_migrations.py</command>
</test_commands>

</task_spec>

---

## TASK-003: Implement SQLite Database Support

<task_spec id="TASK-003" version="1.0">

<metadata>
  <title>Implement SQLite Database Support with Encryption</title>
  <status>ready</status>
  <implements>
    <requirement_ref>REQ-TENANT-01</requirement_ref>
    <requirement_ref>REQ-TENANT-04</requirement_ref>
  </implements>
  <depends_on>
    <task_ref>TASK-001</task_ref>
  </depends_on>
  <estimated_complexity>medium</estimated_complexity>
  <estimated_hours>10-14</estimated_hours>
</metadata>

<context>
Implement SQLite database support for SMB/Starter tier tenants with sqlcipher encryption at rest. SQLite databases are file-based, providing perfect isolation with zero possibility of cross-tenant queries.
</context>

<prerequisites>
  <check>SQLite 3.40+ installed</check>
  <check>sqlcipher3 library available</check>
  <check>sqlite-vec extension available for vector search</check>
  <check>AWS Secrets Manager credentials configured</check>
</prerequisites>

<scope>
  <in_scope>
    - SQLite database file creation with encryption
    - sqlite-vec extension integration for vector search
    - Adaptation of tenant migrations for SQLite
    - File permissions and security
    - Encryption key management via AWS Secrets Manager
  </in_scope>
  <out_of_scope>
    - SQLite to PostgreSQL migration logic (Phase 2)
    - Multi-file sharding for large databases
    - WAL mode optimization (can be added later)
  </out_of_scope>
</scope>

<pseudo_code>
SQLite Configuration:
  Base Path: {SQLITE_DATA_DIR}/tenant_{uuid}.db
  Encryption: sqlcipher with AES-256
  Extensions: sqlite-vec for vector similarity search

Directory Structure:
  /var/lib/leapable/sqlite/
    ├── tenant_550e8400-e29b-41d4-a716-446655440000.db
    ├── tenant_660f9511-f3ac-52e5-b827-557766551111.db
    └── ...

Encryption Key Management:
  1. Generate AES-256 key (32 bytes random)
  2. Store in AWS Secrets Manager:
     - Key ID: tenant_{uuid}_encryption_key
     - Value: base64-encoded key
  3. Retrieve key on database access
  4. Apply PRAGMA key = '{key}' before any queries

SQLite Connection Manager (src/core/database/sqlite_manager.py):
  import sqlite3
  from sqlcipher3 import dbapi2 as sqlcipher

  class SQLiteManager:
    def __init__(self, data_dir: str):
      self.data_dir = Path(data_dir)
      self.data_dir.mkdir(parents=True, exist_ok=True)

    async def create_database(self, tenant_id: str, encryption_key: str) -> Path:
      db_path = self.data_dir / f"tenant_{tenant_id}.db"

      # Create encrypted database
      conn = sqlcipher.connect(str(db_path))
      conn.execute(f"PRAGMA key = '{encryption_key}'")
      conn.execute("PRAGMA cipher_page_size = 4096")
      conn.execute("PRAGMA kdf_iter = 64000")

      # Enable WAL mode for better concurrency
      conn.execute("PRAGMA journal_mode = WAL")

      # Load sqlite-vec extension
      conn.enable_load_extension(True)
      conn.execute("SELECT load_extension('vec0')")
      conn.enable_load_extension(False)

      conn.close()

      # Set file permissions to 600 (owner read/write only)
      os.chmod(db_path, 0o600)

      return db_path

    async def get_connection(self, tenant_id: str, encryption_key: str):
      db_path = self.data_dir / f"tenant_{tenant_id}.db"

      if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

      conn = sqlcipher.connect(str(db_path))
      conn.execute(f"PRAGMA key = '{encryption_key}'")

      # Load sqlite-vec extension
      conn.enable_load_extension(True)
      conn.execute("SELECT load_extension('vec0')")
      conn.enable_load_extension(False)

      return conn

SQLite Migration Adapter:
  - Adapt PostgreSQL migrations for SQLite
  - Replace VECTOR(768) with BLOB
  - Replace JSONB with JSON
  - Replace gen_random_uuid() with custom UUID function
  - Replace NOW() with CURRENT_TIMESTAMP

Migration 002_sqlite_company_profile.py:
  def upgrade_sqlite(connection):
    connection.execute('''
      CREATE TABLE company_profile (
        id TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
        company_name TEXT NOT NULL,
        industry TEXT,
        employee_count_range TEXT,

        mission_statement TEXT,
        vision_statement TEXT,
        core_values TEXT,  -- JSON string

        mission_vector BLOB,  -- 768 * 4 bytes = 3072 bytes
        vision_vector BLOB,
        values_vectors TEXT,  -- JSON
        north_star_composite BLOB,

        vector_weights TEXT DEFAULT '{"mission": 0.30, "vision": 0.30, "values": 0.40}',
        autonomy_radius_default REAL DEFAULT 0.3,
        north_star_version INTEGER DEFAULT 1,
        north_star_last_updated TEXT,

        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
      )
    ''')

    # Create virtual table for vector similarity search
    connection.execute('''
      CREATE VIRTUAL TABLE vec_north_star USING vec0(
        id TEXT PRIMARY KEY,
        embedding BLOB(768)
      )
    ''')

Vector Storage Helpers:
  import struct
  import numpy as np

  def vector_to_blob(vector: np.ndarray) -> bytes:
    """Convert 768-dim vector to SQLite BLOB"""
    assert vector.shape == (768,), "Vector must be 768 dimensions"
    return struct.pack('768f', *vector.tolist())

  def blob_to_vector(blob: bytes) -> np.ndarray:
    """Convert SQLite BLOB back to numpy vector"""
    floats = struct.unpack('768f', blob)
    return np.array(floats, dtype=np.float32)

File Permissions Verification:
  import stat

  def verify_sqlite_security(db_path: Path):
    # Check file permissions are 600
    st = os.stat(db_path)
    perms = stat.S_IMODE(st.st_mode)
    assert perms == 0o600, f"Insecure permissions: {oct(perms)}"

    # Attempt to read file without encryption key (should fail)
    try:
      conn = sqlite3.connect(str(db_path))
      conn.execute("SELECT * FROM company_profile")
      raise AssertionError("Database not encrypted!")
    except sqlite3.DatabaseError:
      pass  # Expected: file is encrypted
</pseudo_code>

<files_to_create>
  <file path="src/core/database/sqlite_manager.py">SQLite connection and file management</file>
  <file path="src/core/database/sqlite_migrations.py">SQLite-adapted migration runner</file>
  <file path="src/core/database/vector_utils.py">Vector BLOB conversion utilities</file>
  <file path="migrations/sqlite/002_create_company_profile.sql">SQLite company_profile schema</file>
  <file path="migrations/sqlite/003_create_source_documents.sql">SQLite source_documents schema</file>
  <file path="migrations/sqlite/004_create_vector_definitions.sql">SQLite vectors with vec0</file>
  <file path="migrations/sqlite/005_create_alignment_insights.sql">SQLite alignment insights</file>
  <file path="migrations/sqlite/006_create_organizational_hierarchy.sql">SQLite org hierarchy</file>
  <file path="migrations/sqlite/007_create_webhook_system.sql">SQLite webhooks</file>
  <file path="migrations/sqlite/008_create_relay_jobs.sql">SQLite relay jobs</file>
  <file path="tests/test_sqlite_encryption.py">Encryption verification tests</file>
</files_to_create>

<validation_criteria>
  <criterion>SQLite database created with encryption enabled</criterion>
  <criterion>File permissions set to 600 (owner read/write only)</criterion>
  <criterion>Encryption key stored in AWS Secrets Manager</criterion>
  <criterion>sqlite-vec extension loads successfully</criterion>
  <criterion>All tenant tables created with correct schema</criterion>
  <criterion>Vector BLOB storage and retrieval work correctly (768 floats)</criterion>
  <criterion>Attempting to read database without key fails with DatabaseError</criterion>
  <criterion>JSON columns store and parse correctly</criterion>
  <criterion>UUID generation works without PostgreSQL functions</criterion>
</validation_criteria>

<test_commands>
  <command>python -m pytest tests/test_sqlite_encryption.py::test_create_encrypted_database</command>
  <command>python -m pytest tests/test_sqlite_encryption.py::test_file_permissions</command>
  <command>python -m pytest tests/test_sqlite_encryption.py::test_encryption_key_required</command>
  <command>python -m pytest tests/test_sqlite_migrations.py::test_all_migrations</command>
  <command>python -m pytest tests/test_vector_utils.py::test_vector_blob_conversion</command>
</test_commands>

</task_spec>

---

## TASK-004: Build TenantFactory Service (provision_tenant)

<task_spec id="TASK-004" version="1.0">

<metadata>
  <title>Build TenantFactory Service for Tenant Provisioning</title>
  <status>ready</status>
  <implements>
    <requirement_ref>REQ-TENANT-01</requirement_ref>
    <requirement_ref>REQ-TENANT-03</requirement_ref>
    <requirement_ref>REQ-TENANT-05</requirement_ref>
    <requirement_ref>REQ-TENANT-06</requirement_ref>
    <requirement_ref>REQ-TENANT-08</requirement_ref>
    <requirement_ref>REQ-TENANT-09</requirement_ref>
  </implements>
  <depends_on>
    <task_ref>TASK-002</task_ref>
    <task_ref>TASK-003</task_ref>
  </depends_on>
  <estimated_complexity>high</estimated_complexity>
  <estimated_hours>20-28</estimated_hours>
</metadata>

<context>
Implement the core TenantFactory service that provisions isolated databases for new tenants. This is the most critical component for tenant isolation architecture. Must complete provisioning in <30 seconds with full rollback on failure.
</context>

<prerequisites>
  <check>TASK-001, TASK-002, TASK-003 completed</check>
  <check>AWS Secrets Manager access configured</check>
  <check>S3 bucket for document storage created</check>
  <check>PostgreSQL admin credentials available</check>
</prerequisites>

<scope>
  <in_scope>
    - TenantFactory class with provision_tenant method
    - PostgreSQL schema provisioning with dedicated roles
    - SQLite file provisioning with encryption
    - Alembic migration application to new databases
    - API key generation (lp_{tier}_{prefix}_{suffix} format)
    - Encryption key generation and Secrets Manager storage
    - Tenant registry record creation
    - Connection string encryption
    - Comprehensive error handling and rollback logic
  </in_scope>
  <out_of_scope>
    - Tenant upgrade/downgrade (Phase 2)
    - Multi-region support
    - Billing integration
    - Email notifications
  </out_of_scope>
</scope>

<pseudo_code>
TenantFactory Class (src/services/tenant_factory.py):
  import secrets
  import hashlib
  from cryptography.fernet import Fernet
  from sqlalchemy import create_engine

  class TenantFactory:
    def __init__(
      self,
      registry_session,
      secrets_manager,
      sqlite_manager,
      postgres_admin_conn
    ):
      self.registry = registry_session
      self.secrets = secrets_manager
      self.sqlite = sqlite_manager
      self.postgres = postgres_admin_conn
      self.master_encryption_key = self._get_master_key()

    async def provision_tenant(
      self,
      tenant_name: str,
      tier: Literal["starter", "professional", "enterprise"],
      slug: str = None
    ) -> TenantProvisioningResult:
      """
      Provisions a new tenant with isolated database.

      Completes in <30 seconds or rolls back.
      """
      start_time = time.time()
      tenant_id = str(uuid.uuid4())

      try:
        # Step 1: Validate inputs
        if not slug:
          slug = self._generate_slug(tenant_name)

        self._validate_slug_unique(slug)

        # Step 2: Determine database type based on tier
        db_type = "sqlite" if tier == "starter" else "postgresql"

        # Step 3: Provision database
        if db_type == "sqlite":
          db_config = await self._provision_sqlite(tenant_id, tenant_name)
        else:
          db_config = await self._provision_postgresql(tenant_id, tenant_name)

        # Step 4: Apply migrations to tenant database
        await self._apply_tenant_migrations(db_config)

        # Step 5: Generate and store API key
        api_key, key_hash, key_prefix = self._generate_api_key(tenant_id, tier)

        # Step 6: Encrypt connection string with master key
        encrypted_conn_str = self._encrypt_connection_string(db_config.connection_string)

        # Step 7: Create tenant record in registry
        tenant = await self._create_tenant_record(
          tenant_id=tenant_id,
          name=tenant_name,
          slug=slug,
          db_type=db_type,
          tier=tier,
          encrypted_conn_str=encrypted_conn_str,
          status="active"
        )

        # Step 8: Create API key record
        await self._create_api_key_record(
          tenant_id=tenant_id,
          key_hash=key_hash,
          key_prefix=key_prefix,
          scopes=["read", "write"]
        )

        elapsed = time.time() - start_time

        return TenantProvisioningResult(
          tenant_id=tenant_id,
          api_key=api_key,  # Return plaintext key ONCE
          db_type=db_type,
          provisioning_time_seconds=elapsed,
          status="success"
        )

      except Exception as e:
        # CRITICAL: Rollback all changes
        await self._rollback_provisioning(tenant_id, db_type)
        raise ProvisioningError(
          f"Tenant provisioning failed: {str(e)}",
          tenant_id=tenant_id,
          elapsed_seconds=time.time() - start_time
        )

    async def _provision_sqlite(self, tenant_id: str, tenant_name: str) -> DBConfig:
      """Creates SQLite file with encryption"""
      # Generate encryption key
      encryption_key = Fernet.generate_key().decode()

      # Store key in Secrets Manager
      await self.secrets.put_secret(
        name=f"tenant_{tenant_id}_encryption_key",
        value=encryption_key,
        tags={"tenant_id": tenant_id, "type": "sqlite_encryption"}
      )

      # Create encrypted database file
      db_path = await self.sqlite.create_database(tenant_id, encryption_key)

      return DBConfig(
        db_type="sqlite",
        connection_string=f"sqlite+aiosqlite:///{db_path}?encryption_key={encryption_key}",
        tenant_id=tenant_id
      )

    async def _provision_postgresql(self, tenant_id: str, tenant_name: str) -> DBConfig:
      """Creates PostgreSQL schema with dedicated role"""
      schema_name = f"tenant_{tenant_id.replace('-', '_')}"
      role_name = f"{schema_name}_role"
      role_password = secrets.token_urlsafe(32)

      try:
        # Create schema
        await self.postgres.execute(f"CREATE SCHEMA {schema_name}")

        # Create dedicated role
        await self.postgres.execute(f"""
          CREATE ROLE {role_name} WITH LOGIN PASSWORD '{role_password}'
        """)

        # Grant permissions ONLY to this schema
        await self.postgres.execute(f"""
          GRANT ALL ON SCHEMA {schema_name} TO {role_name}
        """)

        # Revoke access to other schemas
        await self.postgres.execute(f"""
          REVOKE ALL ON SCHEMA public FROM {role_name}
        """)

        # Enable pgvector extension in schema
        await self.postgres.execute(f"""
          CREATE EXTENSION IF NOT EXISTS vector SCHEMA {schema_name}
        """)

        # Store role password in Secrets Manager
        await self.secrets.put_secret(
          name=f"tenant_{tenant_id}_db_credentials",
          value=json.dumps({
            "username": role_name,
            "password": role_password,
            "schema": schema_name
          }),
          tags={"tenant_id": tenant_id, "type": "postgresql_credentials"}
        )

        connection_string = (
          f"postgresql+asyncpg://{role_name}:{role_password}"
          f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
          f"?options=-c%20search_path%3D{schema_name}"
        )

        return DBConfig(
          db_type="postgresql",
          connection_string=connection_string,
          tenant_id=tenant_id,
          schema_name=schema_name
        )

      except Exception as e:
        # Rollback schema and role creation
        await self.postgres.execute(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE")
        await self.postgres.execute(f"DROP ROLE IF EXISTS {role_name}")
        raise

    async def _apply_tenant_migrations(self, db_config: DBConfig):
      """Runs Alembic migrations on tenant database"""
      if db_config.db_type == "sqlite":
        await self._run_sqlite_migrations(db_config.connection_string)
      else:
        await self._run_alembic_migrations(db_config.connection_string)

    def _generate_api_key(self, tenant_id: str, tier: str) -> tuple[str, str, str]:
      """
      Generates API key: lp_{tier}_{tenant_prefix}_{random_suffix}

      Returns: (api_key, key_hash, key_prefix)
      """
      tier_code = {"starter": "start", "professional": "pro", "enterprise": "ent"}[tier]
      tenant_prefix = tenant_id.split('-')[0]  # First 8 chars
      random_suffix = secrets.token_urlsafe(24)  # 32 chars

      api_key = f"lp_{tier_code}_{tenant_prefix}_{random_suffix}"
      key_hash = hashlib.sha256(api_key.encode()).hexdigest()
      key_prefix = f"lp_{tier_code}_{tenant_prefix}"

      return api_key, key_hash, key_prefix

    def _encrypt_connection_string(self, conn_str: str) -> str:
      """Encrypts connection string with master key"""
      fernet = Fernet(self.master_encryption_key)
      return fernet.encrypt(conn_str.encode()).decode()

    async def _rollback_provisioning(self, tenant_id: str, db_type: str):
      """Comprehensive rollback on provisioning failure"""
      try:
        # Delete tenant record if created
        await self.registry.execute(
          "DELETE FROM tenants WHERE tenant_id = :id",
          {"id": tenant_id}
        )

        # Delete API key record if created
        await self.registry.execute(
          "DELETE FROM api_keys WHERE tenant_id = :id",
          {"id": tenant_id}
        )

        # Delete database
        if db_type == "sqlite":
          db_path = Path(f"{SQLITE_DATA_DIR}/tenant_{tenant_id}.db")
          if db_path.exists():
            db_path.unlink()
        else:
          schema_name = f"tenant_{tenant_id.replace('-', '_')}"
          role_name = f"{schema_name}_role"
          await self.postgres.execute(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE")
          await self.postgres.execute(f"DROP ROLE IF EXISTS {role_name}")

        # Delete secrets from Secrets Manager
        try:
          await self.secrets.delete_secret(f"tenant_{tenant_id}_encryption_key")
        except:
          pass

        try:
          await self.secrets.delete_secret(f"tenant_{tenant_id}_db_credentials")
        except:
          pass

      except Exception as rollback_error:
        # Log rollback failure but don't raise (already in error state)
        logger.critical(
          f"Rollback failed for tenant {tenant_id}: {rollback_error}",
          extra={"tenant_id": tenant_id, "db_type": db_type}
        )

Validation and Testing:
  - Test provisioning under load (10 concurrent requests)
  - Test rollback on mid-operation failure
  - Test provisioning time <30 seconds
  - Test API key format and hash storage
  - Test database isolation (cross-tenant query attempts)
  - Test encryption key retrieval
</pseudo_code>

<files_to_create>
  <file path="src/services/tenant_factory.py">TenantFactory service implementation</file>
  <file path="src/services/secrets_manager.py">AWS Secrets Manager wrapper</file>
  <file path="src/services/models.py">Pydantic models for TenantProvisioningResult, DBConfig</file>
  <file path="src/services/exceptions.py">Custom exceptions (ProvisioningError, RollbackError)</file>
  <file path="tests/test_tenant_factory.py">Unit tests for TenantFactory</file>
  <file path="tests/test_tenant_provisioning_integration.py">Integration tests for full provisioning flow</file>
  <file path="tests/test_rollback.py">Rollback scenario tests</file>
</files_to_create>

<validation_criteria>
  <criterion>Provisioning completes in <30 seconds for both SQLite and PostgreSQL</criterion>
  <criterion>API key format matches lp_{tier}_{prefix}_{suffix} pattern</criterion>
  <criterion>API key hash stored in registry (SHA-256)</criterion>
  <criterion>Plaintext API key returned once, never stored</criterion>
  <criterion>Encryption keys stored in Secrets Manager, not in code or database</criterion>
  <criterion>Connection strings encrypted with master key before storage</criterion>
  <criterion>Tenant record created with status='active'</criterion>
  <criterion>Migrations applied successfully to new tenant database</criterion>
  <criterion>Rollback deletes all partial changes on failure</criterion>
  <criterion>PostgreSQL role has access ONLY to its schema</criterion>
  <criterion>SQLite file has 600 permissions</criterion>
  <criterion>Concurrent provisioning (10 simultaneous) succeeds with no conflicts</criterion>
</validation_criteria>

<test_commands>
  <command>python -m pytest tests/test_tenant_factory.py::test_provision_sqlite_tenant</command>
  <command>python -m pytest tests/test_tenant_factory.py::test_provision_postgresql_tenant</command>
  <command>python -m pytest tests/test_tenant_factory.py::test_api_key_generation</command>
  <command>python -m pytest tests/test_tenant_provisioning_integration.py::test_full_provisioning_flow</command>
  <command>python -m pytest tests/test_rollback.py::test_rollback_on_migration_failure</command>
  <command>python -m pytest tests/test_rollback.py::test_rollback_on_schema_creation_failure</command>
  <command>python -m pytest tests/load/test_concurrent_provisioning.py --count=10</command>
</test_commands>

</task_spec>

---

## TASK-005: Implement TenantDBPool Connection Management

<task_spec id="TASK-005" version="1.0">

<metadata>
  <title>Implement Tenant Database Connection Pooling</title>
  <status>ready</status>
  <implements>
    <requirement_ref>REQ-TENANT-02</requirement_ref>
  </implements>
  <depends_on>
    <task_ref>TASK-004</task_ref>
  </depends_on>
  <estimated_complexity>medium</estimated_complexity>
  <estimated_hours>12-16</estimated_hours>
</metadata>

<context>
Implement efficient connection pooling for tenant databases. Each tenant gets a dedicated connection pool (5 min, 20 max connections) with automatic pool creation on first access and connection recycling.
</context>

<prerequisites>
  <check>TASK-004 completed (TenantFactory functional)</check>
  <check>SQLAlchemy async engine understanding</check>
  <check>Connection pool tuning knowledge</check>
</prerequisites>

<scope>
  <in_scope>
    - Per-tenant connection pool cache
    - Lazy pool initialization (create on first access)
    - Connection string decryption
    - Pool health monitoring (pre-ping)
    - Connection recycling after 1 hour
    - Pool eviction on tenant deletion
  </in_scope>
  <out_of_scope>
    - Read replica connection pooling (Phase 3)
    - Multi-region connection routing
    - Connection pool autoscaling
  </out_of_scope>
</scope>

<pseudo_code>
TenantDBPool Class (src/core/database/tenant_pool.py):
  from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
  from sqlalchemy.orm import sessionmaker
  from typing import Dict
  import asyncio

  class TenantDBPool:
    """
    Manages per-tenant database connection pools.

    Pools are created lazily on first access and cached in-memory.
    Each pool has 5-20 connections with 1-hour recycling.
    """

    def __init__(
      self,
      registry_session,
      secrets_manager,
      master_encryption_key: bytes
    ):
      self.registry = registry_session
      self.secrets = secrets_manager
      self.master_key = master_encryption_key

      # In-memory cache of tenant engines
      self._engine_cache: Dict[str, AsyncEngine] = {}
      self._cache_lock = asyncio.Lock()

    async def get_session(self, tenant_id: str) -> AsyncSession:
      """
      Returns database session for tenant.

      Automatically:
      - Creates engine pool on first access
      - Decrypts connection string
      - Configures pool settings
      - Validates connection health
      """
      engine = await self._get_or_create_engine(tenant_id)

      async_session_maker = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
      )

      async with async_session_maker() as session:
        yield session

    async def _get_or_create_engine(self, tenant_id: str) -> AsyncEngine:
      """
      Gets cached engine or creates new one.

      Thread-safe with async lock.
      """
      if tenant_id in self._engine_cache:
        return self._engine_cache[tenant_id]

      async with self._cache_lock:
        # Double-check after acquiring lock
        if tenant_id in self._engine_cache:
          return self._engine_cache[tenant_id]

        # Fetch tenant metadata from registry
        tenant = await self.registry.execute(
          "SELECT db_type, db_connection_string, status FROM tenants WHERE tenant_id = :id",
          {"id": tenant_id}
        ).first()

        if not tenant:
          raise TenantNotFoundError(f"Tenant {tenant_id} not found")

        if tenant.status != "active":
          raise TenantInactiveError(f"Tenant {tenant_id} is {tenant.status}")

        # Decrypt connection string
        conn_str = self._decrypt_connection_string(tenant.db_connection_string)

        # Retrieve database credentials from Secrets Manager
        if tenant.db_type == "sqlite":
          # Encryption key needed for SQLite
          encryption_key = await self.secrets.get_secret(
            f"tenant_{tenant_id}_encryption_key"
          )
          # Inject encryption key into connection string
          conn_str = conn_str.replace("{encryption_key}", encryption_key)
        else:
          # PostgreSQL credentials stored separately
          creds = await self.secrets.get_secret(
            f"tenant_{tenant_id}_db_credentials"
          )
          # Connection string already has credentials (encrypted in registry)

        # Create async engine with pooling
        engine = create_async_engine(
          conn_str,
          echo=False,  # Set to True for query debugging
          pool_size=5,  # Minimum connections
          max_overflow=15,  # Maximum 20 total connections
          pool_pre_ping=True,  # Verify connection health before use
          pool_recycle=3600,  # Recycle connections after 1 hour
          pool_timeout=30,  # Wait up to 30s for available connection
          connect_args={
            "server_settings": {"search_path": f"tenant_{tenant_id.replace('-', '_')}"}
          } if tenant.db_type == "postgresql" else {}
        )

        # Cache engine
        self._engine_cache[tenant_id] = engine

        logger.info(
          f"Created connection pool for tenant {tenant_id}",
          extra={
            "tenant_id": tenant_id,
            "db_type": tenant.db_type,
            "pool_size": 5,
            "max_overflow": 15
          }
        )

        return engine

    def _decrypt_connection_string(self, encrypted_str: str) -> str:
      """Decrypts connection string using master key"""
      from cryptography.fernet import Fernet
      fernet = Fernet(self.master_key)
      return fernet.decrypt(encrypted_str.encode()).decode()

    async def evict_tenant(self, tenant_id: str):
      """
      Removes tenant from cache and closes all connections.

      Use when tenant is deleted or migrated.
      """
      async with self._cache_lock:
        if tenant_id in self._engine_cache:
          engine = self._engine_cache.pop(tenant_id)
          await engine.dispose()

          logger.info(
            f"Evicted tenant {tenant_id} from connection pool",
            extra={"tenant_id": tenant_id}
          )

    async def health_check(self, tenant_id: str) -> bool:
      """
      Verifies tenant database is accessible.

      Returns True if connection succeeds, False otherwise.
      """
      try:
        engine = await self._get_or_create_engine(tenant_id)
        async with engine.begin() as conn:
          await conn.execute(text("SELECT 1"))
        return True
      except Exception as e:
        logger.error(
          f"Health check failed for tenant {tenant_id}: {e}",
          extra={"tenant_id": tenant_id, "error": str(e)}
        )
        return False

    async def get_pool_stats(self, tenant_id: str) -> PoolStats:
      """
      Returns connection pool statistics for monitoring.

      Useful for diagnosing connection exhaustion.
      """
      if tenant_id not in self._engine_cache:
        raise TenantNotFoundError(f"No pool exists for tenant {tenant_id}")

      engine = self._engine_cache[tenant_id]
      pool = engine.pool

      return PoolStats(
        tenant_id=tenant_id,
        pool_size=pool.size(),
        checked_out=pool.checkedout(),
        overflow=pool.overflow(),
        total_connections=pool.size() + pool.overflow(),
        max_connections=5 + 15,  # pool_size + max_overflow
        utilization=(pool.checkedout() / (5 + 15)) * 100
      )

Dependency Injection Setup (src/main.py):
  from fastapi import Depends, Request

  # Global pool instance
  tenant_pool = TenantDBPool(
    registry_session=get_registry_session(),
    secrets_manager=get_secrets_manager(),
    master_encryption_key=settings.MASTER_ENCRYPTION_KEY
  )

  async def get_tenant_session(request: Request):
    """
    Dependency that provides tenant database session.

    Requires tenant_id in request.state (set by TenantContext middleware).
    """
    tenant_id = request.state.tenant_id
    async for session in tenant_pool.get_session(tenant_id):
      yield session

Usage in API Endpoints:
  from fastapi import APIRouter, Depends
  from sqlalchemy.ext.asyncio import AsyncSession

  router = APIRouter()

  @router.get("/v1/company/profile")
  async def get_company_profile(
    db: AsyncSession = Depends(get_tenant_session)
  ):
    result = await db.execute(
      select(CompanyProfile).limit(1)
    )
    profile = result.scalar_one_or_none()
    return profile
</pseudo_code>

<files_to_create>
  <file path="src/core/database/tenant_pool.py">TenantDBPool connection pool manager</file>
  <file path="src/core/database/exceptions.py">TenantNotFoundError, TenantInactiveError</file>
  <file path="src/core/database/models_pool.py">Pydantic models for PoolStats</file>
  <file path="src/api/dependencies.py">FastAPI dependency injection setup</file>
  <file path="tests/test_tenant_pool.py">Unit tests for connection pooling</file>
  <file path="tests/test_pool_concurrency.py">Load tests for pool under concurrency</file>
</files_to_create>

<validation_criteria>
  <criterion>Connection pool created lazily on first tenant access</criterion>
  <criterion>Pool cache prevents duplicate engine creation for same tenant</criterion>
  <criterion>Connection string decrypted correctly from registry</criterion>
  <criterion>Secrets Manager retrieves encryption keys/credentials successfully</criterion>
  <criterion>Pool respects 5 min, 20 max connection limits</criterion>
  <criterion>pool_pre_ping validates connections before use</criterion>
  <criterion>Connections recycled after 1 hour (pool_recycle=3600)</criterion>
  <criterion>Pool timeout returns 503 error if no connection available after 30s</criterion>
  <criterion>Eviction closes all connections and removes from cache</criterion>
  <criterion>Health check succeeds for active tenants</criterion>
  <criterion>Pool stats return accurate connection counts</criterion>
  <criterion>100 concurrent requests to same tenant use pool efficiently (no connection exhaustion)</criterion>
</validation_criteria>

<test_commands>
  <command>python -m pytest tests/test_tenant_pool.py::test_lazy_pool_creation</command>
  <command>python -m pytest tests/test_tenant_pool.py::test_connection_string_decryption</command>
  <command>python -m pytest tests/test_tenant_pool.py::test_pool_eviction</command>
  <command>python -m pytest tests/test_tenant_pool.py::test_health_check</command>
  <command>python -m pytest tests/test_pool_concurrency.py::test_concurrent_requests --count=100</command>
  <command>python -m pytest tests/test_pool_concurrency.py::test_connection_exhaustion_handling</command>
</test_commands>

</task_spec>

---

**Continue in next message with TASK-006 through TASK-015...**
