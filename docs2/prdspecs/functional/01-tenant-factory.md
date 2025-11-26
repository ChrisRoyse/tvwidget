<?xml version="1.0" encoding="UTF-8"?>
<functional_spec id="SPEC-TENANT" version="1.0">

<metadata>
  <title>Tenant Factory & Database Isolation</title>
  <status>approved</status>
  <owner>Leapable Engineering Team</owner>
  <last_updated>2025-11-26</last_updated>
  <related_specs>
    <spec_ref>SPEC-AUTH</spec_ref>
    <spec_ref>SPEC-EMBED</spec_ref>
    <spec_ref>SPEC-TNCS</spec_ref>
  </related_specs>
  <implements_prd_sections>
    <section>3.2 Tenant Factory Model</section>
    <section>4.2 Database Architecture</section>
    <section>5.1 Authentication</section>
  </implements_prd_sections>
</metadata>

<overview>
The Tenant Factory & Database Isolation system is the foundational architectural component that ensures absolute data segregation between customers in the Leapable Web Platform. This specification defines how the platform provisions, manages, and secures isolated databases for each tenant while maintaining zero possibility of cross-tenant data access.

## What This Feature Accomplishes
The Tenant Factory creates and manages dedicated database instances for each customer organization (tenant), using SQLite for SMB/Starter tier customers and PostgreSQL schema isolation for Enterprise tier customers. Each tenant receives a completely isolated data store where all embeddings, documents, alignment insights, and configuration data reside exclusively.

## Why It Exists
Traditional multi-tenant SaaS architectures use row-level isolation (shared tables with tenant_id filtering), which introduces security risks and compliance challenges. The Leapable platform requires **mathematical certainty** that customer data cannot commingle due to:
1. Privacy-first guarantee: Customer documents and embeddings never leave their isolated database
2. Compliance requirements: GDPR, HIPAA, SOC 2 mandate architectural data isolation
3. Zero-trust security model: Database-level isolation prevents software bugs from causing data leaks
4. Enterprise trust: Customers require proof that their data is physically separated from competitors

## Who Benefits
- **New Customers**: Automated provisioning creates isolated databases within 30 seconds of signup
- **Admin Users**: API key-based authentication automatically routes requests to the correct tenant database
- **Platform Operations**: Simplified database management with tenant-specific backup, scaling, and migration
- **Security Auditors**: Architectural isolation provides verifiable compliance with data residency requirements

## Architectural Principles
1. **Database-per-Tenant (Enterprise)**: Each Enterprise customer receives a dedicated PostgreSQL schema with isolated role-based access
2. **File-per-Tenant (SMB)**: Each Starter/SMB customer receives a dedicated encrypted SQLite file
3. **Zero Shared Customer Data**: The only shared database is the tenant registry, containing ONLY metadata (tenant_id, tier, created_at)
4. **API Key-Encoded Routing**: API keys include tenant_id prefix enabling O(1) tenant resolution without database lookups
5. **Encryption at Rest**: All tenant databases encrypted with AES-256; keys stored in secrets manager
</overview>

<user_stories>

