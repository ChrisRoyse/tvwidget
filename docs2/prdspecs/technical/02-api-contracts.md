# Technical Specification: API Contracts

**Spec ID:** TECH-API-01
**Version:** 1.0
**Status:** Approved
**Last Updated:** 2025-11-26
**Implements:**
- SPEC-TENANT (Tenant Factory)
- SPEC-TNCS (TNCS Physics Engine)
- SPEC-RELAY (Transcription Relay)
- SPEC-WEBHOOK (Entanglement API)
- REQ-API-01 through REQ-API-10

---

## Table of Contents

1. [API Overview](#1-api-overview)
2. [Authentication & Authorization](#2-authentication--authorization)
3. [Core Endpoint Contracts](#3-core-endpoint-contracts)
4. [WebSocket Contracts](#4-websocket-contracts)
5. [Request/Response Schemas](#5-requestresponse-schemas)
6. [Error Response Standard](#6-error-response-standard)
7. [Rate Limiting & Quotas](#7-rate-limiting--quotas)
8. [OpenAPI Specification](#8-openapi-specification)
9. [Implementation Notes](#9-implementation-notes)

---

## 1. API Overview

### 1.1 Base Configuration

**Base URL:** `https://api.leapable.ai/v1`

**API Versioning:**
- URI-based versioning: `/v1/`, `/v2/`, etc.
- Version in URL path (not headers)
- Breaking changes require new version
- Deprecated versions supported for 12 months minimum

**Protocol:** HTTPS only (TLS 1.3)
- HTTP requests automatically redirected to HTTPS (301)
- Certificate validation required
- No plaintext communication allowed

**Content Types:**
- Request: `application/json` (default), `multipart/form-data` (file uploads only)
- Response: `application/json` (all endpoints), `application/octet-stream` (vector downloads)

### 1.2 API Design Principles

1. **RESTful Resource Naming**: Plural nouns for collections (`/documents`, `/webhooks`)
2. **HTTP Semantics**: Proper use of GET (read), POST (create), PUT (replace), PATCH (update), DELETE (remove)
3. **Idempotency**: All POST/PUT operations use unique identifiers or deduplication keys
4. **Pagination**: Cursor-based for real-time data, offset-based for static collections
5. **Filtering**: Query parameters for filtering (`?status=completed&limit=50`)
6. **Field Selection**: Sparse fieldsets via `?fields=id,name,created_at`
7. **Consistency**: Uniform error responses, timestamps in ISO 8601, UUIDs for IDs

---

## 2. Authentication & Authorization

### 2.1 API Key Authentication (Desktop Agents)

**Header:** `X-API-Key: {api_key}`

**Key Format:** `lp_{tier}_{tenant_prefix}_{random_suffix}`
- `tier`: `starter`, `pro`, `ent` (3-char tier indicator)
- `tenant_prefix`: First 8 chars of tenant_id UUID
- `random_suffix`: 32-char cryptographically secure random string
- Example: `lp_ent_a1b2c3d4_f7g8h9i0j1k2l3m4n5o6p7q8r9s0t1u2`

**Authentication Flow:**
```
1. Client includes X-API-Key header in request
2. Middleware hashes key (SHA-256)
3. Lookup hashed key in api_keys table
4. If found: Extract tenant_id, validate expiration, check is_active
5. If valid: Inject tenant_id into request.state
6. If invalid: Return 401 Unauthorized
```

**Security Requirements:**
- API keys MUST be transmitted over HTTPS only
- Keys MUST be stored hashed (SHA-256) in database
- Keys MUST expire after 1 year (configurable per tenant)
- Keys CAN be revoked instantly via is_active flag
- Failed authentication attempts logged for security monitoring

### 2.2 JWT Authentication (Dashboard Users)

**Header:** `Authorization: Bearer {jwt_token}`

**Token Format:** JWT (JSON Web Token) with HS256 signing

**JWT Payload:**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "tenant_id": "660f9511-f3ac-52e5-b827-557766551111",
  "email": "admin@example.com",
  "role": "admin",
  "iat": 1732654800,
  "exp": 1732741200
}
```

**Authentication Flow:**
```
1. User submits email + password to POST /v1/auth/login
2. Server validates credentials (bcrypt password verification)
3. Server generates JWT (24-hour expiration) + refresh token (30-day expiration)
4. Server stores JWT hash + refresh token hash in user_sessions table
5. Client stores JWT in HTTP-only cookie or local storage
6. Subsequent requests include Authorization: Bearer {jwt} header
7. Middleware validates JWT signature, checks expiration, verifies session exists
8. If valid: Inject user_id + tenant_id into request.state
9. If invalid/expired: Return 401 Unauthorized
```

**Refresh Token Flow:**
```
1. When JWT expires, client sends refresh_token to POST /v1/auth/refresh
2. Server validates refresh token hash in user_sessions table
3. If valid: Generate new JWT + new refresh token, invalidate old tokens
4. If invalid: Return 401, require full login
```

**Security Requirements:**
- JWT secret MUST be stored in AWS Secrets Manager (min 256 bits)
- JWT MUST be signed with HS256 (HMAC with SHA-256)
- JWT expiration: 24 hours (configurable)
- Refresh token expiration: 30 days (configurable)
- All tokens MUST be transmitted over HTTPS only
- Tokens MUST be stored hashed (SHA-256) in database
- Failed login attempts MUST be rate-limited (5 attempts per 15 minutes per email)
- Brute-force protection via exponential backoff

### 2.3 Scope-Based Authorization

**Available Scopes:**
- `read`: GET operations (view documents, insights, webhooks)
- `write`: POST/PUT/DELETE operations (upload documents, configure webhooks)
- `admin`: Tenant-level configuration (MVV updates, user management)

**Scope Enforcement:**
- Each API key has `scopes` array in api_keys table
- Middleware checks required scope before routing to handler
- Missing scope returns `403 Forbidden` with `insufficient_scope` error

### 2.4 Role-Based Access Control (RBAC)

**Available Roles:**
- `admin`: Full access to all tenant resources, user management, configuration
- `manager`: Access to org unit data, employee insights, dashboard (read/write)
- `viewer`: Read-only access to dashboard and insights

**Permission Matrix:**

| Operation | Admin | Manager | Viewer |
|-----------|-------|---------|--------|
| Upload MVV documents | ✅ | ❌ | ❌ |
| Update company profile | ✅ | ❌ | ❌ |
| Create/delete users | ✅ | ❌ | ❌ |
| Configure webhooks | ✅ | ❌ | ❌ |
| View all insights | ✅ | ✅ (own org unit) | ✅ |
| View dashboard | ✅ | ✅ | ✅ |
| Submit feedback/disputes | ✅ | ✅ | ✅ |

**Enforcement:**
- Middleware checks `request.state.user_role` before routing to handler
- Missing role returns `403 Forbidden` with `insufficient_permissions` error

### 2.5 Tenant Context Isolation

**Critical Security Rule:** ALL database queries MUST be tenant-scoped

**Implementation:**
```python
# Middleware injects tenant context
request.state.tenant_id = "550e8400-e29b-41d4-a716-446655440000"
request.state.db_session = get_tenant_db_session(tenant_id)

# Repository layer enforces tenant scoping
class DocumentRepository:
    async def get_document(self, document_id: str) -> Document:
        # Implicit WHERE tenant_id = request.state.tenant_id
        query = select(Document).where(
            Document.id == document_id,
            Document.tenant_id == request.state.tenant_id  # ALWAYS included
        )
        return await self.db.execute(query).scalar_one_or_none()
```

**Anti-Pattern (Forbidden):**
```python
# NEVER query without tenant filter
query = select(Document).where(Document.id == document_id)  # ❌ Cross-tenant leak risk
```

---

## 3. Core Endpoint Contracts

### 3.1 POST /v1/auth/login

**Purpose:** Authenticate dashboard user with email and password

**Authentication:** None (public endpoint)

**Request:**
```http
POST /v1/auth/login HTTP/1.1
Host: api.leapable.ai
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "SecurePassword123!"
}
```

**Request Schema:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `email` | string | Yes | Valid email format | User email address |
| `password` | string | Yes | Min 8 chars | User password (plaintext, bcrypt on server) |

**Success Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "rt_1a2b3c4d5e6f7g8h9i0j...",
  "token_type": "Bearer",
  "expires_in": 86400,
  "user": {
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "admin@example.com",
    "full_name": "Admin User",
    "role": "admin",
    "tenant_id": "660f9511-f3ac-52e5-b827-557766551111"
  }
}
```

**Error Responses:**
| Status | Error Code | Condition | Message |
|--------|------------|-----------|---------|
| 401 | `invalid_credentials` | Email or password incorrect | "Invalid email or password" |
| 429 | `rate_limit_exceeded` | Too many login attempts | "Too many login attempts. Try again in 15 minutes." |
| 403 | `account_disabled` | User account inactive | "Account disabled. Contact administrator." |

**Security:**
- Rate limiting: 5 attempts per 15 minutes per email
- Failed attempts logged with IP address
- Password never logged or returned in responses
- Exponential backoff after failed attempts

---

### 3.2 POST /v1/auth/refresh

**Purpose:** Refresh expired JWT using refresh token

**Authentication:** None (public endpoint, requires refresh token)

**Request:**
```http
POST /v1/auth/refresh HTTP/1.1
Host: api.leapable.ai
Content-Type: application/json

{
  "refresh_token": "rt_1a2b3c4d5e6f7g8h9i0j..."
}
```

**Success Response (200 OK):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "rt_9z8y7x6w5v4u3t2s1r0q...",
  "token_type": "Bearer",
  "expires_in": 86400
}
```

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 401 | `invalid_token` | Refresh token invalid or expired |
| 401 | `session_revoked` | Session manually revoked by admin |

---

### 3.3 POST /v1/auth/logout

**Purpose:** Invalidate JWT and refresh token (logout)

**Authentication:** Required (JWT Bearer token)

**Request:**
```http
POST /v1/auth/logout HTTP/1.1
Host: api.leapable.ai
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Success Response (204 No Content):**
```
(Empty response body)
```

**Implementation:**
- Deletes session from `user_sessions` table
- JWT added to blacklist (Redis, TTL = remaining token lifetime)

---

### 3.4 POST /v1/users

**Purpose:** Create new dashboard user (admin only)

**Authentication:** Required (JWT, role: admin)

**Request:**
```http
POST /v1/users HTTP/1.1
Host: api.leapable.ai
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
  "email": "manager@example.com",
  "password": "SecurePassword123!",
  "full_name": "Manager User",
  "role": "manager"
}
```

**Success Response (201 Created):**
```json
{
  "user_id": "770f9511-f3ac-52e5-b827-557766551888",
  "email": "manager@example.com",
  "full_name": "Manager User",
  "role": "manager",
  "is_active": true,
  "email_verified": false,
  "created_at": "2025-11-26T18:30:45.123Z"
}
```

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 409 | `email_exists` | Email already registered for this tenant |
| 403 | `insufficient_permissions` | Non-admin user attempting to create user |

---

### 3.5 POST /v1/feedback

**Purpose:** Submit dispute/feedback on alignment insight

**Authentication:** Required (JWT or API Key)

**Request:**
```http
POST /v1/feedback HTTP/1.1
Host: api.leapable.ai
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
Content-Type: application/json

{
  "insight_id": "aa0f9511-f3ac-52e5-b827-557766551444",
  "dispute_category": "wrong_interpretation",
  "dispute_reason": "The meeting was about customer feedback, not internal process optimization.",
  "proposed_correction": "Should align more strongly with Customer Obsession value."
}
```

**Success Response (201 Created):**
```json
{
  "feedback_id": "bb0f9511-f3ac-52e5-b827-557766551555",
  "insight_id": "aa0f9511-f3ac-52e5-b827-557766551444",
  "status": "pending",
  "submitted_at": "2025-11-26T19:15:30.456Z",
  "estimated_review_time": "24-48 hours"
}
```

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 404 | `insight_not_found` | Insight ID doesn't exist |
| 409 | `duplicate_feedback` | Feedback already submitted for this insight |

---

### 3.6 POST /v1/documents/upload

**Purpose:** Upload MVV or reference documents for embedding generation

**Authentication:** Required (scope: `write`)

**Request:**
```http
POST /v1/documents/upload HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary

------WebKitFormBoundary
Content-Disposition: form-data; name="file"; filename="mission_statement.pdf"
Content-Type: application/pdf

<binary file content>
------WebKitFormBoundary
Content-Disposition: form-data; name="document_type"

mission
------WebKitFormBoundary
Content-Disposition: form-data; name="filename"

mission_statement.pdf
------WebKitFormBoundary--
```

**Request Schema:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `file` | binary | Yes | Max 50MB, types: PDF/DOCX/MD/TXT | Document file |
| `document_type` | string | No | Enum: `mission`, `vision`, `value`, `reference` | Semantic categorization |
| `filename` | string | No | Max 255 chars, safe characters only | Override original filename |
| `value_association` | string | No | Max 100 chars | If document_type=value, which specific value |

**Success Response (201 Created):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "mission_statement.pdf",
  "file_type": "pdf",
  "file_size_bytes": 245680,
  "processing_status": "pending",
  "processing_job_id": "660f9511-f3ac-52e5-b827-557766551111",
  "uploaded_at": "2025-11-26T12:34:56.789Z",
  "s3_key": "tenant_550e8400/documents/mission_statement_20251126.pdf"
}
```

**Error Responses:**
| Status | Error Code | Condition | Message |
|--------|------------|-----------|---------|
| 400 | `invalid_file_type` | File extension not in [pdf, docx, md, txt] | "File type 'xlsx' is not supported. Allowed types: pdf, docx, md, txt" |
| 413 | `file_too_large` | File exceeds 50MB | "File size 52428800 bytes exceeds maximum 52428800 bytes" |
| 507 | `quota_exceeded` | Tenant storage quota reached | "Storage quota exceeded. Current: 9.8GB, Limit: 10GB. Upgrade plan or delete documents." |
| 422 | `processing_failed` | Immediate validation failure | "Unable to extract text from PDF. File may be corrupted." |

**Idempotency:**
- Duplicate detection via `file_hash` (SHA-256 of content)
- If hash exists with status `completed`, return existing document_id with 200 OK
- If hash exists with status `pending`/`processing`, return job_id with 202 Accepted

**Implementation Notes:**
- S3 upload uses pre-signed URLs (5-minute expiration)
- Processing job queued to Celery high-priority queue
- Async processing: Extract text → Chunk → Generate embeddings → Store vectors
- Target completion time: <60 seconds for documents <1MB

---

### 3.2 GET /v1/documents

**Purpose:** List uploaded documents with filtering and pagination

**Authentication:** Required (scope: `read`)

**Request:**
```http
GET /v1/documents?status=completed&limit=50&offset=0 HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
```

**Query Parameters:**
| Parameter | Type | Default | Validation | Description |
|-----------|------|---------|------------|-------------|
| `status` | string | (all) | Enum: `pending`, `processing`, `completed`, `failed` | Filter by processing status |
| `document_type` | string | (all) | Enum: `mission`, `vision`, `value`, `reference` | Filter by semantic type |
| `limit` | integer | 20 | Min: 1, Max: 100 | Results per page |
| `offset` | integer | 0 | Min: 0 | Pagination offset |
| `sort` | string | `uploaded_at:desc` | Format: `{field}:{asc\|desc}` | Sort order |

**Success Response (200 OK):**
```json
{
  "total_count": 147,
  "limit": 50,
  "offset": 0,
  "documents": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "filename": "mission_statement.pdf",
      "file_type": "pdf",
      "file_size_bytes": 245680,
      "processing_status": "completed",
      "document_type": "mission",
      "token_count": 1250,
      "chunk_count": 1,
      "uploaded_at": "2025-11-26T12:34:56.789Z",
      "processed_at": "2025-11-26T12:35:42.123Z"
    }
  ]
}
```

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 400 | `invalid_query_parameter` | Invalid sort field or enum value |
| 401 | `unauthorized` | Missing or invalid API key |

---

### 3.3 GET /v1/documents/{id}/vectors

**Purpose:** Retrieve vector embeddings for a specific document

**Authentication:** Required (scope: `read`)

**Request:**
```http
GET /v1/documents/550e8400-e29b-41d4-a716-446655440000/vectors HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
```

**Success Response (200 OK):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "mission_statement.pdf",
  "total_chunks": 3,
  "embedding_dimensions": 768,
  "vectors": [
    {
      "vector_id": "770f9511-f3ac-52e5-b827-557766551111",
      "chunk_index": 0,
      "chunk_text": "Our mission is to empower teams through...",
      "embedding_preview": [0.0234, -0.1245, 0.3456, "... (768 dimensions)"],
      "vector_type": "mission",
      "confidence_score": 0.95
    },
    {
      "vector_id": "880f9511-f3ac-52e5-b827-557766551222",
      "chunk_index": 1,
      "chunk_text": "By leveraging data-driven insights...",
      "embedding_preview": [0.1111, -0.2222, 0.3333, "..."],
      "vector_type": "mission",
      "confidence_score": 0.92
    }
  ]
}
```

**Response Field Notes:**
- `embedding_preview`: First 3 dimensions + ellipsis (full vectors via binary download)
- `confidence_score`: ONNX model inference confidence (0.0-1.0)
- Full 768-dimensional vectors available via: `GET /v1/documents/{id}/vectors/download` (returns binary array)

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 404 | `document_not_found` | Document ID doesn't exist or not in tenant scope |
| 409 | `document_processing` | Document processing not completed yet |

---

### 3.4 PUT /v1/company/profile

**Purpose:** Update company MVV configuration and trigger North Star recomputation

**Authentication:** Required (scope: `admin`)

**Request:**
```http
PUT /v1/company/profile HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
Content-Type: application/json

{
  "company_name": "Acme Corporation",
  "industry": "Enterprise Software",
  "mission_statement": "To empower teams with intelligent alignment tools that drive business outcomes.",
  "vision_statement": "A world where every employee understands and contributes to company goals.",
  "core_values": [
    {
      "name": "Customer Obsession",
      "description": "We prioritize customer success in every decision."
    },
    {
      "name": "Continuous Learning",
      "description": "We embrace growth through experimentation and feedback."
    }
  ],
  "mvv_weights": {
    "mission": 0.35,
    "vision": 0.30,
    "values": 0.35
  },
  "autonomy_radius_default": 0.25
}
```

**Request Schema:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `company_name` | string | Yes | Max 255 chars | Display name |
| `industry` | string | No | Max 100 chars | Industry classification |
| `mission_statement` | string | Yes | Min 10 chars | Mission text |
| `vision_statement` | string | Yes | Min 10 chars | Vision text |
| `core_values` | array | Yes | Min 1, Max 10 values | Array of {name, description} |
| `mvv_weights` | object | Yes | Keys: mission/vision/values, sum=1.0 | Weighting for North Star |
| `autonomy_radius_default` | float | No | Range: 0.1-0.9 | Default autonomy threshold |

**Success Response (200 OK):**
```json
{
  "profile_id": "990f9511-f3ac-52e5-b827-557766551333",
  "north_star_composite_id": "aa0f9511-f3ac-52e5-b827-557766551444",
  "north_star_version": 3,
  "north_star_last_updated": "2025-11-26T13:45:20.567Z",
  "message": "Company profile updated successfully. North Star composite recomputed.",
  "processing_summary": {
    "mission_embeddings_generated": 2,
    "vision_embeddings_generated": 1,
    "values_embeddings_generated": 4,
    "total_vectors": 7,
    "computation_time_ms": 450
  }
}
```

**Error Responses:**
| Status | Error Code | Condition | Details |
|--------|------------|-----------|---------|
| 400 | `validation_error` | Invalid field values | Field-specific validation errors |
| 422 | `weights_sum_error` | mvv_weights don't sum to 1.0 | "MVV weights must sum to 1.0. Current sum: 0.95" |
| 422 | `embedding_generation_failed` | ONNX model inference error | "Failed to generate embeddings for mission statement" |

**Side Effects:**
1. Increments `company_profile.north_star_version`
2. Invalidates cached North Star in Redis: `DELETE north_star:{tenant_id}`
3. Triggers recalculation of all active employee alignment scores (async job)
4. Webhooks triggered for `north_star.updated` event

**Implementation Notes:**
- Atomic operation: Profile update + North Star computation in single transaction
- If North Star computation fails, entire operation rolls back
- Old North Star version retained for 30 days (audit trail)

---

### 3.5 GET /v1/company/north-star

**Purpose:** Retrieve current North Star composite metadata (not raw vector)

**Authentication:** Required (scope: `read`)

**Request:**
```http
GET /v1/company/north-star HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
```

**Success Response (200 OK):**
```json
{
  "north_star_id": "aa0f9511-f3ac-52e5-b827-557766551444",
  "version": 3,
  "last_updated": "2025-11-26T13:45:20.567Z",
  "components": {
    "mission": {
      "weight": 0.35,
      "source_documents": ["550e8400-e29b-41d4-a716-446655440000"],
      "vector_count": 2
    },
    "vision": {
      "weight": 0.30,
      "source_documents": ["660f9511-f3ac-52e5-b827-557766551111"],
      "vector_count": 1
    },
    "values": {
      "weight": 0.35,
      "source_documents": [
        "770f9511-f3ac-52e5-b827-557766551222",
        "880f9511-f3ac-52e5-b827-557766551333"
      ],
      "vector_count": 4
    }
  },
  "dimensions": 768,
  "norm": 1.0,
  "autonomy_radius_default": 0.25,
  "active_insights_count": 15420
}
```

**Response Notes:**
- Raw 768-dimensional vector NOT returned (privacy + size)
- `norm`: Always 1.0 (vectors are L2-normalized)
- `active_insights_count`: Number of alignment_insights using this version

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 404 | `north_star_undefined` | MVV not configured yet |
| 401 | `unauthorized` | Invalid API key |

---

### 3.6 POST /v1/transcription/relay

**Purpose:** Relay audio hash to Salad API for transcription (Desktop Agent proxy)

**Authentication:** Required (scope: `write`)

**Request:**
```http
POST /v1/transcription/relay HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
Content-Type: application/json

{
  "audio_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "desktop_agent_id": "da_550e8400-e29b-41d4-a716-446655440000",
  "language_hint": "en-US",
  "priority": "normal"
}
```

**Request Schema:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `audio_hash` | string | Yes | 64-char hex (SHA-256) | Audio file identifier (never raw audio) |
| `desktop_agent_id` | string | Yes | Format: `da_{uuid}` | Desktop Agent identifier |
| `language_hint` | string | No | ISO 639-1 code | Expected language for transcription |
| `priority` | string | No | Enum: `low`, `normal`, `high` | Processing priority |

**Success Response (200 OK - Synchronous):**
```json
{
  "relay_job_id": "bb0f9511-f3ac-52e5-b827-557766551555",
  "audio_hash": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "status": "completed",
  "transcript": "In today's standup, we discussed the new customer onboarding flow and identified three key improvements...",
  "word_count": 47,
  "confidence_score": 0.94,
  "language_detected": "en-US",
  "processing_time_ms": 1850
}
```

**Error Responses:**
| Status | Error Code | Condition | Message |
|--------|------------|-----------|---------|
| 400 | `invalid_audio_hash` | Hash format invalid | "Audio hash must be 64-character hexadecimal SHA-256" |
| 504 | `salad_timeout` | Salad API didn't respond within 30s | "Transcription service timeout. Try again with priority=high" |
| 502 | `salad_unavailable` | Salad API returned 5xx error | "Transcription service temporarily unavailable" |
| 409 | `duplicate_request` | Same audio_hash already processed today | "Transcript already exists for this audio hash. Use GET /v1/transcription/{hash}" |

**Implementation Notes:**
- **Synchronous endpoint**: Waits for Salad API response (30s timeout)
- Deduplication: Same audio_hash on same day returns cached transcript (200 OK)
- Transcript stored in `relay_jobs` table for 7 days
- No raw audio transmitted (only hash identifier)
- Salad API authentication handled server-side

**Privacy Guarantee:**
- Audio content NEVER leaves Desktop Agent until hash-based relay
- Server NEVER receives raw audio bytes
- Transcripts stored tenant-scoped with 7-day TTL

---

### 3.7 GET /v1/insights

**Purpose:** Query alignment insights with filtering by employee, org unit, date range

**Authentication:** Required (scope: `read`)

**Request:**
```http
GET /v1/insights?orgunit_id=770f9511&start_date=2025-11-01&end_date=2025-11-26&limit=100&offset=0 HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
```

**Query Parameters:**
| Parameter | Type | Required | Validation | Description |
|-----------|------|----------|------------|-------------|
| `employee_id` | UUID | No | Valid UUID | Filter by specific employee |
| `orgunit_id` | UUID | No | Valid UUID | Filter by organizational unit |
| `start_date` | string | No | ISO 8601 date | Inclusive start date |
| `end_date` | string | No | ISO 8601 date | Inclusive end date |
| `min_alignment_score` | float | No | 0.0-1.0 | Filter by minimum alignment |
| `signal_type` | string | No | Enum: email/meeting/document/chat | Filter by signal source |
| `limit` | integer | No | 1-500, default: 100 | Results per page |
| `offset` | integer | No | Min: 0 | Pagination offset |

**Success Response (200 OK):**
```json
{
  "total_count": 15420,
  "limit": 100,
  "offset": 0,
  "date_range": {
    "start": "2025-11-01T00:00:00Z",
    "end": "2025-11-26T23:59:59Z"
  },
  "insights": [
    {
      "id": "cc0f9511-f3ac-52e5-b827-557766551666",
      "employee_id": "dd0f9511-f3ac-52e5-b827-557766551777",
      "orgunit_id": "770f9511-f3ac-52e5-b827-557766551888",
      "assessment_timestamp": "2025-11-26T14:23:15.456Z",
      "composite_score": 0.87,
      "mission_alignment": 0.91,
      "vision_alignment": 0.84,
      "values_alignment": {
        "Customer Obsession": 0.89,
        "Continuous Learning": 0.86
      },
      "signal_type": "meeting",
      "signal_summary": "Discussed customer feedback prioritization for Q4 roadmap",
      "orbital_position": {
        "angle": 45.2,
        "distance": 0.13,
        "velocity": 0.002
      },
      "north_star_version": 3
    }
  ]
}
```

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 400 | `invalid_date_range` | start_date > end_date or span > 365 days |
| 401 | `unauthorized` | Invalid API key |

---

### 3.8 POST /v1/webhooks

**Purpose:** Register webhook endpoint for alignment event notifications

**Authentication:** Required (scope: `admin`)

**Request:**
```http
POST /v1/webhooks HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
Content-Type: application/json

{
  "name": "Salesforce Alignment Sync",
  "url": "https://hooks.salesforce.com/services/apexrest/alignment",
  "events": ["alignment_score", "orbital_decay", "autonomy_violation"],
  "trigger_rules": {
    "score_threshold": 0.60,
    "decay_velocity_threshold": -0.01,
    "autonomy_radius_breach": true
  },
  "signing_secret": "whsec_4Qn8Z9k3mL7pT2vR6yH1jX5wB0dF8cG3"
}
```

**Request Schema:**
| Field | Type | Required | Validation | Description |
|-------|------|----------|------------|-------------|
| `name` | string | Yes | Max 255 chars | Display name for webhook |
| `url` | string | Yes | HTTPS only, valid URL | Delivery endpoint |
| `events` | array | Yes | Min 1, valid event types | Event subscriptions |
| `trigger_rules` | object | Yes | Valid rule schema | Conditional trigger logic |
| `signing_secret` | string | Yes | Min 32 chars | HMAC secret for payload verification |

**Success Response (201 Created):**
```json
{
  "webhook_id": "ee0f9511-f3ac-52e5-b827-557766551999",
  "name": "Salesforce Alignment Sync",
  "url": "https://hooks.salesforce.com/services/apexrest/alignment",
  "events": ["alignment_score", "orbital_decay", "autonomy_violation"],
  "is_active": true,
  "validation_status": "valid",
  "test_delivery": {
    "http_status": 200,
    "duration_ms": 125,
    "message": "Test webhook delivered successfully"
  },
  "created_at": "2025-11-26T15:10:30.789Z"
}
```

**Error Responses:**
| Status | Error Code | Condition | Message |
|--------|------------|-----------|---------|
| 400 | `invalid_url` | URL not HTTPS | "Webhook URL must use HTTPS protocol" |
| 409 | `max_webhooks_reached` | Tenant has 10 active webhooks (limit) | "Maximum 10 webhooks allowed per tenant. Delete unused webhooks." |
| 422 | `test_delivery_failed` | Test POST to URL failed | "Test delivery failed: Connection timeout after 5s" |

**Webhook Delivery Format (sent to registered URL):**
```json
{
  "webhook_id": "ee0f9511-f3ac-52e5-b827-557766551999",
  "event_type": "orbital_decay",
  "timestamp": "2025-11-26T16:45:12.345Z",
  "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
  "data": {
    "employee_id": "dd0f9511-f3ac-52e5-b827-557766551777",
    "alignment_score": 0.58,
    "orbital_distance": 0.42,
    "velocity": -0.015,
    "decay_detected": true,
    "consecutive_negative_velocities": 3
  }
}
```

**Webhook Headers (sent with POST):**
- `Content-Type: application/json`
- `X-Webhook-Signature: sha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`
- `X-Webhook-ID: ee0f9511-f3ac-52e5-b827-557766551999`
- `X-Webhook-Timestamp: 2025-11-26T16:45:12.345Z`

---

### 3.9 GET /v1/webhooks/{id}/deliveries

**Purpose:** Retrieve delivery log for webhook debugging

**Authentication:** Required (scope: `admin`)

**Request:**
```http
GET /v1/webhooks/ee0f9511-f3ac-52e5-b827-557766551999/deliveries?limit=50 HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
```

**Success Response (200 OK):**
```json
{
  "webhook_id": "ee0f9511-f3ac-52e5-b827-557766551999",
  "webhook_name": "Salesforce Alignment Sync",
  "total_deliveries": 342,
  "success_rate": 0.987,
  "deliveries": [
    {
      "delivery_id": "ff0f9511-f3ac-52e5-b827-557766552000",
      "attempted_at": "2025-11-26T16:45:12.345Z",
      "delivery_status": "success",
      "http_status_code": 200,
      "duration_ms": 145,
      "retry_count": 0,
      "event_type": "orbital_decay",
      "payload_size_bytes": 512
    },
    {
      "delivery_id": "gg0f9511-f3ac-52e5-b827-557766552111",
      "attempted_at": "2025-11-26T16:30:05.123Z",
      "delivery_status": "failed",
      "http_status_code": 500,
      "duration_ms": 5000,
      "retry_count": 5,
      "error_message": "Max retries exceeded. Last error: Connection timeout",
      "event_type": "alignment_score"
    }
  ]
}
```

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 404 | `webhook_not_found` | Webhook ID doesn't exist or not in tenant scope |

---

### 3.10 DELETE /v1/webhooks/{id}

**Purpose:** Delete webhook configuration (soft delete, preserves delivery logs)

**Authentication:** Required (scope: `admin`)

**Request:**
```http
DELETE /v1/webhooks/ee0f9511-f3ac-52e5-b827-557766551999 HTTP/1.1
Host: api.leapable.ai
X-API-Key: lp_ent_a1b2c3d4_...
```

**Success Response (204 No Content):**
```
(Empty response body)
```

**Error Responses:**
| Status | Error Code | Condition |
|--------|------------|-----------|
| 404 | `webhook_not_found` | Webhook ID doesn't exist |

---

## 4. WebSocket Contracts

### 4.1 WebSocket /stream

**Purpose:** Real-time streaming of alignment events to client

**Authentication:** Query parameter `?api_key={api_key}`

**Connection:**
```javascript
const ws = new WebSocket('wss://api.leapable.ai/stream?api_key=lp_ent_a1b2c3d4_...');

ws.onopen = () => {
  console.log('Connected to alignment stream');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Event:', data);
};
```

**Subscription Message (client → server):**
```json
{
  "action": "subscribe",
  "channels": ["alignment_scores", "orbital_decay"],
  "filters": {
    "orgunit_id": "770f9511-f3ac-52e5-b827-557766551888",
    "min_alignment_score": 0.0
  }
}
```

**Event Message (server → client):**
```json
{
  "event": "alignment_score",
  "timestamp": "2025-11-26T17:23:45.678Z",
  "data": {
    "employee_id": "dd0f9511-f3ac-52e5-b827-557766551777",
    "composite_score": 0.87,
    "orbital_position": {
      "angle": 45.2,
      "distance": 0.13,
      "velocity": 0.002
    }
  }
}
```

**Available Channels:**
- `alignment_scores`: Real-time alignment score updates
- `orbital_decay`: Decay alerts (3 consecutive negative velocities)
- `north_star_updates`: North Star recomputation events
- `document_processing`: Document upload status changes

**Heartbeat:**
- Server sends `{"type": "ping"}` every 30 seconds
- Client must respond with `{"type": "pong"}` within 10 seconds
- Connection closed if 3 consecutive pings missed

---

## 5. Request/Response Schemas

### 5.1 Common Data Types (TypeScript)

```typescript
// Core Identifiers
type TenantID = string;  // UUID format
type DocumentID = string;  // UUID format
type EmployeeID = string;  // UUID format
type WebhookID = string;  // UUID format

// Timestamps (ISO 8601)
type Timestamp = string;  // "2025-11-26T17:23:45.678Z"

// Embeddings
interface Vector768 {
  dimensions: 768;
  values: number[];  // Array of 768 floats
  norm: 1.0;  // Always L2-normalized
}

// Alignment Score
interface AlignmentScore {
  composite_score: number;  // 0.0-1.0
  mission_alignment: number;
  vision_alignment: number;
  values_alignment: Record<string, number>;  // {value_name: score}
}

// Orbital Position
interface OrbitalPosition {
  angle: number;  // 0-360 degrees
  distance: number;  // 0.0-1.0 (1 - alignment_score)
  velocity: number;  // Change in score per second
}

// MVV Weights
interface MVVWeights {
  mission: number;  // 0.0-1.0
  vision: number;  // 0.0-1.0
  values: number;  // 0.0-1.0
  // Constraint: mission + vision + values = 1.0
}

// Processing Status
enum ProcessingStatus {
  PENDING = "pending",
  PROCESSING = "processing",
  COMPLETED = "completed",
  FAILED = "failed"
}

// Signal Type
enum SignalType {
  EMAIL = "email",
  MEETING = "meeting",
  DOCUMENT = "document",
  CHAT = "chat",
  MANUAL = "manual"
}
```

### 5.2 Request Validation Rules

**Global Rules:**
- All UUIDs validated with regex: `^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$`
- All timestamps in ISO 8601 format with timezone
- All text fields sanitized for XSS (escape HTML)
- All numeric fields validated for range (no Infinity, NaN)

**String Sanitization:**
```python
import bleach

def sanitize_text(text: str) -> str:
    """Remove potential XSS vectors from user input"""
    return bleach.clean(
        text,
        tags=[],  # No HTML tags allowed
        strip=True,
        strip_comments=True
    )
```

---

## 6. Error Response Standard

### 6.1 Error Response Format

**All error responses follow this structure:**

```json
{
  "error": "error_code",
  "message": "Human-readable error description",
  "details": [
    {
      "field": "email",
      "issue": "Invalid email format",
      "received": "not-an-email"
    }
  ],
  "request_id": "req_1a2b3c4d5e6f7g8h9i0j",
  "timestamp": "2025-11-26T17:45:30.123Z",
  "documentation_url": "https://docs.leapable.ai/errors#error_code"
}
```

### 6.2 HTTP Status Codes

| Status | Usage | Examples |
|--------|-------|----------|
| **200 OK** | Successful GET/PUT/PATCH | Document retrieved, profile updated |
| **201 Created** | Resource created | Document uploaded, webhook registered |
| **202 Accepted** | Async operation queued | Processing job accepted |
| **204 No Content** | Successful DELETE | Webhook deleted |
| **400 Bad Request** | Invalid request syntax | Malformed JSON, invalid parameters |
| **401 Unauthorized** | Missing/invalid authentication | Missing X-API-Key, expired key |
| **403 Forbidden** | Valid auth, insufficient permissions | Scope missing, tenant access denied |
| **404 Not Found** | Resource doesn't exist | Document not found, webhook not found |
| **409 Conflict** | Resource state conflict | Duplicate webhook, quota exceeded |
| **413 Payload Too Large** | Request body too large | File exceeds 50MB |
| **422 Unprocessable Entity** | Semantic validation failure | MVV weights don't sum to 1.0 |
| **429 Too Many Requests** | Rate limit exceeded | Quota exhausted for minute |
| **500 Internal Server Error** | Server-side error | Database connection failed |
| **502 Bad Gateway** | Upstream service failure | Salad API unreachable |
| **503 Service Unavailable** | Temporary outage | Maintenance mode |
| **504 Gateway Timeout** | Upstream timeout | Salad API didn't respond in 30s |

### 6.3 Common Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `unauthorized` | 401 | Missing or invalid API key |
| `insufficient_scope` | 403 | API key lacks required scope |
| `tenant_not_found` | 404 | Tenant ID doesn't exist |
| `document_not_found` | 404 | Document ID doesn't exist in tenant scope |
| `validation_error` | 400 | One or more fields failed validation |
| `invalid_file_type` | 400 | File type not supported |
| `file_too_large` | 413 | File exceeds size limit |
| `quota_exceeded` | 507 | Storage or request quota reached |
| `rate_limit_exceeded` | 429 | Too many requests in time window |
| `north_star_undefined` | 404 | MVV not configured for tenant |
| `weights_sum_error` | 422 | MVV weights don't sum to 1.0 |
| `webhook_test_failed` | 422 | Test delivery to webhook URL failed |
| `duplicate_request` | 409 | Idempotency key already processed |
| `salad_timeout` | 504 | Transcription service timeout |
| `salad_unavailable` | 502 | Transcription service down |

### 6.4 Error Handling Best Practices

**Client Implementation:**
```typescript
async function uploadDocument(file: File) {
  try {
    const response = await fetch('/v1/documents/upload', {
      method: 'POST',
      headers: {'X-API-Key': API_KEY},
      body: formData
    });

    if (!response.ok) {
      const error = await response.json();

      switch (error.error) {
        case 'file_too_large':
          showError('File too large. Max 50MB.');
          break;
        case 'quota_exceeded':
          showError('Storage quota exceeded. Upgrade plan.');
          break;
        case 'rate_limit_exceeded':
          const retryAfter = response.headers.get('Retry-After');
          showError(`Rate limited. Retry in ${retryAfter}s`);
          break;
        default:
          showError(`Error: ${error.message}`);
      }
    }
  } catch (e) {
    showError('Network error. Please try again.');
  }
}
```

---

## 7. Rate Limiting & Quotas

### 7.1 Rate Limit Configuration

**Per-Tenant Limits (sliding window):**

| Tier | Requests/Minute | Requests/Hour | Requests/Day |
|------|----------------|---------------|--------------|
| **Starter** | 100 | 2,000 | 20,000 |
| **Professional** | 500 | 10,000 | 100,000 |
| **Enterprise** | 1,000 | 25,000 | Unlimited |

**Implementation:**
- Redis-backed sliding window algorithm
- Per-tenant tracking via `rate_limit:{tenant_id}:{minute|hour|day}` keys
- TTL matches window duration (60s, 3600s, 86400s)

**Rate Limit Headers (included in all responses):**
```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 847
X-RateLimit-Reset: 1732654800
X-RateLimit-Window: 60
```

**429 Response:**
```json
{
  "error": "rate_limit_exceeded",
  "message": "Rate limit exceeded for minute window. Limit: 1000 requests.",
  "request_id": "req_1a2b3c4d5e6f7g8h9i0j",
  "retry_after": 23
}
```

### 7.2 Storage Quotas

| Tier | Document Storage | Embedding Vectors | Insights Retention |
|------|-----------------|-------------------|-------------------|
| **Starter** | 10 GB | 100,000 vectors | 30 days |
| **Professional** | 100 GB | 1,000,000 vectors | 90 days |
| **Enterprise** | 1 TB | Unlimited | 365 days |

**Quota Enforcement:**
- Checked on document upload (507 Insufficient Storage)
- Soft limit warnings at 80%, 90%, 95%
- Hard limit at 100% (uploads blocked)

---

## 8. OpenAPI Specification

### 8.1 OpenAPI 3.0 Schema (Partial)

```yaml
openapi: 3.0.3
info:
  title: Leapable Web Platform API
  version: 1.0.0
  description: |
    RESTful API for alignment insights, document processing, and webhook management.

    **Authentication:** API Key via X-API-Key header
    **Base URL:** https://api.leapable.ai/v1
  contact:
    email: api-support@leapable.ai
  license:
    name: Proprietary

servers:
  - url: https://api.leapable.ai/v1
    description: Production API
  - url: https://staging-api.leapable.ai/v1
    description: Staging API

security:
  - ApiKeyAuth: []

paths:
  /documents/upload:
    post:
      summary: Upload document for embedding generation
      operationId: uploadDocument
      tags: [Documents]
      security:
        - ApiKeyAuth: []
      requestBody:
        required: true
        content:
          multipart/form-data:
            schema:
              type: object
              required: [file]
              properties:
                file:
                  type: string
                  format: binary
                  description: Document file (PDF, DOCX, MD, TXT)
                document_type:
                  type: string
                  enum: [mission, vision, value, reference]
                filename:
                  type: string
                  maxLength: 255
      responses:
        '201':
          description: Document uploaded successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentUploadResponse'
        '400':
          $ref: '#/components/responses/BadRequest'
        '413':
          $ref: '#/components/responses/PayloadTooLarge'

  /documents:
    get:
      summary: List uploaded documents
      operationId: listDocuments
      tags: [Documents]
      parameters:
        - name: status
          in: query
          schema:
            type: string
            enum: [pending, processing, completed, failed]
        - name: limit
          in: query
          schema:
            type: integer
            minimum: 1
            maximum: 100
            default: 20
        - name: offset
          in: query
          schema:
            type: integer
            minimum: 0
            default: 0
      responses:
        '200':
          description: Paginated list of documents
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DocumentListResponse'

  /company/profile:
    put:
      summary: Update company MVV profile
      operationId: updateCompanyProfile
      tags: [Company]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CompanyProfileUpdate'
      responses:
        '200':
          description: Profile updated, North Star recomputed
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/CompanyProfileResponse'
        '422':
          $ref: '#/components/responses/UnprocessableEntity'

  /webhooks:
    post:
      summary: Register webhook endpoint
      operationId: createWebhook
      tags: [Webhooks]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/WebhookCreate'
      responses:
        '201':
          description: Webhook registered successfully
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/WebhookResponse'
        '422':
          $ref: '#/components/responses/UnprocessableEntity'

components:
  securitySchemes:
    ApiKeyAuth:
      type: apiKey
      in: header
      name: X-API-Key
      description: |
        API key with format: lp_{tier}_{tenant_prefix}_{suffix}
        Example: lp_ent_a1b2c3d4_f7g8h9i0j1k2l3m4n5o6p7q8r9s0t1u2

  schemas:
    DocumentUploadResponse:
      type: object
      required: [document_id, filename, file_type, processing_status]
      properties:
        document_id:
          type: string
          format: uuid
        filename:
          type: string
        file_type:
          type: string
        file_size_bytes:
          type: integer
        processing_status:
          type: string
          enum: [pending, processing, completed, failed]
        processing_job_id:
          type: string
          format: uuid
        uploaded_at:
          type: string
          format: date-time

    CompanyProfileUpdate:
      type: object
      required: [company_name, mission_statement, vision_statement, core_values, mvv_weights]
      properties:
        company_name:
          type: string
          maxLength: 255
        mission_statement:
          type: string
          minLength: 10
        vision_statement:
          type: string
          minLength: 10
        core_values:
          type: array
          minItems: 1
          maxItems: 10
          items:
            type: object
            required: [name, description]
            properties:
              name:
                type: string
              description:
                type: string
        mvv_weights:
          type: object
          required: [mission, vision, values]
          properties:
            mission:
              type: number
              minimum: 0.0
              maximum: 1.0
            vision:
              type: number
              minimum: 0.0
              maximum: 1.0
            values:
              type: number
              minimum: 0.0
              maximum: 1.0
          description: Weights must sum to 1.0

    ErrorResponse:
      type: object
      required: [error, message, request_id, timestamp]
      properties:
        error:
          type: string
        message:
          type: string
        details:
          type: array
          items:
            type: object
        request_id:
          type: string
        timestamp:
          type: string
          format: date-time
        documentation_url:
          type: string
          format: uri

  responses:
    BadRequest:
      description: Invalid request syntax or parameters
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

    Unauthorized:
      description: Missing or invalid API key
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

    UnprocessableEntity:
      description: Semantic validation failure
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'

    PayloadTooLarge:
      description: Request payload exceeds size limit
      content:
        application/json:
          schema:
            $ref: '#/components/schemas/ErrorResponse'
```

---

## 9. Implementation Notes

### 9.1 Middleware Stack (FastAPI)

```python
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI(title="Leapable API", version="1.0.0")

# Middleware execution order (bottom to top)
app.add_middleware(LoggingMiddleware)  # 5. Log all requests/responses
app.add_middleware(ErrorHandlingMiddleware)  # 4. Catch exceptions
app.add_middleware(TenantContextMiddleware)  # 3. Inject tenant DB session
app.add_middleware(RateLimitingMiddleware)  # 2. Check rate limits
app.add_middleware(AuthenticationMiddleware)  # 1. Validate API key
```

### 9.2 Authentication Middleware

```python
import hashlib
from fastapi import HTTPException, status

class AuthenticationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Skip auth for health check
        if request.url.path == "/health":
            return await call_next(request)

        # Extract API key from header
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": "unauthorized",
                    "message": "Missing X-API-Key header"
                }
            )

        # Hash key for lookup
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()

        # Query master registry
        api_key_record = await db.query(APIKey).filter(
            APIKey.key_hash == key_hash,
            APIKey.is_active == True
        ).first()

        if not api_key_record:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": "unauthorized",
                    "message": "Invalid or expired API key"
                }
            )

        # Check expiration
        if api_key_record.expires_at and api_key_record.expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "error": "unauthorized",
                    "message": "API key expired"
                }
            )

        # Inject tenant context
        request.state.tenant_id = api_key_record.tenant_id
        request.state.api_key_id = api_key_record.api_key_id
        request.state.scopes = api_key_record.scopes

        # Update last_used_at (async, non-blocking)
        asyncio.create_task(
            db.query(APIKey).filter(APIKey.api_key_id == api_key_record.api_key_id)
            .update({"last_used_at": datetime.utcnow()})
        )

        return await call_next(request)
```

### 9.3 Rate Limiting Implementation

```python
import redis
from datetime import datetime, timedelta

class RateLimitingMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, redis_client: redis.Redis):
        super().__init__(app)
        self.redis = redis_client

    async def dispatch(self, request: Request, call_next):
        tenant_id = request.state.tenant_id
        tier = await self.get_tenant_tier(tenant_id)

        # Get tier limits
        limits = {
            "starter": {"minute": 100, "hour": 2000, "day": 20000},
            "professional": {"minute": 500, "hour": 10000, "day": 100000},
            "enterprise": {"minute": 1000, "hour": 25000, "day": None}
        }

        # Check minute window
        minute_key = f"rate_limit:{tenant_id}:minute"
        minute_count = self.redis.incr(minute_key)
        if minute_count == 1:
            self.redis.expire(minute_key, 60)

        if minute_count > limits[tier]["minute"]:
            ttl = self.redis.ttl(minute_key)
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "message": f"Rate limit exceeded for minute window. Limit: {limits[tier]['minute']}",
                    "retry_after": ttl
                },
                headers={
                    "Retry-After": str(ttl),
                    "X-RateLimit-Limit": str(limits[tier]["minute"]),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(datetime.now().timestamp()) + ttl)
                }
            )

        # Proceed with request
        response = await call_next(request)

        # Add rate limit headers to response
        response.headers["X-RateLimit-Limit"] = str(limits[tier]["minute"])
        response.headers["X-RateLimit-Remaining"] = str(limits[tier]["minute"] - minute_count)
        response.headers["X-RateLimit-Reset"] = str(int(datetime.now().timestamp()) + self.redis.ttl(minute_key))

        return response
```

### 9.4 Idempotency Implementation

```python
from fastapi import Header, HTTPException

@app.post("/v1/documents/upload")
async def upload_document(
    file: UploadFile,
    request: Request,
    idempotency_key: str = Header(None, alias="Idempotency-Key")
):
    # Compute file hash for deduplication
    file_content = await file.read()
    file_hash = hashlib.sha256(file_content).hexdigest()

    # Check for existing document with same hash
    existing_doc = await db.query(SourceDocument).filter(
        SourceDocument.tenant_id == request.state.tenant_id,
        SourceDocument.file_hash == file_hash
    ).first()

    if existing_doc:
        if existing_doc.processing_status == "completed":
            # Return existing document (200 OK for idempotency)
            return JSONResponse(
                status_code=200,
                content={
                    "document_id": str(existing_doc.id),
                    "processing_status": "completed",
                    "message": "Document already exists with this content"
                }
            )
        elif existing_doc.processing_status in ["pending", "processing"]:
            # Return processing job ID (202 Accepted)
            return JSONResponse(
                status_code=202,
                content={
                    "document_id": str(existing_doc.id),
                    "processing_job_id": str(existing_doc.processing_job_id),
                    "processing_status": existing_doc.processing_status,
                    "message": "Document processing in progress"
                }
            )

    # Proceed with new upload...
```

### 9.5 Tenant Database Resolution

```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

# Global engine cache (per-process)
tenant_engines = {}

async def get_tenant_db_session(tenant_id: str) -> AsyncSession:
    """
    Resolves tenant database connection from master registry.
    Creates connection pool on first access.
    """
    if tenant_id not in tenant_engines:
        # Query master registry for connection string
        tenant_record = await master_db.query(Tenant).filter(
            Tenant.tenant_id == tenant_id,
            Tenant.status == "active"
        ).first()

        if not tenant_record:
            raise HTTPException(
                status_code=404,
                detail={"error": "tenant_not_found", "message": "Tenant not found or inactive"}
            )

        # Decrypt connection string
        decrypted_conn_str = decrypt_with_master_key(tenant_record.db_connection_string)

        # Create engine with connection pooling
        engine = create_async_engine(
            decrypted_conn_str,
            pool_size=5,
            max_overflow=15,
            pool_pre_ping=True,
            pool_recycle=3600
        )

        tenant_engines[tenant_id] = engine

    # Return new session from cached engine
    async with AsyncSession(tenant_engines[tenant_id]) as session:
        yield session
```

### 9.6 CORS Configuration

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://app.leapable.ai",  # Production frontend
        "https://staging-app.leapable.ai"  # Staging frontend
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["X-API-Key", "Content-Type", "Idempotency-Key"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "Retry-After"],
    max_age=600  # Cache preflight for 10 minutes
)
```

---

**End of API Contracts Technical Specification**

*This document defines all API endpoint contracts, authentication flows, error handling, and implementation patterns for the Leapable Web Platform. All implementations MUST adhere to these contracts and the constraints defined in `constitution.md`.*
