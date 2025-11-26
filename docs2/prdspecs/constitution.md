<?xml version="1.0" encoding="UTF-8"?>
<constitution version="1.0" last_updated="2025-11-26">

<metadata>
  <project_name>Leapable Web Platform - The Core and TNCS Engine</project_name>
  <spec_version>1.0.0</spec_version>
  <authors>Leapable Engineering Team</authors>
  <description>
    Multi-tenant SaaS platform for enterprise knowledge management with local AI embeddings,
    database-per-tenant architecture, and hybrid search capabilities across company knowledge bases.
  </description>
</metadata>

<tech_stack>
  <backend>
    <language version="3.11+">Python</language>
    <framework version="latest">FastAPI</framework>
    <description>High-performance async web framework with automatic OpenAPI documentation</description>
    <rationale>FastAPI provides native async support, excellent type safety with Pydantic, and automatic API documentation generation critical for enterprise API management</rationale>
  </backend>

  <frontend>
    <framework version="14+">Next.js</framework>
    <ui_library version="18+">React</ui_library>
    <description>Server-side rendering with React 18 for enterprise admin interfaces</description>
    <rationale>Next.js enables SSR for SEO and fast initial loads, essential for admin dashboards. React 18 provides concurrent rendering for responsive UIs</rationale>
  </frontend>

  <database>
    <primary_enterprise>
      <name version="15+">PostgreSQL</name>
      <extension version="0.5.0+">pgvector</extension>
      <description>Enterprise-grade relational database with vector similarity search</description>
      <rationale>PostgreSQL provides ACID compliance for tenant isolation, pgvector enables local vector search without external dependencies</rationale>
    </primary_enterprise>

    <primary_smb>
      <name version="3.40+">SQLite</name>
      <extension version="0.1.0+">sqlite-vec</extension>
      <description>Self-contained database for SMB deployments</description>
      <rationale>Zero-configuration database reduces deployment complexity for SMB customers while maintaining vector search capabilities</rationale>
    </primary_smb>

    <migration_strategy>
      <tool>Alembic</tool>
      <description>Database schema versioning and migration management</description>
      <critical_requirement>ALL schema changes MUST go through Alembic migrations to ensure tenant database consistency</critical_requirement>
    </migration_strategy>
  </database>

  <caching>
    <system version="7+">Redis</system>
    <description>In-memory cache for session data, rate limiting, and embedding cache</description>
    <rationale>Redis provides sub-millisecond latency for frequently accessed data, reducing database load and improving API response times</rationale>
    <use_cases>
      <case>Session token storage and validation</case>
      <case>API rate limiting per tenant</case>
      <case>Embedding vector cache (TTL: 24 hours)</case>
      <case>Document processing job status</case>
    </use_cases>
  </caching>

  <async_processing>
    <task_queue version="5+">Celery</task_queue>
    <message_broker version="3.12+">RabbitMQ</message_broker>
    <description>Distributed task queue for async document processing and embeddings generation</description>
    <rationale>Celery with RabbitMQ provides reliable async processing with retry logic, essential for non-blocking document upload and embedding generation</rationale>
    <critical_tasks>
      <task priority="high">Document text extraction and chunking</task>
      <task priority="high">Embedding vector generation (local ONNX)</task>
      <task priority="medium">Webhook notification delivery</task>
      <task priority="low">Analytics aggregation and reporting</task>
    </critical_tasks>
  </async_processing>

  <ai_embeddings>
    <runtime version="1.16+">ONNX Runtime (CPU)</runtime>
    <model version="1.5">nomic-embed-text-v1.5</model>
    <embedding_dimensions>768</embedding_dimensions>
    <description>Local CPU-based embedding generation using Nomic's open-source model</description>
    <rationale>
      CRITICAL PRIVACY REQUIREMENT: All text embeddings MUST be generated locally to prevent
      customer data from being sent to external APIs. ONNX Runtime provides cross-platform
      CPU inference without GPU dependencies. Model MUST match Desktop Agent (nomic-embed-text-v1.5)
      to ensure embedding compatibility for similarity search.
    </rationale>
    <performance_target>Less than 200ms per document chunk (up to 512 tokens)</performance_target>
    <anti_pattern>
      NEVER send text to external embedding APIs (OpenAI, Cohere, etc.) as this violates
      data privacy guarantees.
    </anti_pattern>
  </ai_embeddings>

  <required_libraries>
    <library category="web">
      <name version="0.104+">fastapi</name>
      <purpose>Web framework</purpose>
    </library>
    <library category="web">
      <name version="0.23+">uvicorn</name>
      <purpose>ASGI server</purpose>
    </library>
    <library category="database">
      <name version="2.0+">sqlalchemy</name>
      <purpose>ORM and database abstraction</purpose>
    </library>
    <library category="database">
      <name version="1.12+">alembic</name>
      <purpose>Database migrations</purpose>
    </library>
    <library category="database">
      <name version="3.4+">asyncpg</name>
      <purpose>Async PostgreSQL driver</purpose>
    </library>
    <library category="validation">
      <name version="2.5+">pydantic</name>
      <purpose>Data validation and settings management</purpose>
    </library>
    <library category="ai">
      <name version="1.16+">onnxruntime</name>
      <purpose>Local embedding inference (CPU only)</purpose>
    </library>
    <library category="ai">
      <name version="4.35+">transformers</name>
      <purpose>Tokenizer for embedding model</purpose>
    </library>
    <library category="async">
      <name version="5.3+">celery</name>
      <purpose>Distributed task queue</purpose>
    </library>
    <library category="async">
      <name version="5.2+">redis</name>
      <purpose>Redis client for caching</purpose>
    </library>
    <library category="security">
      <name version="4.1+">bcrypt</name>
      <purpose>Password hashing</purpose>
    </library>
    <library category="security">
      <name version="2.6+">python-jose</name>
      <purpose>JWT token generation and validation</purpose>
    </library>
    <library category="document_processing">
      <name version="3.1+">pypdf</name>
      <purpose>PDF text extraction</purpose>
    </library>
    <library category="document_processing">
      <name version="1.0+">python-docx</name>
      <purpose>DOCX text extraction</purpose>
    </library>
  </required_libraries>

  <forbidden_libraries>
    <library reason="External API call violates privacy guarantee">openai</library>
    <library reason="External API call violates privacy guarantee">cohere</library>
    <library reason="External API call violates privacy guarantee">anthropic</library>
    <library reason="Use FastAPI native dependency injection">flask</library>
    <library reason="Use FastAPI native async support">django</library>
    <library reason="Inconsistent with project async patterns">requests (use httpx)</library>
  </forbidden_libraries>