<story id="US-TENANT-01" priority="must-have">
  <narrative>
    As a new customer completing signup
    I want my organization to receive an isolated database automatically
    So that my data is completely separated from other customers from day one
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I complete the signup form with payment confirmation for Starter tier</given>
      <when>The signup service provisions a new tenant</when>
      <then>
        - A dedicated SQLite database file is created at {SQLITE_DATA_DIR}/tenant_{uuid}.db
        - The SQLite file is encrypted using sqlcipher with AES-256
        - The encryption key is stored in AWS Secrets Manager with key ID tenant_{uuid}_encryption_key
        - A tenant record is created in the master registry with tier='starter', db_type='sqlite'
        - An API key is generated with format lp_starter_{tenant_prefix}_{random_suffix}
        - The API key hash (SHA-256) is stored in the tenant registry
        - Database schema migrations are applied to the new SQLite database
        - The entire process completes within 30 seconds
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I complete the signup form with payment confirmation for Enterprise tier</given>
      <when>The signup service provisions a new tenant</when>
      <then>
        - A dedicated PostgreSQL schema is created with name tenant_{uuid}
        - A dedicated PostgreSQL role is created with access limited to that schema only
        - The schema password is stored in AWS Secrets Manager with key ID tenant_{uuid}_db_credentials
        - pgvector extension is enabled in the tenant schema
        - The tenant record in master registry includes encrypted connection string
        - An API key is generated with format lp_enterprise_{tenant_prefix}_{random_suffix}
        - Database schema migrations are applied to the new PostgreSQL schema
        - The entire process completes within 30 seconds
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>Database provisioning fails mid-operation (e.g., disk full, permission error)</given>
      <when>The Tenant Factory encounters an error</when>
      <then>
        - All partial changes are rolled back (delete incomplete schema/file)
        - The tenant record is marked with status='provisioning_failed'
        - Operations team receives alert with full error context (tenant_id, error message, stack trace)
        - The signup request returns 500 error with message "Tenant provisioning failed. Support has been notified."
        - A retry job is queued for manual review and re-execution
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>A tenant is successfully provisioned</given>
      <when>I receive my API key and attempt my first API call</when>
      <then>
        - The API key is validated against the stored SHA-256 hash
        - The tenant_id is extracted from the API key prefix
        - Tenant context middleware injects the tenant database connection into the request
        - My API request is routed exclusively to my isolated database
        - No code path exists that could access another tenant's data
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TENANT-02" priority="must-have">
  <narrative>
    As a Desktop Agent making an API request
    I want the platform to automatically route my request to the correct tenant database
    So that alignment insights are stored in the proper isolated data store
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I submit an alignment insight with a valid API key in the X-API-Key header</given>
      <when>The request reaches the /v1/insights endpoint</when>
      <then>
        - Tenant resolution middleware extracts the API key from the X-API-Key header
        - The API key hash is validated against the tenant registry
        - The tenant_id is decoded from the API key prefix (e.g., lp_starter_abc123 → tenant_id lookup)
        - Tenant context is injected into request.state.tenant_id
        - Database session factory creates a connection to the tenant's isolated database
        - The insight is inserted into the alignment_insights table in the tenant database
        - No cross-tenant access is possible at any point in the request lifecycle
        - Response returns 201 Created with insight_id and alignment_score
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I submit a request with an invalid API key (wrong hash)</given>
      <when>Tenant resolution middleware validates the API key</when>
      <then>
        - The middleware returns 401 Unauthorized immediately
        - Response body: {"error": "invalid_api_key", "message": "Authentication failed"}
        - The request does NOT proceed to database routing
        - Failed authentication is logged with IP address and attempted API key prefix
        - No information is revealed about whether the tenant exists
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I submit a request with a malformed API key (invalid prefix structure)</given>
      <when>Tenant resolution middleware parses the API key</when>
      <then>
        - The middleware returns 400 Bad Request
        - Response body: {"error": "malformed_api_key", "message": "API key format invalid"}
        - The malformed attempt is logged for security monitoring
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I submit a request for tenant A using tenant B's API key</given>
      <when>Tenant resolution middleware validates the request</when>
      <then>
        - The middleware correctly extracts tenant B's tenant_id from the API key
        - The request is routed to tenant B's isolated database
        - Tenant A's data is architecturally inaccessible from this request context
        - There is no code path that allows specifying a different tenant_id in the request payload
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TENANT-03" priority="should-have">
  <narrative>
    As an Enterprise customer who started on the Starter tier
    I want to upgrade from SQLite to PostgreSQL seamlessly
    So that I can scale to larger document volumes without data loss
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am on Starter tier with a SQLite database containing 500 documents and 10,000 embeddings</given>
      <when>I upgrade to Enterprise tier via the billing portal</when>
      <then>
        - A new PostgreSQL schema is provisioned following the Enterprise provisioning flow
        - A background migration job is started to transfer data from SQLite to PostgreSQL
        - The migration job exports all tables from SQLite: company_profile, vector_definitions, alignment_insights, feedback_loop
        - Data is imported into the new PostgreSQL schema with schema validation
        - Vector embeddings are validated: all VECTOR(768) fields maintain exact values (no precision loss)
        - The migration job tracks progress: {total_rows: 10500, migrated_rows: 0, status: 'in_progress'}
        - During migration, the SQLite database remains in read-only mode (writes queued)
        - Once migration completes, the tenant registry is updated: db_type='postgresql', db_connection_string=encrypted_value
        - API requests are automatically routed to the new PostgreSQL schema
        - Queued writes are replayed against PostgreSQL
        - The SQLite file is archived for 30 days, then deleted
        - Total migration downtime is less than 5 minutes for 99% of cases
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>Migration fails mid-operation (e.g., data validation error, PostgreSQL schema corruption)</given>
      <when>The migration job encounters an error</when>
      <then>
        - The migration is rolled back: PostgreSQL schema is dropped
        - The tenant remains on SQLite with db_type='sqlite' unchanged
        - Operations team receives alert with migration failure details
        - Customer receives email: "Upgrade failed. Your data is safe on Starter tier. Support will contact you."
        - The tenant record is flagged: migration_failed=true, requires manual review
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I want to verify data integrity after migration</given>
      <when>Migration completes successfully</when>
      <then>
        - A data integrity report is generated comparing SQLite and PostgreSQL row counts
        - All embedding vectors are checksummed (SHA-256 of vector bytes)
        - Checksums match between SQLite and PostgreSQL for 100% of embeddings
        - The report is stored in the tenant database: migration_audit table
        - Customer receives success email with integrity report link
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TENANT-04" priority="must-have">
  <narrative>
    As a system administrator performing a security audit
    I want to verify that database isolation is intact across all tenants
    So that I can provide compliance evidence to customers and auditors
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I have admin access to the platform infrastructure</given>
      <when>I run the tenant isolation audit script</when>
      <then>
        - The script connects to the master tenant registry database
        - For each tenant with db_type='postgresql':
          - Verify dedicated PostgreSQL schema exists: tenant_{uuid}
          - Verify dedicated PostgreSQL role exists with name tenant_{uuid}_role
          - Query pg_roles to confirm role has access ONLY to that schema
          - Attempt cross-tenant query: SELECT FROM tenant_{other_uuid}.documents
          - Confirm query fails with "permission denied for schema" error
        - For each tenant with db_type='sqlite':
          - Verify SQLite file exists at {SQLITE_DATA_DIR}/tenant_{uuid}.db
          - Verify file permissions are 600 (owner read/write only)
          - Verify file is encrypted (attempt unencrypted read fails)
          - Verify encryption key exists in secrets manager
        - The audit script generates a report:
          - Total tenants audited: 150
          - PostgreSQL tenants: 50 (isolation verified: 50, violations: 0)
          - SQLite tenants: 100 (isolation verified: 100, violations: 0)
          - Cross-tenant access attempts: 150 (all denied)
        - Report is timestamped and stored in audit_logs table
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>The audit script detects an isolation violation (hypothetical bug scenario)</given>
      <when>A tenant role has access to multiple schemas</when>
      <then>
        - The audit script immediately logs CRITICAL alert
        - Operations team receives PagerDuty alert with tenant_id and violation details
        - The affected tenant's API access is suspended (rate limit set to 0)
        - Root cause investigation is initiated
        - Customer is NOT notified until investigation completes (avoid panic)
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I need to demonstrate compliance to a SOC 2 auditor</given>
      <when>I provide audit logs and isolation test results</when>
      <then>
        - Audit logs show monthly automated isolation verification
        - All 12 monthly audits in the past year show zero violations
        - Isolation test results include code evidence:
          - Middleware enforces tenant context injection
          - Database session factory uses tenant-specific connection strings
          - No code path allows tenant_id override from user input
        - The auditor can independently verify by reviewing:
          - PostgreSQL role permissions (pg_roles table)
          - SQLite file system permissions (ls -la output)
          - API endpoint code (tenant context middleware)
      </then>
    </criterion>
  </acceptance_criteria>
</story>

</user_stories>

<requirements>

<requirement id="REQ-TENANT-01" story_ref="US-TENANT-01" priority="must">
  <description>Each tenant MUST have a dedicated isolated database: SQLite file for SMB/Starter tier, PostgreSQL schema for Enterprise tier</description>
  <rationale>Architectural constraint that eliminates the possibility of cross-tenant data access. Physical separation at the database level provides mathematical certainty of isolation, unlike row-level filtering which depends on application logic correctness.</rationale>
  <validation>
    - Verify new Starter tenant creates SQLite file at {SQLITE_DATA_DIR}/tenant_{uuid}.db
    - Verify new Enterprise tenant creates PostgreSQL schema named tenant_{uuid}
    - Verify no shared tables contain customer data (only tenant registry metadata)
  </validation>
</requirement>

<requirement id="REQ-TENANT-02" story_ref="US-TENANT-02" priority="must">
  <description>Cross-tenant queries MUST be architecturally impossible due to database-level access controls</description>
  <rationale>Row-level security (tenant_id filtering) is insufficient for compliance. Database architecture must prevent cross-tenant access even if application code has bugs. PostgreSQL roles with schema-only access and SQLite file permissions enforce this at the infrastructure level.</rationale>
  <validation>
    - Attempt cross-tenant query using tenant A's PostgreSQL role against tenant B's schema
    - Verify query fails with "permission denied for schema" error
    - Attempt to open tenant A's SQLite file using tenant B's encryption key
    - Verify decryption fails
  </validation>
