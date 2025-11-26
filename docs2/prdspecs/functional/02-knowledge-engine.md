# Functional Specification: Company Knowledge Engine

**Spec ID:** SPEC-EMBED
**Version:** 1.0
**Status:** Approved
**Last Updated:** 2025-11-25

## Overview

The Company Knowledge Engine transforms static organizational documents (Mission, Vision, Values, strategy decks, policy documents) into queryable semantic vectors that form the foundation of the Leapable alignment measurement system. This feature encompasses document upload, processing, chunking, classification, embedding generation via local ONNX inference, and storage in tenant-isolated databases.

## User Stories

### US-EMBED-01: Document Upload
**As an** administrator
**I want to** upload company strategy documents (PDF, DOCX, TXT, Markdown)
**So that** the system can generate semantic vectors for alignment measurement

**Acceptance Criteria:**
- AC-01: Given I am on the Visioneering Studio page, when I drag and drop a 5MB PDF containing our MVV, then the file uploads with progress indicator and queues for processing
- AC-02: Given I upload a document larger than 50MB, when upload completes, then system rejects with error "Maximum file size is 50MB"
- AC-03: Given I upload an unsupported format (.xlsx), when file validation occurs, then system rejects with error "Supported formats: PDF, DOCX, TXT, MD"

### US-EMBED-02: Local ONNX Embedding Generation
**As a** system
**I want to** generate embeddings using local ONNX model (nomic-embed-text-v1.5)
**So that** no document text is sent to external APIs (privacy-first)

**Acceptance Criteria:**
- AC-01: Given document processing pipeline receives a document chunk, when embedding generation stage executes, then ONNX Runtime generates 768-dimensional vector locally without external calls
- AC-02: Given embedding model is nomic-embed-text-v1.5, when any embedding is generated, then output dimensions are exactly 768 (matches Desktop Agent model)
- AC-03: Given document is 10,000 words (13,000 tokens), when processing occurs, then document is chunked since 13,000 > 8,192 token limit

### US-EMBED-03: MVV Weight Configuration
**As an** administrator
**I want to** configure MVV weights (mission: 30%, vision: 30%, values: 40%)
**So that** the North Star composite vector reflects organizational priorities

**Acceptance Criteria:**
- AC-01: Given I am on the NorthStarConfig UI, when I adjust the mission weight slider to 50%, then system recalculates North Star composite and updates visualization
- AC-02: Given weight sliders total is not 100%, when I click Save, then system shows validation error "Weights must sum to 100%"

### US-EMBED-04: Real-Time Processing Status
**As an** administrator
**I want to** track document processing status in real-time
**So that** I know when embeddings are ready for use

**Acceptance Criteria:**
- AC-01: Given I just uploaded a document, when processing pipeline starts, then ProcessingStatus component shows: Extracting → Chunking → Classifying → Embedding → Complete
- AC-02: Given processing fails at Embedding stage, when error occurs, then status shows "Failed: ONNX model error" with retry option

### US-EMBED-05: Tenant-Isolated Storage
**As a** system
**I want to** store embeddings in tenant-isolated database
**So that** vector data never commingles across customers

**Acceptance Criteria:**
- AC-01: Given Tenant A and Tenant B both upload documents, when embeddings are stored, then Tenant A vectors stored in tenant_a schema, Tenant B in tenant_b schema (zero shared tables)
- AC-02: Given query for similar documents, when vector search executes, then search is scoped to current tenant's database only (cross-tenant impossible)

## Requirements

### REQ-EMBED-01: Local ONNX Embedding Generation
**Priority:** MUST
**Story:** US-EMBED-02
**Description:** All embeddings generated using local ONNX Runtime (nomic-embed-text-v1.5)
**Rationale:** Privacy mandate: no text sent to external APIs; mathematical consistency with Desktop Agent

### REQ-EMBED-02: 768-Dimensional Output
**Priority:** MUST
**Story:** US-EMBED-02
**Description:** Embedding output must be exactly 768 dimensions
**Rationale:** Must match Desktop Agent embedding dimensions for cosine similarity calculation