</tech_stack>

<directory_structure>
<!-- Server-side directory structure for FastAPI backend -->
src/
├── api/
│   ├── v1/
│   │   ├── endpoints/
│   │   │   ├── tenants.py           # Tenant management endpoints
│   │   │   ├── documents.py         # Document upload/search endpoints
│   │   │   ├── sources.py           # Source configuration endpoints
│   │   │   ├── webhooks.py          # Webhook management endpoints
│   │   │   ├── auth.py              # Authentication endpoints
│   │   │   └── analytics.py         # Usage analytics endpoints
│   │   ├── dependencies/
│   │   │   ├── auth.py              # Auth dependency injection
│   │   │   ├── database.py          # Database session management
│   │   │   └── tenant.py            # Tenant context injection
│   │   └── router.py                # API v1 router configuration
│   └── middleware/
│       ├── tenant_isolation.py      # Tenant context middleware
│       ├── rate_limiting.py         # Per-tenant rate limiting
│       ├── error_handling.py        # Global error handlers
│       └── logging.py               # Request/response logging
├── core/
│   ├── config/
│   │   ├── settings.py              # Environment-based configuration
│   │   └── database.py              # Database connection settings
│   ├── security/
│   │   ├── auth.py                  # JWT token management
│   │   ├── encryption.py            # AES-256 encryption utilities
│   │   └── api_keys.py              # API key hashing and validation
│   └── database/
│       ├── base.py                  # SQLAlchemy base configuration
│       ├── session.py               # Session factory per tenant
│       └── migrations/              # Alembic migration scripts
├── services/
│   ├── tenant_factory/
│   │   ├── database_creator.py      # Per-tenant database provisioning
│   │   ├── schema_migrator.py       # Run migrations on new tenant DB
│   │   └── resource_allocator.py    # Assign storage quotas
│   ├── document_processor/
│   │   ├── extractor.py             # Text extraction from PDF/DOCX
│   │   ├── chunker.py               # Semantic chunking (512 tokens)
│   │   └── deduplicator.py          # Detect duplicate documents
│   ├── embeddings/
│   │   ├── onnx_engine.py           # ONNX Runtime inference wrapper
│   │   ├── batch_processor.py       # Batch embedding generation
│   │   └── cache_manager.py         # Redis embedding cache
│   ├── tncs_physics/
│   │   ├── vector_search.py         # Hybrid search orchestration
│   │   ├── reranker.py              # Result re-ranking logic
│   │   └── context_builder.py       # Context window assembly
│   └── webhooks/
│       ├── dispatcher.py            # Async webhook delivery
│       ├── retry_manager.py         # Exponential backoff retry
│       └── signature.py             # HMAC webhook signature
├── models/
│   ├── database/
│   │   ├── tenant.py                # Tenant ORM model
│   │   ├── document.py              # Document ORM model
│   │   ├── source.py                # Source ORM model
│   │   ├── webhook.py               # Webhook configuration model
│   │   └── analytics.py             # Usage analytics model
│   └── schemas/
│       ├── tenant.py                # Pydantic request/response schemas
│       ├── document.py              # Document schemas
│       ├── source.py                # Source schemas
│       └── common.py                # Shared schema components
├── utils/
│   ├── logging.py                   # Structured logging utilities
│   ├── validators.py                # Custom Pydantic validators
│   ├── datetime.py                  # Timezone-aware datetime helpers
│   └── storage.py                   # File storage abstraction
├── tests/
│   ├── unit/
│   │   ├── services/                # Service layer tests
│   │   ├── models/                  # Model validation tests
│   │   └── utils/                   # Utility function tests
│   ├── integration/
│   │   ├── api/                     # API endpoint tests
│   │   ├── database/                # Database isolation tests
│   │   └── embeddings/              # Embedding consistency tests
│   ├── fixtures/
│   │   ├── sample_documents/        # Test documents (PDF, DOCX)
│   │   └── factories.py             # Test data factories
│   └── conftest.py                  # Pytest configuration
└── main.py                          # Application entry point

client/                              # Next.js frontend (separate from src/)
├── pages/
│   ├── api/                         # Next.js API routes (proxy to FastAPI)
│   ├── dashboard/                   # Admin dashboard pages
│   └── settings/                    # Tenant configuration pages
├── components/
│   ├── tenant/                      # Tenant management UI
│   ├── documents/                   # Document management UI
│   └── analytics/                   # Analytics visualization
└── lib/
    ├── api-client.ts                # FastAPI client wrapper
    └── auth.ts                      # Authentication helpers
</directory_structure>