</requirement>

<requirement id="REQ-TENANT-03" story_ref="US-TENANT-01" priority="must">
  <description>Tenant Factory MUST provision new databases on signup within 30 seconds, including schema migrations and encryption setup</description>
  <rationale>Customer onboarding experience requires immediate access. Synchronous provisioning during signup prevents "waiting for activation" delays. 30-second SLA balances thoroughness (migrations, encryption) with user experience.</rationale>
  <validation>
    - Measure provisioning time from signup POST request to first successful API call
    - Assert p95 provisioning time is under 30 seconds
    - Test provisioning under load (10 simultaneous signups)
  </validation>
</requirement>

<requirement id="REQ-TENANT-04" story_ref="US-TENANT-01" priority="must">
  <description>SQLite databases MUST use sqlcipher encryption at rest with AES-256, encryption keys stored in AWS Secrets Manager</description>
  <rationale>Data at rest encryption is non-negotiable for enterprise customers. Sqlcipher provides transparent encryption for SQLite without application-level changes. Secrets Manager ensures encryption keys are never stored alongside encrypted data.</rationale>
  <validation>
    - Create test tenant, insert sensitive data
    - Attempt to read SQLite file without decryption key
    - Verify raw file bytes do not contain plaintext data
    - Retrieve encryption key from Secrets Manager, decrypt file
    - Verify data is readable with correct key
  </validation>
</requirement>

<requirement id="REQ-TENANT-05" story_ref="US-TENANT-01" priority="must">
  <description>PostgreSQL schemas MUST have dedicated roles with schema-only access (no access to other tenant schemas or master database)</description>
  <rationale>PostgreSQL's role-based access control provides database-level isolation enforcement. Each tenant role can only connect to its own schema, preventing lateral movement even if credentials are compromised.</rationale>
  <validation>
    - Create test Enterprise tenant, extract database credentials
    - Connect using tenant role credentials
    - Attempt to query another tenant's schema: SELECT FROM tenant_{other_uuid}.documents
    - Verify query fails with "permission denied"
    - Attempt to query master registry: SELECT FROM tenants
    - Verify query fails with "permission denied"
  </validation>
</requirement>

<requirement id="REQ-TENANT-06" story_ref="US-TENANT-02" priority="must">
  <description>API keys MUST encode tier and tenant_id prefix for O(1) resolution without database lookup (format: lp_{tier}_{tenant_prefix}_{random_suffix})</description>
  <rationale>Every API request needs tenant routing, making tenant resolution a hot path. Encoding tenant_id in the API key eliminates database lookup overhead (200M requests/month × 10ms = 33 hours saved daily). Prefix structure: lp (Leapable), tier (starter/enterprise), 8-char tenant prefix (first 8 of tenant UUID), 16-char random suffix.</rationale>
  <validation>
    - Generate API key for test tenant with tenant_id=550e8400-e29b-41d4-a716-446655440000
    - Verify format: lp_starter_550e8400_{random_16_chars}
    - Parse API key, extract tenant_prefix=550e8400
    - Lookup tenant in registry using tenant_id LIKE '550e8400%'
    - Verify O(1) index lookup using prefix match
  </validation>
</requirement>

<requirement id="REQ-TENANT-07" story_ref="US-TENANT-04" priority="must">
  <description>Tenant metadata registry MUST NOT contain customer data (only tenant_id, name, tier, db_type, encrypted connection string, created_at)</description>
  <rationale>The master tenant registry is the only shared database. Strict schema enforcement prevents accidental storage of customer documents, embeddings, or PII. This allows the registry to be queried for operations (billing, provisioning) without exposing customer data.</rationale>
  <validation>
    - Review tenant registry schema: assert no TEXT/JSONB columns for document content
    - Review all INSERT statements into tenants table
    - Verify no customer data parameters are passed
    - Perform full table scan of production tenant registry
    - Verify no rows contain document text, embeddings, or PII
  </validation>
</requirement>

<requirement id="REQ-TENANT-08" story_ref="US-TENANT-01" priority="must">
  <description>Database encryption keys MUST be stored in AWS Secrets Manager (or equivalent), never in code, config files, or environment variables</description>
  <rationale>Encryption keys stored alongside encrypted data provide no security. Secrets Manager provides: key rotation, access auditing, separation of concerns (encryption keys managed separately from application). Environment variables are insufficient as they can leak via process listings, error logs, or container orchestration metadata.</rationale>
  <validation>
    - Grep codebase for encryption keys: grep -r "aes_key" src/
    - Verify zero matches in code files
    - Inspect Docker images, verify no encryption keys in ENV directives
    - Review application startup logs, verify encryption keys are retrieved from Secrets Manager
    - Attempt to start application without Secrets Manager access, verify failure
  </validation>
</requirement>

<requirement id="REQ-TENANT-09" story_ref="US-TENANT-01" priority="must">
  <description>Tenant database connection strings MUST be encrypted at rest in the tenant registry using AES-256</description>
  <rationale>PostgreSQL connection strings contain passwords. Storing them in plaintext in the registry database exposes credentials if the registry is compromised. Encrypting connection strings with a separate key (stored in Secrets Manager) provides defense in depth.</rationale>
  <validation>
    - Insert test tenant with PostgreSQL connection string: postgresql://user:password@host/db
    - Query tenant registry raw: SELECT db_connection_string FROM tenants WHERE tenant_id=...
    - Verify returned value is encrypted (not plaintext)
    - Decrypt using master encryption key from Secrets Manager
    - Verify decrypted value matches original connection string
  </validation>
</requirement>

<requirement id="REQ-TENANT-10" story_ref="US-TENANT-04" priority="must">
  <description>System MUST support organizational hierarchy: Tenant → SubTenant → OrgUnit for multi-department enterprises</description>
  <rationale>Large enterprises have multiple business units sharing a single tenant contract. SubTenants allow division-level isolation (e.g., Engineering vs Sales) within a parent tenant. OrgUnits enable team-level configuration (e.g., autonomy radius per department) while sharing the parent tenant's North Star.</rationale>
  <validation>
    - Create parent tenant: Acme Corp (Enterprise tier)
    - Create SubTenant: Acme Engineering (inherits parent tenant DB)
    - Create OrgUnit: Acme Eng - Backend Team (autonomy_radius=0.2)
    - Verify alignment insights for Backend Team store orgunit_id
    - Verify dashboard filters alignment by OrgUnit
    - Verify SubTenant can override North Star while sharing tenant database
  </validation>