### REQ-EMBED-03: 8,192 Token Context Window
**Priority:** MUST
**Story:** US-EMBED-02
**Description:** Context window is 8,192 tokens for nomic-embed-text-v1.5
**Rationale:** Most business documents fit without chunking, reducing complexity

### REQ-EMBED-04: Supported Document Formats
**Priority:** MUST
**Story:** US-EMBED-01
**Description:** Support PDF, DOCX, TXT, Markdown document formats
**Rationale:** Covers 95% of business document use cases

### REQ-EMBED-05: Maximum Document Size
**Priority:** MUST
**Story:** US-EMBED-01
**Description:** Maximum document size is 50MB
**Rationale:** Prevents resource exhaustion; 50MB covers multi-hundred page documents

### REQ-EMBED-06: Embedding Performance
**Priority:** MUST
**Story:** US-EMBED-02
**Description:** Embedding generation must complete in <200ms per chunk (p95)
**Rationale:** Performance budget from constitution; enables real-time feedback

### REQ-EMBED-07: Tenant-Isolated Storage
**Priority:** MUST
**Story:** US-EMBED-05
**Description:** All embeddings stored in tenant-isolated database (never shared vector DB)
**Rationale:** Architectural constraint from Tenant Factory spec

### REQ-EMBED-08: North Star Composite Calculation
**Priority:** MUST
**Story:** US-EMBED-03
**Description:** North Star composite calculated as weighted centroid of MVV vectors
**Rationale:** Core TNCS physics model; weights customizable per tenant

### REQ-EMBED-09: Async Processing Pipeline
**Priority:** SHOULD
**Story:** US-EMBED-01
**Description:** Document processing pipeline is asynchronous via Celery workers
**Rationale:** Non-blocking uploads; scalable processing

### REQ-EMBED-10: Real-Time Status Updates
**Priority:** SHOULD
**Story:** US-EMBED-04
**Description:** Real-time processing status via WebSocket subscription
**Rationale:** UX requirement; admins need feedback on long-running processes

### REQ-EMBED-11: Chunk Overlap
**Priority:** MUST
**Story:** US-EMBED-02
**Description:** Chunk overlap is 200 tokens when document exceeds context window
**Rationale:** Preserves semantic continuity across chunk boundaries

### REQ-EMBED-12: Automated Classification
**Priority:** SHOULD
**Story:** US-EMBED-03
**Description:** MVV chunks classified using keyword matching + semantic similarity
**Rationale:** Automated classification reduces admin burden; can be manually overridden

### REQ-EMBED-13: Resumable Uploads
**Priority:** MUST
**Story:** US-EMBED-01
**Description:** Resumable uploads via tus-js-client protocol
**Rationale:** Prevents upload failures for large documents on unreliable connections

## Edge Cases

### EC-EMBED-01: Exact Token Boundary
**Requirement:** REQ-EMBED-03
**Scenario:** Document is exactly 8,192 tokens (boundary condition)
**Expected Behavior:** Process as single chunk without splitting

### EC-EMBED-02: Image-Only PDF
**Requirement:** REQ-EMBED-04
**Scenario:** PDF is image-only (scanned document with no text layer)
**Expected Behavior:** Extraction returns zero text, processing fails with "No extractable text found. Use OCR tool first."

### EC-EMBED-03: Zero MVV Weights
**Requirement:** REQ-EMBED-08
**Scenario:** Administrator sets all MVV weights to 0%
**Expected Behavior:** Validation prevents save, requires at least one weight > 0

### EC-EMBED-04: Interrupted Upload
**Requirement:** REQ-EMBED-13
**Scenario:** Upload interrupted at 80% completion
**Expected Behavior:** tus protocol resumes from last checkpoint when reconnected

### EC-EMBED-05: Corrupted ONNX Model
**Requirement:** REQ-EMBED-06
**Scenario:** ONNX model file is corrupted or missing
**Expected Behavior:** Embedding service fails to start, health check reports unhealthy, alert sent to ops

### EC-EMBED-06: Ambiguous Classification
**Requirement:** REQ-EMBED-12
**Scenario:** Document contains "mission" and "vision" keywords equally
**Expected Behavior:** Chunk classified as "strategy" (general), admin can manually reclassify

## Error States