<coding_standards>
  <naming_conventions>
    <python>
      <files>snake_case for all Python files (e.g., tenant_factory.py)</files>
      <classes>PascalCase for classes (e.g., TenantFactory, DocumentProcessor)</classes>
      <functions>snake_case for functions/methods (e.g., create_tenant_database, generate_embeddings)</functions>
      <variables>snake_case for variables (e.g., tenant_id, embedding_vector)</variables>
      <constants>SCREAMING_SNAKE_CASE for constants (e.g., MAX_DOCUMENT_SIZE, EMBEDDING_DIMENSIONS)</constants>
      <private>Prefix with single underscore (e.g., _validate_tenant_schema)</private>
    </python>

    <typescript>
      <files>kebab-case for files (e.g., api-client.ts, tenant-context.tsx)</files>
      <components>PascalCase for React components (e.g., TenantDashboard, DocumentUploader)</components>
      <functions>camelCase for functions (e.g., fetchDocuments, handleUpload)</functions>
      <variables>camelCase for variables (e.g., tenantId, embeddingDimensions)</variables>
      <constants>SCREAMING_SNAKE_CASE for constants (e.g., API_BASE_URL, MAX_FILE_SIZE)</constants>
    </typescript>

    <database>
      <tables>snake_case with plural nouns (e.g., tenants, documents, sources)</tables>
      <columns>snake_case (e.g., tenant_id, created_at, embedding_vector)</columns>
      <indexes>idx_{table}_{columns} (e.g., idx_documents_tenant_id_created_at)</indexes>
      <constraints>ck_{table}_{description} for CHECK constraints (e.g., ck_tenants_tier_valid)</constraints>
    </database>
  </naming_conventions>

  <file_organization>
    <python>
      <rule>One service class per file (e.g., TenantFactory in tenant_factory.py)</rule>
      <rule>Co-locate tests: src/services/embeddings/onnx_engine.py → tests/unit/services/embeddings/test_onnx_engine.py</rule>
      <rule>Maximum 500 lines per file; refactor larger modules into submodules</rule>
      <rule>Group related utilities in utils/ but avoid utils becoming a dumping ground</rule>
      <rule>All models/database/ files define ONE ORM model class</rule>
      <rule>All models/schemas/ files define related Pydantic schemas (create, update, response)</rule>
    </python>

    <typescript>
      <rule>One React component per file (e.g., TenantDashboard.tsx)</rule>
      <rule>Co-locate component tests as {Component}.test.tsx</rule>
      <rule>Shared hooks go in client/lib/hooks/</rule>
      <rule>API client wrappers go in client/lib/api/</rule>
    </typescript>

    <testing>
      <rule>Mirror source directory structure in tests/ (e.g., src/services/embeddings/ → tests/unit/services/embeddings/)</rule>
      <rule>Use test_ prefix for all test files (e.g., test_onnx_engine.py)</rule>
      <rule>Group fixtures in tests/fixtures/ directory</rule>
      <rule>Factories for test data go in tests/fixtures/factories.py</rule>
    </testing>
  </file_organization>

  <error_handling>
    <python>
      <rule>All async operations MUST have explicit try/except error handling</rule>
      <rule>Errors MUST be logged with context (tenant_id, request_id) before re-raising</rule>
      <rule>Use custom exception classes in src/core/exceptions.py (e.g., TenantNotFoundError, EmbeddingGenerationError)</rule>
      <rule>API endpoints return FastAPI HTTPException with appropriate status codes</rule>
      <rule>Database operations wrap in try/except with rollback on failure</rule>
      <rule>Celery tasks use retry decorator with exponential backoff for transient failures</rule>
    </python>

    <user_facing>
      <rule>Error messages MUST NOT expose internal implementation details or stack traces</rule>
      <rule>Include correlation ID in error responses for support debugging</rule>
      <rule>Use structured error format: {"error": "error_code", "message": "User-friendly message", "correlation_id": "uuid"}</rule>
    </user_facing>
  </error_handling>

  <documentation>
    <python>
      <rule>All public functions/methods MUST have Google-style docstrings</rule>
      <rule>All classes MUST have class-level docstrings describing purpose and usage</rule>
      <rule>Document complex algorithms with inline comments explaining "why" not "what"</rule>
      <rule>Type hints required for ALL function signatures (input and return types)</rule>
      <rule>API endpoints MUST include FastAPI docstrings for automatic OpenAPI generation</rule>
    </python>

    <examples>
      <good_docstring>
def generate_embeddings(text: str, model_path: str) -> np.ndarray:
    """Generate 768-dimensional embedding vector from text using local ONNX model.

    Args:
        text: Input text to embed (max 512 tokens after tokenization).
        model_path: Absolute path to nomic-embed-text-v1.5 ONNX model file.

    Returns:
        numpy.ndarray: Normalized embedding vector of shape (768,).

    Raises:
        ValueError: If text exceeds 512 tokens.
        FileNotFoundError: If model_path does not exist.
        EmbeddingGenerationError: If ONNX inference fails.

    Example:
        >>> embedding = generate_embeddings("Sample text", "/models/nomic.onnx")
        >>> embedding.shape
        (768,)
    """
      </good_docstring>
    </examples>
  </documentation>

  <type_safety>
    <python>
      <rule>Enable strict mypy checking in CI/CD pipeline</rule>
      <rule>Use Pydantic models for ALL API request/response validation</rule>
      <rule>Avoid "Any" type; use Union, Optional, or generic types instead</rule>
      <rule>Database models use SQLAlchemy type hints (Column[str], Column[int], etc.)</rule>
    </python>
  </type_safety>

  <async_patterns>
    <rule>Use async/await for ALL I/O operations (database, HTTP, file system)</rule>
    <rule>Database sessions MUST be async (AsyncSession from sqlalchemy.ext.asyncio)</rule>
    <rule>HTTP clients MUST use httpx.AsyncClient, not requests library</rule>
    <rule>Long-running tasks (document processing, embeddings) MUST use Celery, not inline async</rule>
    <rule>Avoid blocking operations in async contexts (e.g., no time.sleep(), use asyncio.sleep())</rule>
  </async_patterns>