</requirement>

</requirements>

<edge_cases>

<edge_case id="EC-TENANT-01" req_ref="REQ-TENANT-03">
  <scenario>Simultaneous tenant provisioning requests (race condition): Two signups occur within 100ms, both attempting to create schema tenant_abc123</scenario>
  <expected_behavior>
    - PostgreSQL CREATE SCHEMA is atomic and will fail for the second request with "schema already exists" error
    - The first request succeeds, returns 201 Created
    - The second request detects conflict, regenerates tenant_id, retries provisioning
    - Both tenants are successfully created with unique tenant_ids within 35 seconds
    - No partial schemas or database corruption occurs
  </expected_behavior>
  <mitigation>
    - Use database-level uniqueness constraint on schema names
    - Tenant Factory implements retry logic with exponential backoff (100ms, 200ms, 400ms)
    - Maximum 3 retry attempts before marking provisioning_failed
  </mitigation>
</edge_case>

<edge_case id="EC-TENANT-02" req_ref="REQ-TENANT-03">
  <scenario>Database disk space exhaustion during provisioning: PostgreSQL server has 100MB free, new schema creation requires 150MB (large initial migration)</scenario>
  <expected_behavior>
    - PostgreSQL CREATE SCHEMA succeeds (schema is empty initially, consumes minimal space)
    - Alembic migration script starts applying schema migrations
    - Migration fails mid-operation with "disk full" error
    - Transaction is rolled back, schema is dropped
    - Tenant record is marked: status='provisioning_failed', error='disk_full'
    - Operations team receives CRITICAL alert: "Database server disk full"
    - Signup request returns 503 Service Unavailable with message "Provisioning temporarily unavailable"
    - Customer receives email: "Signup delayed due to capacity. We'll notify you when ready."
  </expected_behavior>
  <mitigation>
    - Monitor disk space, alert at 80% capacity threshold
    - Pre-provision disk space expansion when approaching limits
    - Implement retry queue for failed provisioning jobs
  </mitigation>
</edge_case>

<edge_case id="EC-TENANT-03" req_ref="REQ-TENANT-06">
  <scenario>Malformed API key with invalid tenant_id prefix: API key format is lp_starter_INVALID_{suffix}, prefix does not match any tenant UUID</scenario>
  <expected_behavior>
    - Tenant resolution middleware parses API key: extracts prefix="INVALID"
    - Database lookup: SELECT * FROM tenants WHERE tenant_id LIKE 'INVALID%'
    - Query returns zero rows
    - Middleware returns 401 Unauthorized (not 404 Not Found to avoid tenant enumeration)
    - Response body: {"error": "invalid_api_key", "message": "Authentication failed"}
    - Failed authentication is logged with attempted prefix (INVALID) and source IP
    - No information is leaked about valid tenant prefixes
  </expected_behavior>
  <mitigation>
    - API key generation validates tenant_id exists before creating key
    - Tenant deletion marks API keys as revoked rather than deleting them (prevents reuse)
  </mitigation>
</edge_case>

<edge_case id="EC-TENANT-04" req_ref="REQ-TENANT-03">
  <scenario>Tenant downgrade from Enterprise (PostgreSQL) to Starter (SQLite): Customer downgrades to save costs, but data size exceeds SQLite practical limits (10GB database)</scenario>
  <expected_behavior>
    - Downgrade request checks current PostgreSQL database size
    - If size exceeds 5GB threshold, downgrade is rejected
    - Response: 400 Bad Request, "Database too large for Starter tier. Please reduce data to under 5GB or remain on Enterprise."
    - Customer is shown data usage breakdown:
      - Documents: 8GB (12,000 documents)
      - Embeddings: 1.5GB (500,000 vectors)
      - Insights: 0.5GB (2M insights)
    - Customer can delete old documents, then retry downgrade
    - If size is under 5GB, migration proceeds similar to upgrade flow (but PostgreSQL → SQLite)
  </expected_behavior>
  <mitigation>
    - Document size limits for Starter tier clearly communicated at signup
    - Proactive alerts when Starter tier approaches 80% capacity
    - Recommend upgrade to Enterprise before hitting limits
  </mitigation>
</edge_case>

<edge_case id="EC-TENANT-05" req_ref="REQ-TENANT-04">
  <scenario>Encryption key rotation failure: AWS Secrets Manager is unreachable during scheduled key rotation for tenant_abc123's SQLite encryption key</scenario>
  <expected_behavior>
    - Key rotation job attempts to retrieve new key from Secrets Manager
    - Request times out after 30 seconds (AWS SDK default)
    - Rotation job logs error: "Secrets Manager unreachable, retrying in 5 minutes"
    - Tenant continues using existing encryption key (no disruption to service)
    - Rotation job retries every 5 minutes for 24 hours
    - If Secrets Manager remains unreachable for 24 hours, operations team receives alert
    - Tenant database access continues normally (old key still valid)
    - Manual intervention triggers key rotation once Secrets Manager is restored
  </expected_behavior>
  <mitigation>
    - Key rotation is graceful: old keys remain valid for 7 days after rotation
    - Multiple retries prevent transient failures from blocking rotation
    - Operations runbook documents manual key rotation procedure
  </mitigation>
</edge_case>

<edge_case id="EC-TENANT-06" req_ref="REQ-TENANT-02">
  <scenario>API request includes manipulated tenant_id in JSON payload attempting to bypass tenant isolation: {"tenant_id": "other_tenant_uuid", "document": "malicious"}</scenario>
  <expected_behavior>
    - API endpoint receives request with X-API-Key header (valid for tenant A)
    - Tenant resolution middleware extracts tenant_id from API key (tenant A)
    - Tenant context is injected: request.state.tenant_id = tenant_A_uuid
    - API handler parses JSON payload, sees tenant_id: "other_tenant_uuid"
    - Pydantic schema validation IGNORES tenant_id from payload (not a valid schema field)
    - Database query uses request.state.tenant_id (tenant A), NOT payload value
    - Document is inserted into tenant A's database (correct behavior)
    - Attacker's attempt to write to tenant B fails silently (no error, but no effect)
    - Security audit logs request with "tenant_id_override_attempted" warning
  </expected_behavior>
  <mitigation>
    - Pydantic schemas NEVER accept tenant_id as a request field
    - All database queries use request.state.tenant_id (set by middleware)
    - Code review enforces: no f-string SQL with user-provided tenant_id
  </mitigation>
</edge_case>