### ERR-EMBED-01: Invalid File Type
**HTTP Code:** 400
**Condition:** Unsupported file format uploaded
**Message:** "Unsupported file format. Supported formats: PDF, DOCX, TXT, MD"
**Recovery:** Display supported formats, reject upload, clear file input

### ERR-EMBED-02: File Too Large
**HTTP Code:** 413
**Condition:** File exceeds 50MB limit
**Message:** "File size exceeds maximum of 50MB"
**Recovery:** Display current file size, suggest compression or splitting

### ERR-EMBED-03: ONNX Inference Error
**HTTP Code:** 500
**Condition:** ONNX Runtime fails during embedding generation
**Message:** "Embedding generation failed. Retrying..."
**Recovery:** Retry up to 3 times, if persistent failure alert ops team

### ERR-EMBED-04: Invalid MVV Weights
**HTTP Code:** 400
**Condition:** MVV weights don't sum to 1.0
**Message:** "MVV weights must sum to 100%"
**Recovery:** Highlight invalid sliders, show current sum, suggest auto-normalize

### ERR-EMBED-05: No Text Extracted
**HTTP Code:** 422
**Condition:** Document extraction yields zero text
**Message:** "No text could be extracted from document. Ensure document is not image-only."
**Recovery:** Suggest OCR preprocessing, provide upload link to alternative service

## Test Plan

### TC-EMBED-01: PDF Extraction
**Type:** Integration
**Requirement:** REQ-EMBED-04
**Description:** Verify PDF text extraction with PyMuPDF
**Steps:**
1. Upload PDF with 10 pages of text + 2 images
2. Verify all text extracted, images ignored
3. Check metadata (page count, author, creation date)
**Expected:** Text extracted correctly, metadata parsed