</coding_standards>

<anti_patterns>
  <forbidden>
    <!-- CRITICAL DATA ISOLATION VIOLATIONS -->
    <item reason="Data Isolation Violation - CRITICAL">
      Do NOT create shared master tables containing customer data across tenants.
      EVERY tenant MUST have a completely isolated database (PostgreSQL) or schema (SQLite).
      The ONLY shared data is tenant metadata (tenant_id, tier, created_at) in the master control database.
    </item>

    <item reason="Data Isolation Violation - CRITICAL">
      Do NOT use row-level tenant_id filtering as the primary isolation mechanism.
      Database-per-tenant architecture is REQUIRED. Row-level isolation is insufficient for compliance.
    </item>

    <!-- PRIVACY AND SECURITY VIOLATIONS -->
    <item reason="Privacy Violation - CRITICAL">
      Do NOT send text content to external APIs for embedding generation.
      ALL embeddings MUST be generated locally using ONNX Runtime with nomic-embed-text-v1.5.
      External API calls for embeddings violate privacy guarantees and data residency requirements.
    </item>

    <item reason="Security Violation">
      Do NOT store encryption keys, database passwords, or API secrets in code or version control.
      ALL secrets MUST be loaded from environment variables or a secrets manager (AWS Secrets Manager, HashiCorp Vault).
    </item>

    <item reason="Security Violation">
      Do NOT store API keys in plain text in the database.
      API keys MUST be hashed using SHA-256 before storage. Only the hash is stored; the raw key is shown once at creation.
    </item>

    <item reason="Security Violation">
      Do NOT use weak password hashing algorithms (MD5, SHA-1, plain SHA-256).
      Passwords MUST be hashed using bcrypt with cost factor 12 minimum.
    </item>

    <!-- MODEL AND DATA CONSISTENCY VIOLATIONS -->
    <item reason="Model Inconsistency - CRITICAL">
      Do NOT use different embedding models than the Desktop Agent.
      The embedding model MUST be nomic-embed-text-v1.5 with EXACTLY 768 dimensions.
      Different models produce incompatible vector spaces, breaking similarity search.
    </item>

    <item reason="Data Consistency Violation">
      Do NOT modify database schemas directly without Alembic migrations.
      ALL schema changes MUST go through version-controlled migrations to ensure consistency across tenant databases.
    </item>

    <!-- ARCHITECTURE AND MAINTAINABILITY VIOLATIONS -->
    <item reason="Maintainability Violation">
      Do NOT create files larger than 500 lines.
      Refactor large modules into smaller, focused submodules. Large files indicate insufficient separation of concerns.
    </item>

    <item reason="Architecture Violation">
      Do NOT access the database directly from API route handlers.
      Use the repository pattern: API routes → Service layer → Repository layer → Database.
      This enables testability and separates business logic from data access.
    </item>

    <item reason="Architecture Violation">
      Do NOT implement business logic in Pydantic schemas or ORM models.
      Business logic belongs in service layer classes (src/services/).
      Models are for data structure only.
    </item>

    <item reason="Consistency Violation">
      Do NOT create new utility modules without first checking existing utils/.
      Prevents duplication and sprawl. Search for existing utilities before adding new ones.
    </item>

    <!-- TESTING AND QUALITY VIOLATIONS -->
    <item reason="Testing Violation - CRITICAL">
      Do NOT commit code without tests. Minimum 80% line coverage REQUIRED.
      Every new feature MUST include unit tests (business logic) and integration tests (API endpoints).
      Critical paths require 100% coverage (authentication, tenant isolation, embeddings).
    </item>

    <item reason="Testing Violation">
      Do NOT use production database credentials in tests.
      Tests MUST use isolated test databases (pytest fixtures) or in-memory SQLite.
    </item>

    <item reason="Testing Violation">
      Do NOT create inline test data in test functions.
      Use factories in tests/fixtures/factories.py for consistent, reusable test data generation.
    </item>

    <!-- PERFORMANCE VIOLATIONS -->
    <item reason="Performance Violation">
      Do NOT make database queries inside loops (N+1 query problem).
      Use SQLAlchemy eager loading (joinedload, selectinload) or batch queries.
    </item>

    <item reason="Performance Violation">
      Do NOT perform blocking operations (file I/O, HTTP requests, embeddings) in API request handlers.
      Long-running tasks MUST be offloaded to Celery workers with status polling endpoints.
    </item>

    <!-- DEPENDENCY VIOLATIONS -->
    <item reason="Dependency Violation">
      Do NOT use synchronous HTTP libraries (requests, urllib).
      Use httpx.AsyncClient for all HTTP requests to maintain async context.
    </item>

    <item reason="Dependency Violation">
      Do NOT add dependencies without documenting purpose and version constraints.
      Update tech_stack section with rationale for every new dependency.
    </item>
  </forbidden>

  <discouraged>
    <item reason="Code Smell">
      AVOID using global variables or module-level mutable state.
      Prefer dependency injection and configuration objects.
    </item>

    <item reason="Code Smell">
      AVOID overly generic function names (e.g., process(), handle(), do_work()).
      Use specific, descriptive names (e.g., extract_text_from_pdf(), generate_document_embeddings()).
    </item>

    <item reason="Maintenance Burden">
      AVOID premature optimization. Optimize only after profiling shows actual bottlenecks.
      Prioritize code clarity over micro-optimizations.
    </item>
  </discouraged>
</anti_patterns>