<edge_case id="EC-TENANT-07" req_ref="REQ-TENANT-09">
  <scenario>Tenant registry database backup is compromised: Attacker gains read access to tenant registry backup files containing encrypted connection strings</scenario>
  <expected_behavior>
    - Attacker downloads tenant registry backup file
    - Backup contains encrypted connection strings (AES-256 ciphertext)
    - Decryption key is NOT in the backup (stored separately in Secrets Manager)
    - Attacker cannot decrypt connection strings without access to Secrets Manager
    - Even if attacker bruteforces AES-256 (computationally infeasible), they get connection strings but still need:
      - Network access to PostgreSQL servers (firewalled)
      - Tenant role passwords (rotated every 90 days)
    - Defense in depth: multiple layers prevent data access
  </expected_behavior>
  <mitigation>
    - Encrypt backups with separate encryption key
    - Secrets Manager access requires MFA for human access
    - Secrets Manager access logs monitored for anomalies
    - Database firewall restricts connections to known application IPs
  </mitigation>
</edge_case>

</edge_cases>

<error_states>

<error id="ERR-TENANT-01" http_code="401">
  <condition>API key is invalid (hash does not match any tenant in registry)</condition>
  <message>{"error": "invalid_api_key", "message": "Authentication failed"}</message>
  <recovery>
    - Return 401 Unauthorized immediately (do not proceed to database routing)
    - Log failed authentication with IP address and attempted API key prefix (first 8 chars only)
    - Do NOT reveal whether the tenant exists (prevent tenant enumeration)
    - Client should check API key for typos, request new key from admin if lost
  </recovery>
  <logging>
    level: WARN
    message: "Authentication failed: invalid API key"
    context: {ip: "192.168.1.1", api_key_prefix: "lp_start", attempted_endpoint: "/v1/insights"}
  </logging>
</error>

<error id="ERR-TENANT-02" http_code="500">
  <condition>Database provisioning fails during tenant creation (disk full, permissions, network timeout)</condition>
  <message>{"error": "provisioning_failed", "message": "Tenant provisioning failed. Support has been notified.", "correlation_id": "uuid"}</message>
  <recovery>
    - Rollback all partial changes:
      - Drop incomplete PostgreSQL schema (if created)
      - Delete incomplete SQLite file (if created)
      - Delete tenant record from registry (if created)
    - Mark provisioning attempt in audit log: {tenant_id, status: 'failed', error: error_message, timestamp}
    - Send CRITICAL alert to operations team with full error context
    - Queue retry job for manual review (do not auto-retry to prevent infinite loops)
    - Return 500 to signup request with correlation_id for support tracking
    - Send email to customer: "Signup delayed. Support will contact you within 1 hour. Reference: {correlation_id}"
  </recovery>
  <logging>
    level: ERROR
    message: "Tenant provisioning failed"
    context: {tenant_id: "uuid", tier: "enterprise", error: "disk full", stack_trace: "..."}
  </logging>
</error>

<error id="ERR-TENANT-03" http_code="503">
  <condition>Connection pool exhausted for a high-traffic tenant (all 20 connections in use, request waiting for available connection)</condition>
  <message>{"error": "service_unavailable", "message": "Service temporarily unavailable. Please retry in 5 seconds.", "retry_after": 5}</message>
  <recovery>
    - Connection pool manager attempts to acquire connection
    - All 20 connections in pool are active (in-use)
    - Wait up to 2 seconds for a connection to become available
    - If no connection available after 2 seconds, return 503 Service Unavailable
    - Include Retry-After: 5 header
    - Log connection pool exhaustion: {tenant_id, pool_size: 20, wait_time: 2000ms}
    - Alert if connection pool exhaustion occurs more than 10 times in 5 minutes (indicates need to scale)
    - Client should implement exponential backoff retry (5s, 10s, 20s)
  </recovery>
  <logging>
    level: WARN
    message: "Connection pool exhausted"
    context: {tenant_id: "uuid", pool_size: 20, active_connections: 20, wait_time_ms: 2000}
  </logging>
</error>

<error id="ERR-TENANT-04" http_code="400">
  <condition>Malformed API key format (does not match lp_{tier}_{prefix}_{suffix} pattern)</condition>
  <message>{"error": "malformed_api_key", "message": "API key format invalid. Expected: lp_{tier}_{prefix}_{suffix}"}</message>
  <recovery>
    - Tenant resolution middleware validates API key format using regex: ^lp_(starter|enterprise)_[a-f0-9]{8}_[a-f0-9]{16}$
    - If regex fails, return 400 Bad Request immediately
    - Log malformed API key attempt: {ip, malformed_key_prefix, attempted_endpoint}
    - Client should verify API key format, request new key if corrupted
  </recovery>
  <logging>
    level: WARN
    message: "Malformed API key"
    context: {ip: "192.168.1.1", api_key_sample: "lp_INVALID_...", attempted_endpoint: "/v1/insights"}
  </logging>
</error>

<error id="ERR-TENANT-05" http_code="500">
  <condition>Tenant database encryption key is missing from Secrets Manager (deleted, rotated incorrectly, or Secrets Manager unreachable)</condition>
  <message>{"error": "encryption_key_unavailable", "message": "Database temporarily unavailable. Support has been notified.", "correlation_id": "uuid"}</message>
  <recovery>
    - Application attempts to retrieve encryption key from Secrets Manager
    - Secrets Manager returns 404 Not Found or times out
    - Application logs CRITICAL error: "Encryption key unavailable for tenant"
    - Return 500 to client with correlation_id
    - Send PagerDuty alert to operations team: "Encryption key missing for tenant {tenant_id}"
    - Operations team checks Secrets Manager:
      - If key was accidentally deleted, restore from Secrets Manager version history
      - If Secrets Manager is down, verify connectivity and retry
      - If key rotation failed, manually complete rotation
    - Once key is restored, application resumes normal operation
  </recovery>
  <logging>
    level: CRITICAL
    message: "Tenant database encryption key unavailable"
    context: {tenant_id: "uuid", secrets_manager_key_id: "tenant_uuid_encryption_key", error: "Key not found"}
  </logging>
</error>

<error id="ERR-TENANT-06" http_code="409">
  <condition>Tenant downgrade from Enterprise to Starter rejected due to database size exceeding 5GB limit</condition>
  <message>{"error": "downgrade_rejected", "message": "Database size (8.2GB) exceeds Starter tier limit (5GB). Please reduce data size or remain on Enterprise tier.", "current_size_gb": 8.2, "limit_gb": 5.0}</message>
  <recovery>
    - Downgrade API checks current database size: SELECT pg_database_size('tenant_uuid_db')
    - If size exceeds 5GB (Starter tier limit), reject downgrade with 409 Conflict
    - Return detailed breakdown of data usage:
      - documents_size_gb: 6.5
      - embeddings_size_gb: 1.2
      - insights_size_gb: 0.5
    - Customer must delete old documents to reduce size below 5GB
    - Customer can retry downgrade after deletion
    - Provide link to data cleanup guide
  </recovery>
  <logging>
    level: INFO
    message: "Tenant downgrade rejected due to database size"
    context: {tenant_id: "uuid", current_size_gb: 8.2, limit_gb: 5.0}
  </logging>