### TC-EMBED-02: DOCX Extraction
**Type:** Integration
**Requirement:** REQ-EMBED-04
**Description:** Verify DOCX extraction preserves structure
**Steps:**
1. Upload DOCX with headings, paragraphs, tables
2. Verify headings converted to markdown (# syntax)
3. Verify table rows extracted as pipe-delimited
**Expected:** Structure preserved, tables readable

### TC-EMBED-03: Document Chunking
**Type:** Unit
**Requirement:** REQ-EMBED-03, REQ-EMBED-11
**Description:** Verify chunking algorithm for documents > 8,192 tokens
**Steps:**
1. Create document with 15,000 tokens
2. Run chunking algorithm
3. Verify chunks overlap by 200 tokens
4. Verify no chunk exceeds 8,192 tokens
**Expected:** Chunks created with proper overlap, no token limit exceeded

### TC-EMBED-04: ONNX Embedding Generation
**Type:** Integration
**Requirement:** REQ-EMBED-01, REQ-EMBED-02
**Description:** Verify 768-dimensional vector output
**Steps:**
1. Generate embedding for sample text
2. Check output shape (768,)
3. Verify L2 norm = 1.0 (unit normalized)
4. Verify no external API calls made
**Expected:** 768-dim unit vector, local inference only

### TC-EMBED-05: Embedding Performance
**Type:** Performance
**Requirement:** REQ-EMBED-06
**Description:** Verify <200ms p95 latency
**Steps:**
1. Generate embeddings for 100 chunks
2. Measure latency distribution
3. Calculate p95
**Expected:** p95 < 200ms

### TC-EMBED-06: North Star Composite
**Type:** Integration
**Requirement:** REQ-EMBED-08
**Description:** Verify weighted centroid calculation
**Steps:**
1. Upload 3 mission docs, 3 vision docs, 3 value docs
2. Set weights: mission=0.3, vision=0.3, values=0.4
3. Calculate North Star composite
4. Verify weighted average formula applied
5. Verify L2 normalization
**Expected:** Composite vector reflects weighted contributions

### TC-EMBED-07: Tenant Isolation
**Type:** Security
**Requirement:** REQ-EMBED-07
**Description:** Verify embeddings stored in correct tenant schema
**Steps:**
1. Upload document as Tenant A
2. Verify embeddings in tenant_a schema
3. Attempt query from Tenant B context
4. Verify cross-tenant access denied
**Expected:** Zero cross-tenant data leakage

### TC-EMBED-08: Resumable Upload
**Type:** Integration
**Requirement:** REQ-EMBED-13
**Description:** Verify tus protocol resume
**Steps:**
1. Start uploading 40MB document
2. Interrupt at 50%
3. Resume upload
4. Verify upload continues from checkpoint
**Expected:** No duplicate data transfer, upload completes

### TC-EMBED-09: MVV Classification
**Type:** Integration
**Requirement:** REQ-EMBED-12
**Description:** Verify automated chunk classification
**Steps:**
1. Upload document with "mission" keyword
2. Verify chunks with keyword classified as "mission"
3. Upload ambiguous document
4. Verify fallback to "strategy" classification
**Expected:** Accurate classification with fallback

### TC-EMBED-10: End-to-End Pipeline
**Type:** E2E
**Description:** Complete upload-to-embedding flow
**Steps:**
1. Upload DOCX with MVV content
2. Monitor processing status (WebSocket)
3. Verify stages: Extract → Chunk → Classify → Embed → Store
4. Query North Star composite endpoint
5. Verify composite reflects uploaded content
**Expected:** Full pipeline completes, North Star updated

### TC-EMBED-11: WebSocket Status Updates
**Type:** Integration
**Requirement:** REQ-EMBED-10
**Description:** Verify real-time status via WebSocket
**Steps:**
1. Connect WebSocket to /stream
2. Upload document
3. Verify status events received: processing, chunking, embedding, complete
4. Measure latency between stages
**Expected:** Status updates arrive in <2 seconds

### TC-EMBED-12: Error Recovery
**Type:** Integration
**Description:** Verify error handling and retry
**Steps:**
1. Simulate ONNX model failure
2. Verify ERR-EMBED-03 error returned
3. Verify retry logic (3 attempts)
4. Verify ops alert after 3 failures
**Expected:** Graceful degradation, proper alerting

## Integration Points

### INT-EMBED-01: Tenant Factory
**Description:** Embeddings stored in tenant-isolated database schemas
**Contract:** Must use TenantDBPool to get correct database connection
**Reference:** SPEC-TENANT, REQ-EMBED-07

### INT-EMBED-02: TNCS Physics Engine
**Description:** North Star composite vector consumed for alignment scoring
**Contract:** 768-dimensional unit vector, nomic-embed-text-v1.5 model
**Reference:** SPEC-TNCS, REQ-EMBED-08

### INT-EMBED-03: Dashboard
**Description:** Processing status displayed in real-time UI
**Contract:** WebSocket events for pipeline stages
**Reference:** SPEC-DASHBOARD, REQ-EMBED-10

## Compliance

### Constitution Compliance
- ✅ CONST-04: Local ONNX embeddings (no external APIs)
- ✅ CONST-05: nomic-embed-text-v1.5 model (768 dimensions)
- ✅ CONST-07: AES-256 encryption at rest (tenant databases)
- ✅ CONST-08: TLS 1.3 for document uploads

### Security Requirements
- ✅ SEC-05: Local embedding generation (privacy-first)
- ✅ SEC-06: Tenant database isolation (REQ-EMBED-07)

### Performance Budgets
- ✅ Embedding generation: <200ms p95 (REQ-EMBED-06)
- ✅ Document upload: Async via Celery (REQ-EMBED-09)

## Open Questions

### Q-EMBED-01: OCR Integration
**Question:** Should we integrate Tesseract OCR for image-only PDFs?
**Impact:** Enables processing scanned documents
**Priority:** Medium
**Decision Deadline:** Before Phase 2 implementation

### Q-EMBED-02: Vector Database
**Question:** Consider Qdrant or Weaviate for dedicated vector search?
**Impact:** May improve search performance vs pgvector
**Priority:** Low
**Decision Deadline:** Phase 3 (optimization)

### Q-EMBED-03: Multi-Language Support
**Question:** Should we support non-English documents?
**Impact:** nomic-embed-text-v1.5 supports 100+ languages
**Priority:** Medium
**Decision Deadline:** Phase 2 or later

---

**Specification Status:** ✅ APPROVED
**Implementation Phase:** Phase 2 (Weeks 5-7)
**Dependencies:** Phase 1 (Tenant Factory, Auth, API Gateway)