<security_requirements>
  <encryption>
    <rule id="SEC-01">
      All data at rest MUST be encrypted using AES-256 encryption.
      This includes tenant database files, uploaded documents in object storage, and backup archives.
    </rule>

    <rule id="SEC-02">
      All data in transit MUST use TLS 1.3 or higher.
      HTTP connections MUST redirect to HTTPS. API endpoints reject non-TLS connections.
    </rule>

    <rule id="SEC-03">
      Encryption keys MUST be rotated every 90 days.
      Use envelope encryption: data encrypted with data encryption keys (DEKs),
      DEKs encrypted with key encryption keys (KEKs) stored in secrets manager.
    </rule>
  </encryption>

  <authentication>
    <rule id="SEC-04">
      API authentication uses JWT tokens with 1-hour expiration.
      Refresh tokens have 7-day expiration and are stored hashed in database.
    </rule>

    <rule id="SEC-05">
      API keys for programmatic access MUST be hashed with SHA-256 before storage.
      Raw API keys shown ONLY at creation time; subsequent validation uses hash comparison.
    </rule>

    <rule id="SEC-06">
      Passwords MUST meet complexity requirements:
      - Minimum 12 characters
      - At least one uppercase, one lowercase, one digit, one special character
      - Not in common password breach databases (check against haveibeenpwned API hash prefix)
    </rule>

    <rule id="SEC-07">
      Passwords MUST be hashed using bcrypt with cost factor 12 minimum.
      NEVER store passwords in plain text or use reversible encryption.
    </rule>
  </authentication>

  <authorization>
    <rule id="SEC-08">
      ABSOLUTE database isolation required: tenant databases use dedicated PostgreSQL roles
      with schema-level access ONLY. No cross-tenant database access allowed at infrastructure level.
    </rule>

    <rule id="SEC-09">
      API endpoints enforce tenant context via middleware.
      ALL database queries MUST include tenant validation. No endpoint can access data outside current tenant context.
    </rule>

    <rule id="SEC-10">
      Role-based access control (RBAC) within tenants:
      - Admin: Full tenant configuration, user management, billing
      - User: Document upload, search, analytics viewing
      - API Key: Programmatic access with scoped permissions (read-only vs read-write)
    </rule>
  </authorization>

  <data_privacy>
    <rule id="SEC-11">
      Embedding generation STRICTLY local: no external API calls.
      Text content NEVER leaves customer infrastructure. ONNX Runtime executes on-premise or in customer VPC.
    </rule>

    <rule id="SEC-12">
      Personal Identifiable Information (PII) detection and masking:
      - Email addresses, phone numbers, SSNs detected via regex
      - Option to mask PII before embedding generation (replace with [EMAIL], [PHONE], etc.)
      - Configurable per tenant based on compliance requirements (GDPR, HIPAA)
    </rule>

    <rule id="SEC-13">
      Data retention policies enforced at database level:
      - Soft delete with 30-day grace period before hard delete
      - Automatic purge of deleted documents after retention period
      - Audit log of all deletions with timestamp and actor
    </rule>
  </data_privacy>

  <input_validation>
    <rule id="SEC-14">
      ALL user input MUST be validated using Pydantic schemas before processing.
      No raw request data directly used in database queries or file operations.
    </rule>

    <rule id="SEC-15">
      File uploads sanitized and validated:
      - MIME type verification (reject executables, scripts)
      - File size limits: 50MB per file, 500MB per batch upload
      - Filename sanitization: remove path traversal characters (../, ..\)
      - Virus scanning integration (ClamAV) before processing
    </rule>

    <rule id="SEC-16">
      SQL injection prevention via SQLAlchemy ORM parameterized queries.
      NO raw SQL strings with f-strings or format(). Use bound parameters exclusively.
    </rule>
  </input_validation>

  <rate_limiting>
    <rule id="SEC-17">
      Per-tenant rate limiting enforced via Redis:
      - Enterprise tier: 1000 requests/minute
      - SMB tier: 100 requests/minute
      - Embedding generation: 50 documents/minute (prevents resource exhaustion)
    </rule>

    <rule id="SEC-18">
      Authentication endpoint rate limiting (prevent brute force):
      - 5 failed login attempts triggers 15-minute account lockout
      - IP-based rate limiting: 20 login attempts per IP per hour
    </rule>
  </rate_limiting>

  <audit_logging>
    <rule id="SEC-19">
      Audit log ALL security-relevant events:
      - Authentication attempts (success and failure)
      - API key creation, rotation, deletion
      - Tenant configuration changes
      - Document deletions
      - Database schema migrations
      Store audit logs in append-only table with tamper detection (HMAC signatures).
    </rule>
  </audit_logging>
</security_requirements>