</error>

</error_states>

<test_plan>

<test_case id="TC-TENANT-01" type="integration" req_ref="REQ-TENANT-01, REQ-TENANT-04">
  <description>Verify SQLite tenant provisioning creates isolated, encrypted database file with correct schema</description>
  <steps>
    1. Call TenantFactory.provision_tenant(tier='starter', tenant_name='Acme Corp')
    2. Verify SQLite file created at {SQLITE_DATA_DIR}/tenant_{uuid}.db
    3. Verify file permissions are 600 (owner read/write only)
    4. Attempt to open SQLite file without encryption key: sqlite3 tenant_{uuid}.db ".tables"
    5. Verify command fails (file is encrypted)
    6. Retrieve encryption key from Secrets Manager: get_secret(tenant_{uuid}_encryption_key)
    7. Open SQLite file with encryption key: sqlcipher tenant_{uuid}.db
    8. Verify schema tables exist: company_profile, vector_definitions, alignment_insights, feedback_loop
    9. Verify pgvector equivalent (sqlite-vec) is enabled: SELECT load_extension('vec0')
    10. Verify tenant record in registry: SELECT * FROM tenants WHERE tenant_id = 'uuid'
    11. Verify tenant record contains: tier='starter', db_type='sqlite', status='active'
  </steps>
  <expected>All verification steps pass, SQLite file is isolated and encrypted with correct schema</expected>
  <teardown>Delete test tenant: DROP tenant record, DELETE SQLite file, DELETE encryption key from Secrets Manager</teardown>
</test_case>

<test_case id="TC-TENANT-02" type="integration" req_ref="REQ-TENANT-01, REQ-TENANT-05">
  <description>Verify PostgreSQL tenant provisioning creates isolated schema with role-based access control</description>
  <steps>
    1. Call TenantFactory.provision_tenant(tier='enterprise', tenant_name='BigCorp Inc')
    2. Verify PostgreSQL schema created: SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'tenant_{uuid}'
    3. Verify dedicated role created: SELECT rolname FROM pg_roles WHERE rolname = 'tenant_{uuid}_role'
    4. Verify role has access ONLY to that schema:
       - Connect using role credentials: psql -U tenant_{uuid}_role -d postgres
       - Query own schema: SELECT * FROM tenant_{uuid}.company_profile (should succeed)
       - Attempt cross-tenant query: SELECT * FROM tenant_{other_uuid}.documents (should fail)
       - Attempt master registry query: SELECT * FROM tenants (should fail)
    5. Verify pgvector extension enabled in tenant schema: SELECT extname FROM pg_extension WHERE extname = 'vector'
    6. Verify tenant record in registry contains encrypted connection string
    7. Decrypt connection string, verify format: postgresql://tenant_{uuid}_role:password@host/postgres?options=-c%20search_path%3Dtenant_{uuid}
  </steps>
  <expected>All verifications pass, schema is isolated with role-based access control enforced at database level</expected>
  <teardown>Drop schema: DROP SCHEMA tenant_{uuid} CASCADE; Drop role: DROP ROLE tenant_{uuid}_role; Delete tenant record</teardown>
</test_case>

<test_case id="TC-TENANT-03" type="security" req_ref="REQ-TENANT-02">
  <description>Verify cross-tenant access is impossible at database level (not just application level)</description>
  <steps>
    1. Create two test tenants: tenant_A (Enterprise), tenant_B (Enterprise)
    2. Insert test data into tenant_A.documents: INSERT INTO tenant_A.company_profile (mission_statement) VALUES ('Tenant A mission')
    3. Insert test data into tenant_B.documents: INSERT INTO tenant_B.company_profile (mission_statement) VALUES ('Tenant B mission')
    4. Extract tenant_A database role credentials from Secrets Manager
    5. Attempt cross-tenant query using tenant_A credentials:
       - Connect: psql -U tenant_A_role -d postgres
       - Query tenant_B: SELECT mission_statement FROM tenant_B.company_profile
    6. Verify query fails with error: "permission denied for schema tenant_B"
    7. Verify no data leak: error message does NOT reveal whether tenant_B exists or data contents
    8. Attempt to escalate privileges: SET ROLE postgres; (should fail)
    9. Verify tenant_A can only query its own schema: SELECT mission_statement FROM tenant_A.company_profile (should succeed)
  </steps>
  <expected>Cross-tenant access blocked at database level, tenant_A credentials cannot access tenant_B data</expected>
  <cleanup>Drop both test tenants</cleanup>
</test_case>

<test_case id="TC-TENANT-04" type="performance" req_ref="REQ-TENANT-03">
  <description>Verify tenant provisioning completes within 30 seconds under normal load</description>
  <steps>
    1. Clear provisioning queue (no other provisioning jobs running)
    2. Start timer
    3. Call TenantFactory.provision_tenant(tier='enterprise', tenant_name='SpeedTest Corp')
    4. Wait for provisioning to complete (status='active')
    5. Stop timer
    6. Measure elapsed time
    7. Assert elapsed_time < 30 seconds
    8. Verify all provisioning steps completed:
       - Schema created
       - Role created
       - Migrations applied (all tables exist)
       - Encryption key stored in Secrets Manager
       - API key generated
       - Tenant record created in registry
  </steps>
  <expected>Provisioning completes in under 30 seconds with all steps successful</expected>
  <performance_target>p95 provisioning time under 30 seconds, p50 under 15 seconds</performance_target>
</test_case>

<test_case id="TC-TENANT-05" type="integration" req_ref="REQ-TENANT-06">
  <description>Verify API key format enables O(1) tenant resolution without database lookup</description>
  <steps>
    1. Create test tenant with tenant_id = 550e8400-e29b-41d4-a716-446655440000
    2. Generate API key: api_key = TenantFactory.generate_api_key(tenant_id, tier='starter')
    3. Verify API key format: assert api_key matches regex ^lp_starter_550e8400_[a-f0-9]{16}$
    4. Extract tenant_prefix from API key: prefix = api_key.split('_')[2] (should be '550e8400')
    5. Measure tenant lookup time:
       - Start timer
       - Query: SELECT * FROM tenants WHERE tenant_id LIKE '550e8400%'
       - Stop timer
    6. Assert lookup time < 5ms (O(1) due to tenant_id indexed lookup)
    7. Verify returned tenant_id matches: 550e8400-e29b-41d4-a716-446655440000
    8. Hash API key: hashed_key = hashlib.sha256(api_key.encode()).hexdigest()
    9. Verify hashed_key stored in tenant registry: SELECT api_key_hash FROM tenants WHERE tenant_id = '550e8400...'
    10. Verify raw API key is NOT stored anywhere in database
  </steps>
  <expected>API key format correct, tenant lookup O(1), hashed key stored securely</expected>