<performance_budgets>
  <api_response_times>
    <metric name="api_response_p95" target="200ms">
      95th percentile API response time MUST be under 200ms for all endpoints
      (excluding async operations like document upload which return immediately with job ID).
    </metric>

    <metric name="api_response_p99" target="500ms">
      99th percentile API response time MUST be under 500ms.
      Requests exceeding 500ms trigger alerts for investigation.
    </metric>
  </api_response_times>

  <database_performance>
    <metric name="database_query_p95" target="100ms">
      95th percentile database query time MUST be under 100ms.
      Queries exceeding 100ms logged for optimization review.
    </metric>

    <metric name="database_connection_pool" target="20 connections">
      Maximum 20 concurrent database connections per tenant database.
      Use connection pooling (asyncpg pool) with 5 min, 20 max connections.
    </metric>
  </database_performance>

  <embedding_generation>
    <metric name="embedding_latency_single" target="200ms">
      Embedding generation for single document chunk (up to 512 tokens) MUST complete in under 200ms on CPU.
      Target CPU: 4 cores, 3.0 GHz (AWS c5.xlarge equivalent).
    </metric>

    <metric name="embedding_throughput_batch" target="50 docs/second">
      Batch embedding generation MUST process at least 50 documents per second using Celery workers.
      Scale horizontally by adding worker instances (target: 4 workers per 200 active users).
    </metric>
  </embedding_generation>

  <search_performance>
    <metric name="vector_search_p95" target="150ms">
      Vector similarity search (k=10 nearest neighbors) MUST return results in under 150ms for collections up to 100,000 documents.
      Use pgvector HNSW index (ef_construction=64, M=16) for sub-linear search time.
    </metric>

    <metric name="hybrid_search_p95" target="250ms">
      Hybrid search (vector + keyword fusion) MUST return results in under 250ms.
      Combines pgvector similarity with PostgreSQL full-text search, re-ranks top 100 candidates.
    </metric>
  </search_performance>

  <caching>
    <metric name="cache_hit_rate" target="80%">
      Redis cache hit rate for frequently accessed data (tenant metadata, session tokens) MUST exceed 80%.
      Monitor and optimize cache TTLs to maintain hit rate.
    </metric>

    <metric name="embedding_cache_hit_rate" target="60%">
      Embedding cache hit rate MUST exceed 60% for document re-uploads or duplicate content detection.
      Cache keyed by SHA-256 hash of document text, TTL 24 hours.
    </metric>
  </caching>

  <scalability_targets>
    <metric name="concurrent_users" target="10,000">
      System MUST support 10,000 concurrent users across all tenants with p95 response time under 200ms.
      Horizontal scaling via load balancer across multiple FastAPI instances.
    </metric>

    <metric name="documents_per_tenant" target="1,000,000">
      Each tenant database MUST efficiently handle up to 1 million documents.
      Partition large tenants by date range if exceeding 1M documents.
    </metric>

    <metric name="tenant_provisioning_time" target="30 seconds">
      New tenant database provisioning (create DB, run migrations, allocate resources) MUST complete in under 30 seconds.
    </metric>
  </scalability_targets>
</performance_budgets>

<testing_requirements>
  <coverage_requirements>
    <coverage_minimum>80% line coverage across entire codebase</coverage_minimum>
    <critical_paths>
      <path coverage="100%">Authentication and authorization (src/core/security/)</path>
      <path coverage="100%">Tenant isolation middleware (src/api/middleware/tenant_isolation.py)</path>
      <path coverage="100%">Embedding generation (src/services/embeddings/)</path>
      <path coverage="100%">Database access layer (src/core/database/)</path>
    </critical_paths>
  </coverage_requirements>

  <required_tests>
    <test_type category="unit">
      Unit tests for ALL business logic in src/services/.
      Use pytest with async support (pytest-asyncio).
      Mock external dependencies (database, Redis, Celery) using pytest fixtures.
    </test_type>

    <test_type category="integration">
      Integration tests for ALL API endpoints in src/api/v1/endpoints/.
      Use FastAPI TestClient with test database fixtures.
      Verify request/response schemas, status codes, error handling.
    </test_type>

    <test_type category="database_isolation">
      Database isolation tests CRITICAL for multi-tenancy:
      - Verify tenant A cannot query tenant B's database
      - Test cross-tenant access attempts return 403 Forbidden
      - Validate PostgreSQL role permissions prevent cross-tenant queries
      - Test tenant context middleware correctly routes to tenant-specific database
    </test_type>

    <test_type category="embedding_consistency">
      Embedding consistency tests verify compatibility with Desktop Agent:
      - Same input text produces identical embeddings (within floating point tolerance)
      - Embedding output is exactly 768 dimensions
      - Normalized L2 norm equals 1.0 (unit vector)
      - Test against reference embeddings from Desktop Agent
    </test_type>

    <test_type category="security">
      Security tests for authentication, authorization, input validation:
      - Test JWT token expiration and validation
      - Test API key hashing and verification
      - Test SQL injection prevention (attempted malicious inputs)
      - Test file upload sanitization (reject executables, path traversal)
      - Test rate limiting enforcement (exceed limits, verify 429 responses)
    </test_type>

    <test_type category="performance">
      Performance regression tests to catch performance degradation:
      - Benchmark API endpoints (assert p95 under 200ms)
      - Benchmark embedding generation (assert under 200ms per chunk)
      - Benchmark vector search (assert under 150ms for 100k documents)
      - Run on CI/CD pipeline; fail build if performance regresses by more than 20%
    </test_type>

    <test_type category="end_to_end">
      End-to-end tests covering complete user workflows:
      - E2E: Create tenant → upload document → generate embeddings → search → retrieve results
      - E2E: Configure source → poll for new documents → process and index
      - E2E: Create webhook → trigger event → verify webhook delivery with signature
      - Use Playwright or Selenium for frontend E2E tests (Next.js admin UI)
    </test_type>
  </required_tests>

  <test_data_management>
    <rule>
      Test data MUST be generated using factories in tests/fixtures/factories.py.
      Use faker library for realistic test data (names, emails, addresses).
    </rule>

    <rule>
      Sample documents for testing stored in tests/fixtures/sample_documents/:
      - Sample PDFs (text-only, scanned with OCR, encrypted)
      - Sample DOCX files (plain text, tables, embedded images)
      - Sample text files (UTF-8, various character sets)
      Versioned in Git LFS due to file size.
    </rule>

    <rule>
      Test databases MUST be isolated per test session.
      Use pytest fixtures to create/destroy test databases before/after each test class.
      PostgreSQL: create test DB, run migrations, drop after tests.
      SQLite: use in-memory database (:memory:) for speed.
    </rule>
  </test_data_management>

  <ci_cd_integration>
    <rule>
      ALL tests MUST pass before merging to main branch.
      CI pipeline runs: lint (ruff), type check (mypy), tests (pytest), coverage report.
    </rule>

    <rule>
      Coverage report uploaded to Codecov or similar service.
      Pull requests display coverage diff; new code MUST maintain 80% coverage.
    </rule>

    <rule>
      Performance tests run on every PR; fail build if p95 response time exceeds budget.
      Store historical performance metrics to detect gradual degradation.
    </rule>
  </ci_cd_integration>