</test_case>

<test_case id="TC-TENANT-06" type="integration" req_ref="REQ-TENANT-03">
  <description>Verify tenant provisioning rollback on failure (database disk full scenario)</description>
  <steps>
    1. Simulate disk full scenario: Mock PostgreSQL CREATE TABLE to raise "disk full" error
    2. Attempt tenant provisioning: TenantFactory.provision_tenant(tier='enterprise', tenant_name='FailTest')
    3. Provisioning creates schema successfully
    4. Alembic migration attempts to create tables
    5. CREATE TABLE fails with "disk full" error
    6. Verify rollback occurs:
       - Schema is dropped: SELECT schema_name FROM information_schema.schemata WHERE schema_name = 'tenant_{uuid}' returns zero rows
       - Role is dropped: SELECT rolname FROM pg_roles WHERE rolname = 'tenant_{uuid}_role' returns zero rows
       - Tenant record is deleted: SELECT * FROM tenants WHERE tenant_id = 'uuid' returns zero rows
    7. Verify error logged: Check logs for "Tenant provisioning failed: disk full"
    8. Verify operations alert sent: Check PagerDuty for CRITICAL alert
    9. Verify API returns 500 error with correlation_id
  </steps>
  <expected>Provisioning failure triggers complete rollback, no partial tenant resources remain</expected>
</test_case>

<test_case id="TC-TENANT-07" type="e2e" story_ref="US-TENANT-02">
  <description>End-to-end test: API request routing from API key to correct tenant database</description>
  <steps>
    1. Create test tenant: tenant_A with API key lp_starter_abc12345_xyz
    2. Create test tenant: tenant_B with API key lp_starter_def67890_uvw
    3. Insert test data into tenant_A: company_profile.mission_statement = "Tenant A mission"
    4. Insert test data into tenant_B: company_profile.mission_statement = "Tenant B mission"
    5. Make API request to /v1/company/north-star using tenant_A API key:
       - curl -H "X-API-Key: lp_starter_abc12345_xyz" https://api.leapable.com/v1/company/north-star
    6. Verify response contains tenant_A data: {"mission_statement": "Tenant A mission"}
    7. Make API request to /v1/company/north-star using tenant_B API key:
       - curl -H "X-API-Key: lp_starter_def67890_uvw" https://api.leapable.com/v1/company/north-star
    8. Verify response contains tenant_B data: {"mission_statement": "Tenant B mission"}
    9. Verify tenant_A API key CANNOT access tenant_B data (no code path exists)
    10. Verify middleware logs show correct tenant routing: {request_id, tenant_id: tenant_A, endpoint: /v1/company/north-star}
  </steps>
  <expected>API requests correctly routed to isolated tenant databases based on API key</expected>
</test_case>

<test_case id="TC-TENANT-08" type="security" story_ref="US-TENANT-04">
  <description>Security audit: Verify isolation integrity across all tenants</description>
  <steps>
    1. Create 10 test tenants: 5 Enterprise (PostgreSQL), 5 Starter (SQLite)
    2. Run tenant isolation audit script: python scripts/audit_tenant_isolation.py
    3. Script performs for each tenant:
       - PostgreSQL: Verify schema exists, role exists, role has schema-only access
       - PostgreSQL: Attempt cross-tenant query, verify failure
       - SQLite: Verify file exists, file encrypted, correct permissions (600)
       - SQLite: Attempt unencrypted read, verify failure
    4. Audit script generates report:
       - Total tenants: 10
       - Isolation verified: 10
       - Violations detected: 0
       - Cross-tenant access attempts: 10 (all denied)
    5. Verify audit report stored in audit_logs table with timestamp
    6. Verify no CRITICAL alerts generated (indicates isolation intact)
  </steps>
  <expected>Audit confirms 100% isolation integrity, zero violations detected</expected>
</test_case>

<test_case id="TC-TENANT-09" type="integration" story_ref="US-TENANT-03">
  <description>Verify tenant tier upgrade from SQLite to PostgreSQL with data migration</description>
  <steps>
    1. Create Starter tier tenant with SQLite database
    2. Insert test data:
       - company_profile: mission_statement, vision_statement, 3 core values
       - vector_definitions: 100 document chunks with embeddings (768 dimensions each)
       - alignment_insights: 50 alignment records
    3. Trigger upgrade to Enterprise tier: TenantFactory.upgrade_tenant(tenant_id, new_tier='enterprise')
    4. Verify upgrade process:
       - New PostgreSQL schema created: tenant_{uuid}
       - Migration job started: {status: 'in_progress', total_rows: 154}
       - SQLite database switched to read-only mode
       - Data exported from SQLite tables
       - Data imported into PostgreSQL tables
       - Embeddings validated: all 100 vectors have 768 dimensions, L2 norm = 1.0
       - Tenant registry updated: db_type='postgresql', db_connection_string=encrypted
       - SQLite file archived: moved to {SQLITE_ARCHIVE_DIR}/tenant_{uuid}_archived.db
    5. Verify data integrity:
       - Row counts match: company_profile (1), vector_definitions (100), alignment_insights (50)
       - Embeddings match: SELECT embedding FROM vector_definitions LIMIT 1 (compare SQLite vs PostgreSQL)
       - All vectors are VECTOR(768) type in PostgreSQL
    6. Verify API requests route to PostgreSQL after upgrade:
       - Make API call with tenant API key
       - Verify database query targets PostgreSQL schema
    7. Verify migration audit record created: {tenant_id, migration_type: 'sqlite_to_postgresql', status: 'success', timestamp}
  </steps>
  <expected>Upgrade completes successfully with zero data loss, all embeddings validated</expected>
  <cleanup>Drop PostgreSQL schema, delete archived SQLite file, delete tenant record</cleanup>
</test_case>