</testing_requirements>

<architectural_constraints>
  <database_architecture>
    <constraint id="ARCH-01">
      Database-per-tenant architecture MANDATORY for Enterprise tier (PostgreSQL).
      Each tenant has dedicated PostgreSQL database with isolated schema.
      Shared master database stores ONLY tenant metadata (no customer data).
    </constraint>

    <constraint id="ARCH-02">
      Schema-per-tenant architecture for SMB tier (SQLite).
      Single SQLite file per tenant, stored in isolated directory structure.
      File permissions enforce OS-level access control.
    </constraint>

    <constraint id="ARCH-03">
      All tenant databases MUST have identical schema versions.
      Alembic migrations applied atomically across all tenant databases.
      Migration failures trigger rollback and alert; no partial migrations allowed.
    </constraint>
  </database_architecture>

  <embedding_architecture>
    <constraint id="ARCH-04">
      Embedding model MUST be nomic-embed-text-v1.5 with EXACTLY 768 dimensions.
      Model weights loaded from local ONNX file; no network access during inference.
      Model version MUST match Desktop Agent for embedding compatibility.
    </constraint>

    <constraint id="ARCH-05">
      Text chunking strategy MUST match Desktop Agent:
      - Maximum 512 tokens per chunk (GPT-2 tokenizer)
      - Semantic chunking with sentence boundary preservation
      - 50-token overlap between adjacent chunks for context continuity
    </constraint>

    <constraint id="ARCH-06">
      Vector search uses pgvector (PostgreSQL) or sqlite-vec (SQLite) extensions.
      NO external vector databases (Pinecone, Weaviate, Milvus) allowed.
      Keeps all data within tenant database boundary.
    </constraint>
  </embedding_architecture>

  <api_architecture>
    <constraint id="ARCH-07">
      RESTful API design with versioned endpoints (/api/v1/).
      Breaking changes require new API version (/api/v2/); maintain backward compatibility for v1.
    </constraint>

    <constraint id="ARCH-08">
      Long-running operations (document upload, embedding generation) return immediately with job ID.
      Client polls /jobs/{job_id} endpoint for status. Use Celery for async execution.
      NO synchronous processing of large documents in API request handlers.
    </constraint>

    <constraint id="ARCH-09">
      API responses MUST include pagination for collections (default: 20 items per page, max: 100).
      Use cursor-based pagination for large datasets to prevent deep offset performance degradation.
    </constraint>
  </api_architecture>

  <deployment_architecture>
    <constraint id="ARCH-10">
      Stateless API servers for horizontal scaling.
      Session state stored in Redis; NO in-memory session storage.
      Load balancer distributes requests across multiple FastAPI instances.
    </constraint>

    <constraint id="ARCH-11">
      Separate Celery workers for different task priorities:
      - High priority: Embedding generation (time-sensitive)
      - Medium priority: Webhook delivery (retriable)
      - Low priority: Analytics aggregation (batch processing)
      Use separate queues for priority-based routing.
    </constraint>

    <constraint id="ARCH-12">
      Database connection pooling with limits to prevent exhaustion:
      - API servers: 5 min, 20 max connections per tenant database
      - Celery workers: 2 min, 10 max connections per worker
      Monitor connection pool utilization; alert if exceeding 80% capacity.
    </constraint>
  </deployment_architecture>
</architectural_constraints>

<compliance_requirements>
  <gdpr>
    <requirement id="GDPR-01">
      Data portability: Provide API endpoint to export ALL tenant data in JSON format.
      Export includes documents, embeddings, metadata, analytics.
    </requirement>

    <requirement id="GDPR-02">
      Right to erasure: Implement hard delete endpoint that removes ALL tenant data within 30 days.
      Cascade delete across tenant database, object storage, backups.
      Provide deletion certificate with timestamp and verification hash.
    </requirement>

    <requirement id="GDPR-03">
      Data processing transparency: Maintain audit log of all data processing activities.
      Include purpose, legal basis, data categories, retention period.
    </requirement>
  </gdpr>

  <soc2>
    <requirement id="SOC2-01">
      Access control logs: Audit ALL authentication, authorization, data access events.
      Logs immutable (append-only table), retained for 12 months minimum.
    </requirement>

    <requirement id="SOC2-02">
      Change management: ALL code changes reviewed and approved before deployment.
      CI/CD pipeline enforces approval gates; no direct production deployments.
    </requirement>

    <requirement id="SOC2-03">
      Encryption key rotation: Automated 90-day rotation with audit trail.
      Failed rotations trigger alerts; manual intervention required.
    </requirement>
  </soc2>

  <hipaa>
    <requirement id="HIPAA-01">
      Business Associate Agreement (BAA) required for healthcare customers.
      PII masking enforced by default for HIPAA tenants.
    </requirement>

    <requirement id="HIPAA-02">
      Audit logs include minimum necessary disclosure tracking.
      Log which documents accessed, by whom, for what purpose.
    </requirement>
  </hipaa>
</compliance_requirements>