<test_case id="TC-TENANT-10" type="load" req_ref="REQ-TENANT-03">
  <description>Load test: Verify simultaneous tenant provisioning (10 concurrent signups)</description>
  <steps>
    1. Prepare 10 concurrent provisioning requests
    2. Start all 10 requests simultaneously: asyncio.gather(*[provision_tenant(tier='enterprise') for _ in range(10)])
    3. Monitor provisioning progress:
       - Check for race conditions (duplicate schema names)
       - Check for database connection pool exhaustion
       - Check for deadlocks or transaction conflicts
    4. Verify all 10 tenants provisioned successfully:
       - 10 unique schemas created: tenant_{uuid_1}, ..., tenant_{uuid_10}
       - 10 unique roles created
       - 10 tenant records in registry (all status='active')
    5. Measure provisioning time for each tenant:
       - Assert p95 < 35 seconds (allows for contention under load)
       - Assert p50 < 20 seconds
    6. Verify no partial provisioning: SELECT * FROM tenants WHERE status='provisioning_failed' returns zero rows
    7. Verify no shared resources (all tenants have unique schemas, roles, encryption keys)
  </steps>
  <expected>All 10 tenants provisioned successfully with no race conditions or conflicts</expected>
  <performance_target>p95 < 35s under 10 concurrent provisioning, zero failures</performance_target>
</test_case>

</test_plan>

<integration_points>

<integration id="INT-TENANT-01">
  <component>Authentication Middleware</component>
  <description>Tenant resolution middleware depends on Tenant Factory for API key validation and tenant context injection</description>
  <contract>
    - Input: X-API-Key header (format: lp_{tier}_{prefix}_{suffix})
    - Output: request.state.tenant_id (UUID), request.state.tenant_tier (starter|enterprise)
    - Error: 401 if API key invalid, 400 if malformed
  </contract>
  <related_spec>SPEC-AUTH</related_spec>
</integration>

<integration id="INT-TENANT-02">
  <component>Database Session Factory</component>
  <description>Database connection pooling depends on tenant context to route queries to correct isolated database</description>
  <contract>
    - Input: tenant_id (from request.state.tenant_id)
    - Output: SQLAlchemy AsyncSession connected to tenant database (SQLite file or PostgreSQL schema)
    - Error: 500 if tenant database unreachable, 503 if connection pool exhausted
  </contract>
  <related_spec>SPEC-AUTH, SPEC-EMBED</related_spec>
</integration>

<integration id="INT-TENANT-03">
  <component>Embedding Generation Service</component>
  <description>Embeddings must be stored in tenant-isolated database, never in shared vector store</description>
  <contract>
    - Constraint: All INSERT statements to vector_definitions table MUST use tenant-scoped database session
    - Validation: No code path allows cross-tenant embedding storage
  </contract>
  <related_spec>SPEC-EMBED</related_spec>
</integration>

<integration id="INT-TENANT-04">
  <component>Secrets Manager (AWS Secrets Manager)</component>
  <description>Tenant Factory depends on Secrets Manager for encryption key storage and retrieval</description>
  <contract>
    - Store: put_secret(key_id=tenant_{uuid}_encryption_key, value=aes_256_key)
    - Retrieve: get_secret(key_id=tenant_{uuid}_encryption_key) → aes_256_key
    - Rotate: rotate_secret(key_id, new_value, grace_period=7_days)
  </contract>
  <error_handling>
    - If Secrets Manager unreachable during provisioning, fail provisioning with ERR-TENANT-05
    - If key missing during database access, return ERR-TENANT-05
  </error_handling>
</integration>

</integration_points>

<compliance_mapping>

<compliance_requirement id="COMP-GDPR-01">
  <regulation>GDPR Article 32 (Security of Processing)</regulation>
  <requirement>Implement appropriate technical measures to ensure data security</requirement>
  <satisfied_by>
    - REQ-TENANT-01: Database-per-tenant architecture prevents data commingling
    - REQ-TENANT-04: AES-256 encryption at rest
    - REQ-TENANT-02: Architectural isolation prevents unauthorized access
  </satisfied_by>
</compliance_requirement>

<compliance_requirement id="COMP-SOC2-01">
  <regulation>SOC 2 Trust Services Criteria CC6.1 (Logical Access)</regulation>
  <requirement>Restrict logical access through authentication and authorization</requirement>
  <satisfied_by>
    - REQ-TENANT-05: Role-based database access control
    - REQ-TENANT-06: API key-based authentication
    - REQ-TENANT-08: Secrets Manager for credential storage
  </satisfied_by>
</compliance_requirement>

<compliance_requirement id="COMP-HIPAA-01">
  <regulation>HIPAA Security Rule § 164.312(a)(1) (Access Control)</regulation>
  <requirement>Implement technical policies to allow access only to authorized persons</requirement>
  <satisfied_by>
    - REQ-TENANT-02: Cross-tenant access architecturally impossible
    - REQ-TENANT-05: Database role permissions enforce access control
    - US-TENANT-04: Security audits verify isolation integrity
  </satisfied_by>
</compliance_requirement>

</compliance_mapping>

<open_questions>

<question id="Q-TENANT-01" priority="medium">
  <question_text>Should we support tenant merging (combining two tenants into one database)?</question_text>
  <context>Enterprise customers may acquire another company using Leapable and want to consolidate data</context>
  <implications>
    - Requires complex migration logic (merge company_profiles, deduplicate embeddings)
    - Security risk: accidental data exposure if merge goes wrong
    - Alternative: Keep tenants separate, use SubTenant hierarchy for consolidated reporting
  </implications>
  <decision_needed_by>Phase 2 (before first enterprise customer goes live)</decision_needed_by>
</question>

<question id="Q-TENANT-02" priority="high">
  <question_text>What is the SQLite to PostgreSQL migration SLA (maximum acceptable downtime)?</question_text>
  <context>US-TENANT-03 specifies "less than 5 minutes downtime for 99% of cases", but SLA not formally defined</context>
  <implications>
    - Affects migration strategy: synchronous vs async, read-only mode duration
    - Customer communication: notify customers before migration window?
    - Testing requirements: simulate large database migrations (10GB SQLite → PostgreSQL)
  </implications>
  <decision_needed_by>Before implementing US-TENANT-03 (Phase 2)</decision_needed_by>
</question>

<question id="Q-TENANT-03" priority="low">
  <question_text>Should we support multi-region tenant databases (data residency)?</question_text>
  <context>EU customers may require data to reside in EU region for GDPR compliance</context>
  <implications>
    - Architecture change: tenant_region field in registry, multiple PostgreSQL clusters
    - API key format change: encode region in API key (lp_starter_eu_abc123_xyz)
    - Complexity: cross-region backup, cross-region failover
  </implications>
  <decision_needed_by>Before first EU customer (Phase 3 or later)</decision_needed_by>
</question>

</open_questions>

</functional_spec>