<operational_requirements>
  <monitoring>
    <requirement id="OPS-01">
      Health check endpoint: /health returns 200 OK if all dependencies reachable (database, Redis, Celery broker).
      Load balancer uses health check for instance removal on failure.
    </requirement>

    <requirement id="OPS-02">
      Metrics exposed via Prometheus endpoint: /metrics.
      Include: request rate, response time, error rate, database query time, cache hit rate, Celery queue depth.
    </requirement>

    <requirement id="OPS-03">
      Structured logging in JSON format with correlation IDs.
      All logs include: timestamp, level, tenant_id, request_id, user_id, message, stack_trace (if error).
      Centralized logging to Elasticsearch or CloudWatch Logs.
    </requirement>
  </monitoring>

  <alerting>
    <requirement id="OPS-04">
      Error rate alerting: Alert if error rate exceeds 5% over 5-minute window.
      Notify on-call engineer via PagerDuty.
    </requirement>

    <requirement id="OPS-05">
      Performance degradation alerting: Alert if p95 response time exceeds 300ms.
      Investigate and optimize before performance budget breach (200ms).
    </requirement>

    <requirement id="OPS-06">
      Tenant database failover: Alert if tenant database becomes unreachable.
      Automatic failover to read replica; promote replica to primary.
    </requirement>
  </alerting>

  <backup_and_recovery>
    <requirement id="OPS-07">
      Automated daily backups of all tenant databases.
      Retention: 7 daily, 4 weekly, 12 monthly backups.
      Backups encrypted at rest (AES-256), stored in geographically separate region.
    </requirement>

    <requirement id="OPS-08">
      Point-in-time recovery (PITR) for last 7 days.
      Test recovery monthly; document recovery time objective (RTO: 4 hours, RPO: 1 hour).
    </requirement>
  </backup_and_recovery>
</operational_requirements>

<version_control>
  <branching_strategy>
    <rule>
      Git Flow branching model:
      - main: Production-ready code, protected branch
      - develop: Integration branch for features
      - feature/*: Feature development branches (merge to develop)
      - release/*: Release preparation branches (merge to main and develop)
      - hotfix/*: Emergency production fixes (merge to main and develop)
    </rule>
  </branching_strategy>

  <commit_standards>
    <rule>
      Conventional Commits format required:
      - feat: New feature
      - fix: Bug fix
      - docs: Documentation changes
      - refactor: Code refactoring without behavior change
      - test: Test additions or modifications
      - chore: Build process or tooling changes
      Example: "feat(embeddings): add batch processing for document uploads"
    </rule>

    <rule>
      All commits MUST reference ticket/issue number in body or footer.
      Example: "Implements #123" or "Fixes #456"
    </rule>
  </commit_standards>

  <pull_request_requirements>
    <rule>
      ALL code changes MUST go through pull request review.
      Minimum 1 approval required from code owner before merge.
    </rule>

    <rule>
      PR description MUST include:
      - Summary of changes
      - Related issue/ticket numbers
      - Testing performed (unit, integration, manual)
      - Screenshots/videos for UI changes
      - Breaking changes (if any)
    </rule>

    <rule>
      CI checks MUST pass before merge:
      - Lint (ruff)
      - Type check (mypy)
      - Tests (pytest, 80% coverage minimum)
      - Security scan (bandit, safety)
      - Performance tests (no regression)
    </rule>
  </pull_request_requirements>
</version_control>

<deployment_requirements>
  <environment_separation>
    <rule>
      Four environments with strict isolation:
      - Development: Local developer machines, Docker Compose
      - Staging: Mirrors production infrastructure, synthetic test data
      - Pre-production: Production-identical, subset of real data (anonymized)
      - Production: Live customer data, highest security
    </rule>
  </environment_separation>

  <deployment_process>
    <rule>
      Blue-green deployment strategy:
      - Deploy new version to green environment
      - Smoke test green environment
      - Switch load balancer traffic to green
      - Keep blue environment for quick rollback (24 hours)
    </rule>

    <rule>
      Database migrations run BEFORE application deployment.
      Migrations MUST be backward-compatible with previous app version (allows rollback).
      Forward-only migrations (no downgrade) in production.
    </rule>

    <rule>
      Zero-downtime deployments required for production.
      Health checks prevent traffic to instances during startup.
      Rolling deployment: update 25% of instances at a time.
    </rule>
  </deployment_process>

  <configuration_management>
    <rule>
      Environment variables for ALL configuration (no hardcoded values).
      Use dotenv files for local development (.env.example versioned, .env gitignored).
    </rule>

    <rule>
      Secrets stored in AWS Secrets Manager or HashiCorp Vault.
      Application retrieves secrets at startup; refresh every 6 hours.
      NO secrets in environment variables on production instances.
    </rule>
  </configuration_management>
</deployment_requirements>

<documentation_requirements>
  <api_documentation>
    <requirement>
      OpenAPI 3.0 specification auto-generated from FastAPI decorators.
      Hosted at /docs (Swagger UI) and /redoc (ReDoc).
      Include request/response examples for all endpoints.
    </requirement>
  </api_documentation>

  <code_documentation>
    <requirement>
      All public functions, classes, modules MUST have docstrings (Google style).
      Type hints required for all function signatures.
      Complex algorithms include inline comments explaining "why" not "what".
    </requirement>
  </code_documentation>

  <architecture_documentation>
    <requirement>
      Architecture diagrams in Mermaid format, versioned in docs/diagrams/.
      Include: system context, container diagram, component diagram, deployment diagram (C4 model).
      Update diagrams when architecture changes; review quarterly for accuracy.
    </requirement>
  </architecture_documentation>

  <runbook_documentation>
    <requirement>
      Operational runbooks for common scenarios:
      - Tenant provisioning and deprovisioning
      - Database migration rollback
      - Performance investigation and optimization
      - Incident response and recovery
      - Scaling (horizontal and vertical)
    </requirement>
  </runbook_documentation>
</documentation_requirements>

</constitution>
