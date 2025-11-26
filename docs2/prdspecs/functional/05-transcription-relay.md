<?xml version="1.0" encoding="UTF-8"?>
<functional_spec id="SPEC-RELAY" version="1.0">

<metadata>
  <title>Transcription Relay Infrastructure</title>
  <status>approved</status>
  <owner>Leapable Engineering Team</owner>
  <last_updated>2025-11-26</last_updated>
  <related_specs>
    <spec_ref>SPEC-AUTH</spec_ref>
    <spec_ref>SPEC-TENANT</spec_ref>
  </related_specs>
  <implements_prd_sections>
    <section>9. Transcription Relay Infrastructure</section>
    <section>2.1.1 External Actors (Salad API)</section>
    <section>12.2 API Endpoints</section>
  </implements_prd_sections>
</metadata>

<overview>
The Transcription Relay Infrastructure provides a secure, high-performance proxy between Desktop Agents and Salad's transcription API for audio-to-text processing. This specification defines the relay mechanism that enables Desktop Agents to submit audio hashes for transcription without directly exposing Salad API credentials, while maintaining tenant context and error resilience.

## What This Feature Accomplishes
The Transcription Relay acts as an intelligent intermediary that receives audio hashes from Desktop Agents, forwards them to Salad's transcription service with appropriate tenant metadata and authentication, retrieves the resulting transcripts, and routes them back to the originating Desktop Agent. This relay pattern centralizes API credential management, enables audit logging, and provides retry logic for transient failures.

## Why It Exists
Desktop Agents cannot securely store Salad API credentials without exposing them to potential compromise on employee devices. By routing transcription requests through the Web Platform:
1. **Security**: Salad API keys remain server-side, never distributed to Desktop Agents
2. **Audit Trail**: All transcription requests are logged with tenant context for compliance
3. **Cost Control**: Platform can implement rate limiting and quota management per tenant
4. **Resilience**: Centralized retry logic handles Salad API timeouts and transient failures
5. **Tenant Isolation**: Transcription metadata includes tenant_id for proper data attribution

## Who Benefits
- **Desktop Agents**: Simplified integration without managing external API credentials
- **Platform Operations**: Centralized monitoring of transcription request volume and success rates
- **Security Teams**: Audit trail of all audio processing requests with tenant attribution
- **Customers**: Reliable transcription service with automatic retry on failures

## Architectural Principles
1. **Stateless Relay**: Platform does not store audio hashes; relay is a pass-through operation
2. **Synchronous Processing**: Transcription requests are synchronous (block until Salad responds or timeout)
3. **Tenant Context Preservation**: Every relay request includes tenant_id from API key authentication
4. **Timeout Enforcement**: 30-second timeout on Salad API calls prevents request hanging
5. **Error Transparency**: Relay failures return descriptive errors to Desktop Agent for local retry logic
</overview>

<user_stories>

<story id="US-RELAY-01" priority="must-have">
  <narrative>
    As a Desktop Agent processing audio from a meeting
    I want to submit an audio hash for transcription via the Web Platform
    So that I can obtain a text transcript without managing Salad API credentials
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I have captured audio from a meeting and generated a content-addressed hash</given>
      <when>I submit a POST request to /v1/transcription/relay with the audio hash and metadata</when>
      <then>
        - The Web Platform validates my API key and extracts tenant context
        - The Platform validates the audio_hash format (SHA-256 hex string, 64 characters)
        - The request includes X-API-Key header for tenant authentication
        - The Platform returns 202 Accepted with relay_job_id
        - The relay_job_id can be used to poll for completion status
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I submit a valid relay request</given>
      <when>The Web Platform validates the request</when>
      <then>
        - Request body contains: {audio_hash: "sha256_hex", metadata: {duration_seconds, participant_count, meeting_id}}
        - audio_hash matches regex: ^[a-f0-9]{64}$
        - metadata.duration_seconds is a positive integer (1-7200 for meetings up to 2 hours)
        - All required fields are present
        - Validation errors return 400 with detailed field-level error messages
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>My request has been accepted</given>
      <when>I poll the relay status endpoint GET /v1/transcription/relay/{relay_job_id}</when>
      <then>
        - Status is one of: "pending", "processing", "completed", "failed"
        - If completed: response includes {transcript: "...", word_count: 123, confidence_score: 0.95}
        - If failed: response includes {error_code: "salad_timeout", error_message: "..."}
        - Status transitions are logged for audit purposes
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I submit an audio hash that has already been processed (duplicate request)</given>
      <when>The Platform checks for deduplication</when>
      <then>
        - The Platform queries recent relay requests (last 24 hours) for the same audio_hash
        - If found and status is "completed": return cached transcript immediately (200 OK)
        - If found and status is "processing": return 409 Conflict with message "Transcription already in progress"
        - Deduplication reduces redundant Salad API calls and cost
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-RELAY-02" priority="must-have">
  <narrative>
    As the Web Platform relay service
    I want to forward audio hashes to Salad API with proper authentication and tenant context
    So that transcription requests are processed correctly and attributed to the right tenant
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I receive a validated relay request from a Desktop Agent</given>
      <when>I construct the Salad API request</when>
      <then>
        - Salad API endpoint: POST ${SALAD_API_URL}/transcribe
        - Request headers include:
          - Authorization: Bearer ${SALAD_API_KEY}
          - Content-Type: application/json
          - X-Tenant-ID: {tenant_id} (for Salad's audit logs)
        - Request body: {audio_hash: "...", metadata: {...}, callback_url: null}
        - Timeout set to 30 seconds
        - Request is logged with timestamp, tenant_id, relay_job_id
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I send a request to Salad API</given>
      <when>Salad API responds successfully (200 OK)</when>
      <then>
        - Salad response body: {transcript: "...", word_count: 123, confidence_score: 0.95, language_detected: "en"}
        - Platform parses response and validates schema
        - Platform stores relay result in relay_jobs table: {relay_job_id, status: "completed", transcript, received_at}
        - Platform returns transcript to Desktop Agent: 200 OK with Salad response body
        - Total relay latency (request received → response sent) is logged for monitoring
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I send a request to Salad API</given>
      <when>Salad API responds with an error (400, 401, 500)</when>
      <then>
        - Platform logs Salad error response with full context: {status_code, response_body, tenant_id, audio_hash}
        - Platform updates relay_job status: "failed"
        - Platform maps Salad error to Desktop Agent error:
          - Salad 400 → Platform 400 "Invalid audio hash format"
          - Salad 401 → Platform 502 "Transcription service authentication failed"
          - Salad 500 → Platform 502 "Transcription service error"
        - Desktop Agent receives error response with error_code and retry guidance
        - Errors are tracked in metrics: relay_errors_total{source="salad", status_code="500"}
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I send a request to Salad API</given>
      <when>The request times out after 30 seconds</when>
      <then>
        - Platform cancels the Salad API request
        - Platform updates relay_job status: "failed" with error_code: "timeout"
        - Platform returns 504 Gateway Timeout to Desktop Agent
        - Response body: {error: "transcription_timeout", message: "Transcription service did not respond within 30 seconds. Please retry."}
        - Timeout events are logged and alerted if frequency exceeds 5% of requests
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-RELAY-03" priority="must-have">
  <narrative>
    As the Web Platform relay service
    I want to route transcription results back to the originating Desktop Agent
    So that the Agent can generate embeddings locally and submit alignment insights
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>Salad API has completed transcription and returned a result</given>
      <when>I forward the transcript to the Desktop Agent</when>
      <then>
        - Platform returns HTTP 200 OK immediately (synchronous response)
        - Response body: {transcript: "...", word_count: 123, confidence_score: 0.95, language_detected: "en"}
        - Desktop Agent receives transcript and proceeds to local embedding generation
        - No callback mechanism is used (synchronous relay only)
        - Relay completion is logged: {relay_job_id, tenant_id, duration_ms, word_count}
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>Desktop Agent connection drops before receiving transcript</given>
      <when>The relay response cannot be delivered</when>
      <then>
        - Platform logs the failed delivery: "Desktop Agent connection lost mid-response"
        - Relay job remains in "completed" state with cached transcript
        - Desktop Agent can retry GET /v1/transcription/relay/{relay_job_id} to retrieve result
        - Cached relay results are retained for 24 hours
        - After 24 hours, relay_jobs are archived to cold storage for audit
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>A relay request has completed (success or failure)</given>
      <when>I need to query relay status for monitoring or retry</when>
      <then>
        - GET /v1/transcription/relay/{relay_job_id} endpoint returns:
          - {status: "completed", transcript: "...", completed_at: "timestamp"}
          - OR {status: "failed", error_code: "...", error_message: "...", failed_at: "timestamp"}
        - Status endpoint requires same API key authentication as submission
        - Tenant isolation enforced: Desktop Agent can only query relay_jobs for their tenant
        - 404 Not Found returned if relay_job_id does not exist or belongs to different tenant
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-RELAY-04" priority="must-have">
  <narrative>
    As a platform administrator monitoring transcription relay health
    I want comprehensive logging and error tracking for relay operations
    So that I can debug failures, optimize performance, and track Salad API usage
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>A transcription relay request is processed</given>
      <when>I review application logs</when>
      <then>
        - Each relay request generates structured log entries:
          - [INFO] Relay request received: {relay_job_id, tenant_id, audio_hash, metadata}
          - [INFO] Forwarding to Salad API: {relay_job_id, salad_request_id}
          - [INFO] Salad response received: {relay_job_id, status_code, response_time_ms}
          - [INFO] Transcript delivered to Desktop Agent: {relay_job_id, word_count}
        - All logs include correlation fields: relay_job_id, tenant_id, timestamp
        - Logs are parsable JSON for aggregation in logging platform (Sentry, Datadog)
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>A relay request fails</given>
      <when>The failure is logged</when>
      <then>
        - [ERROR] log level is used with full error context:
          - error_code: "salad_timeout" | "salad_error" | "validation_error" | "network_error"
          - error_message: Human-readable description
          - stack_trace: Full exception traceback (if applicable)
          - salad_response_body: Raw Salad API error response (if available)
        - Errors are sent to Sentry with tags: {component: "relay", tenant_id, error_type}
        - Critical errors (Salad API auth failures) trigger PagerDuty alerts
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I need to analyze relay performance</given>
      <when>I query relay metrics</when>
      <then>
        - Metrics tracked:
          - relay_requests_total{status="success|failure", tenant_id}
          - relay_duration_seconds{quantile="0.5|0.95|0.99"}
          - salad_api_errors_total{status_code}
          - relay_cache_hits_total (deduplication hits)
        - Metrics exposed via /metrics endpoint (Prometheus format)
        - Dashboard visualizes: request volume, success rate, p95 latency, error breakdown
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I need to audit transcription activity for a specific tenant</given>
      <when>I query the relay_jobs table</when>
      <then>
        - Query: SELECT * FROM relay_jobs WHERE tenant_id = ? ORDER BY created_at DESC LIMIT 100
        - Results include: relay_job_id, audio_hash, status, created_at, completed_at, word_count
        - Personally identifiable information (PII) is NOT stored in relay_jobs (only metadata)
        - Audit logs are retained for 90 days, then archived
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-RELAY-05" priority="should-have">
  <narrative>
    As the Web Platform relay service
    I want to handle Salad API timeouts and transient failures gracefully
    So that Desktop Agents receive actionable error responses and can retry intelligently
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>Salad API is experiencing high load and responding slowly</given>
      <when>A transcription request takes longer than 30 seconds</when>
      <then>
        - Platform enforces 30-second timeout on HTTP client
        - After 30 seconds, request is cancelled and connection closed
        - Platform returns 504 Gateway Timeout to Desktop Agent
        - Response includes Retry-After: 60 header suggesting retry in 60 seconds
        - Desktop Agent can implement exponential backoff: retry in 60s, 120s, 240s
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>Salad API is completely unreachable (network failure, DNS failure)</given>
      <when>Platform attempts to connect to Salad API</when>
      <then>
        - HTTP client raises ConnectionError or DNSError
        - Platform catches exception and logs: [ERROR] Salad API unreachable: {error_type, error_message}
        - Platform returns 502 Bad Gateway to Desktop Agent
        - Response body: {error: "transcription_service_unavailable", message: "Transcription service is temporarily unavailable. Please retry later."}
        - Alert is sent to operations team if Salad API is unreachable for >5 minutes
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>Salad API returns 429 Too Many Requests (rate limit exceeded)</given>
      <when>Platform receives the rate limit response</when>
      <then>
        - Platform logs rate limit event: [WARN] Salad API rate limit exceeded
        - Platform checks for Retry-After header in Salad response
        - Platform returns 429 to Desktop Agent with Retry-After: {seconds} header
        - Response body: {error: "rate_limit_exceeded", message: "Transcription quota exceeded. Retry after {seconds} seconds."}
        - Operations team receives alert to review transcription quota limits
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>Salad API response is malformed or missing required fields</given>
      <when>Platform parses the Salad response</when>
      <then>
        - Platform validates response schema: {transcript: str, word_count: int, confidence_score: float}
        - If validation fails: log [ERROR] Invalid Salad response: {schema_error}
        - Platform returns 502 Bad Gateway to Desktop Agent
        - Response body: {error: "invalid_transcription_response", message: "Transcription service returned an invalid response."}
        - Schema validation errors are tracked for monitoring Salad API quality
      </then>
    </criterion>
  </acceptance_criteria>
</story>

</user_stories>

<requirements>

<requirement id="REQ-RELAY-01" story_ref="US-RELAY-01" priority="must">
  <description>System MUST accept audio hashes from Desktop Agents via POST /v1/transcription/relay endpoint</description>
  <rationale>Desktop Agents need a secure, authenticated endpoint to submit audio hashes for transcription without managing Salad API credentials. The relay endpoint provides centralized authentication, logging, and error handling.</rationale>
  <validation>
    - Submit POST request with valid API key and audio_hash
    - Verify endpoint returns 202 Accepted with relay_job_id
    - Verify request is logged with tenant context
    - Verify invalid API key returns 401 Unauthorized
  </validation>
</requirement>

<requirement id="REQ-RELAY-02" story_ref="US-RELAY-02" priority="must">
  <description>System MUST relay audio hashes to Salad API with tenant metadata and proper authentication</description>
  <rationale>Salad API requires authentication and expects audio hashes in a specific format. The Platform must forward requests with Authorization header, tenant context, and handle response mapping between Salad and Desktop Agent formats.</rationale>
  <validation>
    - Mock Salad API endpoint
    - Submit relay request via Platform
    - Verify Platform sends Authorization: Bearer ${SALAD_API_KEY} header
    - Verify X-Tenant-ID header includes tenant_id from authenticated request
    - Verify request body includes audio_hash and metadata
  </validation>
</requirement>

<requirement id="REQ-RELAY-03" story_ref="US-RELAY-03" priority="must">
  <description>System MUST route transcripts back to originating Desktop Agent synchronously</description>
  <rationale>Desktop Agents submit relay requests and wait for transcripts in a single HTTP connection (synchronous pattern). The Platform must return transcripts immediately upon receiving Salad's response, or return an error if Salad fails.</rationale>
  <validation>
    - Submit relay request
    - Verify Platform blocks until Salad responds (or timeout)
    - Verify transcript is returned in response body (200 OK)
    - Verify response includes word_count and confidence_score
    - Verify Desktop Agent connection drop scenario: result cached for 24 hours
  </validation>
</requirement>

<requirement id="REQ-RELAY-04" story_ref="US-RELAY-04" priority="must">
  <description>Relay errors MUST be logged with full context for debugging (relay_job_id, tenant_id, error_code, salad_response)</description>
  <rationale>Debugging transcription failures requires complete context: which tenant, which audio hash, what error occurred, and what Salad API returned. Structured logging enables querying failures by tenant, error type, or time range.</rationale>
  <validation>
    - Simulate Salad API error (500, timeout, invalid response)
    - Verify Platform logs include: relay_job_id, tenant_id, error_code, error_message
    - Verify logs are structured JSON parsable by logging aggregation tools
    - Verify errors are sent to Sentry with appropriate tags
  </validation>
</requirement>

<requirement id="REQ-RELAY-05" story_ref="US-RELAY-05" priority="should">
  <description>Salad API timeouts (>30 seconds) MUST return 504 Gateway Timeout to Desktop Agent with Retry-After header</description>
  <rationale>Salad API may occasionally be slow or unresponsive. Enforcing a 30-second timeout prevents request hanging indefinitely. Returning 504 with Retry-After header enables Desktop Agents to implement intelligent retry logic (exponential backoff).</rationale>
  <validation>
    - Mock Salad API to delay response >30 seconds
    - Submit relay request
    - Verify Platform returns 504 after 30 seconds
    - Verify response includes Retry-After: 60 header
    - Verify relay_job status is marked "failed" with error_code: "timeout"
  </validation>
</requirement>

<requirement id="REQ-RELAY-06" story_ref="US-RELAY-01" priority="must">
  <description>Audio hash format MUST be validated: SHA-256 hex string, exactly 64 characters, lowercase</description>
  <rationale>Malformed audio hashes cause Salad API errors. Early validation prevents unnecessary API calls and provides immediate feedback to Desktop Agents. SHA-256 hex format: [a-f0-9]{64}.</rationale>
  <validation>
    - Submit relay request with valid hash: "a1b2c3..." (64 chars)
    - Verify request accepted
    - Submit relay request with invalid hash: "invalid" (not hex, wrong length)
    - Verify 400 Bad Request with field-level error: {field: "audio_hash", message: "Must be 64-character hex string"}
  </validation>
</requirement>

<requirement id="REQ-RELAY-07" story_ref="US-RELAY-01" priority="should">
  <description>Duplicate audio hashes (within 24 hours) SHOULD return cached transcripts to reduce Salad API calls and cost</description>
  <rationale>Desktop Agents may retry failed requests or resubmit the same audio hash. Deduplication via audio_hash lookup prevents redundant transcription requests. Cache retention: 24 hours balances cost savings with storage overhead.</rationale>
  <validation>
    - Submit relay request with audio_hash: "abc123..."
    - Salad API returns transcript "Hello world"
    - Submit second relay request with same audio_hash within 24 hours
    - Verify Platform returns cached transcript immediately (200 OK, no Salad call)
    - Verify relay_cache_hits_total metric increments
  </validation>
</requirement>

<requirement id="REQ-RELAY-08" story_ref="US-RELAY-02" priority="must">
  <description>Salad API responses MUST be validated against expected schema before forwarding to Desktop Agent</description>
  <rationale>Malformed Salad responses (missing fields, wrong types) would cause Desktop Agent errors. Schema validation ensures response contains {transcript: str, word_count: int, confidence_score: float} before forwarding.</rationale>
  <validation>
    - Mock Salad API to return valid response: {transcript: "...", word_count: 123, confidence_score: 0.95}
    - Verify Platform forwards response to Desktop Agent
    - Mock Salad API to return invalid response: {transcript: 123} (wrong type)
    - Verify Platform returns 502 Bad Gateway with error: "invalid_transcription_response"
  </validation>
</requirement>

<requirement id="REQ-RELAY-09" story_ref="US-RELAY-04" priority="must">
  <description>Relay jobs table MUST store relay metadata for audit and status queries (relay_job_id, tenant_id, audio_hash, status, created_at, completed_at)</description>
  <rationale>Desktop Agents need to poll relay status via GET /v1/transcription/relay/{relay_job_id}. Admins need audit logs of transcription activity per tenant. relay_jobs table provides queryable history.</rationale>
  <validation>
    - Submit relay request
    - Verify relay_jobs record created: {relay_job_id, tenant_id, audio_hash, status: "pending"}
    - Salad API completes
    - Verify relay_jobs updated: {status: "completed", transcript, completed_at}
    - Query GET /v1/transcription/relay/{relay_job_id}
    - Verify Desktop Agent receives {status, transcript}
  </validation>
</requirement>

<requirement id="REQ-RELAY-10" story_ref="US-RELAY-04" priority="must">
  <description>Relay requests MUST be tenant-isolated: Desktop Agents can only access relay_jobs for their own tenant</description>
  <rationale>Cross-tenant access to relay results would expose audio transcripts to unauthorized tenants. Tenant isolation enforced via API key authentication and relay_job ownership check.</rationale>
  <validation>
    - Create tenant_A, submit relay request, note relay_job_id_A
    - Create tenant_B, authenticate with tenant_B API key
    - Attempt GET /v1/transcription/relay/{relay_job_id_A} using tenant_B credentials
    - Verify 404 Not Found (not 403 to avoid leaking existence)
    - Verify relay_job_id_A is only accessible to tenant_A
  </validation>
</requirement>

</requirements>

<edge_cases>

<edge_case id="EC-RELAY-01" req_ref="REQ-RELAY-06">
  <scenario>Desktop Agent submits audio hash with uppercase characters (SHA-256 hash format allows uppercase but Salad API expects lowercase)</scenario>
  <expected_behavior>
    - Platform validates audio_hash format: regex ^[a-f0-9]{64}$
    - Uppercase characters fail regex validation
    - Platform returns 400 Bad Request: {error: "validation_error", field: "audio_hash", message: "Hash must be lowercase hex"}
    - Desktop Agent normalizes hash to lowercase before retry
  </expected_behavior>
  <mitigation>
    - Document API contract: audio_hash must be lowercase
    - Desktop Agent SDK provides hash normalization helper: hash.lower()
  </mitigation>
</edge_case>

<edge_case id="EC-RELAY-02" req_ref="REQ-RELAY-05">
  <scenario>Salad API accepts request but never responds (connection hangs indefinitely)</scenario>
  <expected_behavior>
    - Platform HTTP client enforces 30-second read timeout
    - After 30 seconds of no response, client raises TimeoutError
    - Platform catches TimeoutError, logs: [ERROR] Salad API timeout
    - Platform returns 504 Gateway Timeout to Desktop Agent
    - Relay job status: "failed", error_code: "timeout"
  </expected_behavior>
  <mitigation>
    - Use HTTP client with configurable timeout (httpx.AsyncClient with timeout=30.0)
    - Implement circuit breaker if timeout rate exceeds 10% of requests
  </mitigation>
</edge_case>

<edge_case id="EC-RELAY-03" req_ref="REQ-RELAY-07">
  <scenario>Two Desktop Agents submit the same audio_hash simultaneously (race condition on deduplication check)</scenario>
  <expected_behavior>
    - Both requests query relay_jobs for audio_hash: SELECT * WHERE audio_hash = ? AND created_at > NOW() - INTERVAL 24 HOURS
    - Both queries return zero rows (cache miss)
    - Both requests proceed to create relay_job records
    - Database UNIQUE constraint on (tenant_id, audio_hash, created_at_date) prevents duplicate inserts
    - Second INSERT fails with IntegrityError
    - Second request catches IntegrityError, re-queries relay_jobs, finds first request's job
    - Second request returns 409 Conflict: {error: "duplicate_request", message: "Transcription already in progress", relay_job_id: "..."}
  </expected_behavior>
  <mitigation>
    - Add UNIQUE index: CREATE UNIQUE INDEX idx_relay_dedup ON relay_jobs(tenant_id, audio_hash, DATE(created_at))
    - Implement retry logic in relay submission handler to re-query on IntegrityError
  </mitigation>
</edge_case>

<edge_case id="EC-RELAY-04" req_ref="REQ-RELAY-08">
  <scenario>Salad API returns partial JSON response due to network interruption (incomplete transfer)</scenario>
  <expected_behavior>
    - HTTP client receives partial response and raises json.JSONDecodeError
    - Platform catches JSONDecodeError, logs: [ERROR] Salad response invalid JSON: {raw_response_preview}
    - Platform returns 502 Bad Gateway to Desktop Agent
    - Response body: {error: "invalid_transcription_response", message: "Transcription service returned malformed data"}
    - Desktop Agent retries request (idempotent operation)
  </expected_behavior>
  <mitigation>
    - Implement retry logic in Desktop Agent for 502 errors (Salad-side issue)
    - Monitor Salad API error rates, alert if JSON parse errors exceed 1% of requests
  </mitigation>
</edge_case>

<edge_case id="EC-RELAY-05" req_ref="REQ-RELAY-02">
  <scenario>Salad API credentials (SALAD_API_KEY) are invalid or expired</scenario>
  <expected_behavior>
    - Platform sends request with Authorization: Bearer {invalid_key}
    - Salad API returns 401 Unauthorized
    - Platform logs: [CRITICAL] Salad API authentication failed (check SALAD_API_KEY)
    - Platform sends PagerDuty alert: "Salad API credentials invalid"
    - Platform returns 502 Bad Gateway to Desktop Agent (not 401 to avoid leaking internal auth failure)
    - Response body: {error: "transcription_service_error", message: "Transcription service is experiencing authentication issues. Support has been notified."}
  </expected_behavior>
  <mitigation>
    - Implement health check: periodic test request to Salad API to verify credentials
    - Rotate Salad API keys securely via secrets manager
    - Alert immediately on 401 responses from Salad API
  </mitigation>
</edge_case>

<edge_case id="EC-RELAY-06" req_ref="REQ-RELAY-03">
  <scenario>Desktop Agent connection drops mid-response (client disconnects before receiving transcript)</scenario>
  <expected_behavior>
    - Platform completes Salad API request, receives transcript
    - Platform attempts to send HTTP response to Desktop Agent
    - Response write fails with ConnectionResetError (client disconnected)
    - Platform logs: [WARN] Desktop Agent disconnected before receiving transcript: {relay_job_id}
    - Relay job status: "completed" (transcript cached for 24 hours)
    - Desktop Agent retries GET /v1/transcription/relay/{relay_job_id}
    - Platform returns cached transcript: 200 OK {status: "completed", transcript: "..."}
  </expected_behavior>
  <mitigation>
    - Relay job caching enables Desktop Agent retry without re-requesting from Salad
    - Desktop Agent implements retry with exponential backoff on connection errors
  </mitigation>
</edge_case>

<edge_case id="EC-RELAY-07" req_ref="REQ-RELAY-09">
  <scenario>Relay job created but Salad API request fails before relay_jobs record is updated (incomplete transaction)</scenario>
  <expected_behavior>
    - Platform creates relay_job record: {status: "pending"}
    - Platform sends request to Salad API
    - Salad API returns 500 Internal Server Error
    - Platform catches error, updates relay_job: {status: "failed", error_code: "salad_error"}
    - If database update fails (connection lost), relay job remains in "pending" state
    - Background job runs every 5 minutes to detect stale "pending" jobs (created_at > 10 minutes ago)
    - Stale jobs are marked: {status: "failed", error_code: "stale_request"}
  </expected_behavior>
  <mitigation>
    - Implement cleanup job to detect and mark stale relay requests
    - Alert operations if stale job count exceeds threshold (indicates systemic issue)
  </mitigation>
</edge_case>

</edge_cases>

<error_states>

<error id="ERR-RELAY-01" http_code="400">
  <condition>Audio hash format is invalid (not 64-character lowercase hex string)</condition>
  <message>{"error": "validation_error", "field": "audio_hash", "message": "Audio hash must be a 64-character lowercase hexadecimal string (SHA-256 format)"}</message>
  <recovery>
    - Return 400 Bad Request immediately (do not forward to Salad API)
    - Log validation failure: [WARN] Invalid audio_hash format: {audio_hash_preview}
    - Desktop Agent should verify hash generation logic (ensure SHA-256 lowercase hex output)
    - Client should retry with corrected hash format
  </recovery>
  <logging>
    level: WARN
    message: "Relay validation failed: invalid audio_hash format"
    context: {tenant_id, audio_hash_preview: first 16 chars, validation_error}
  </logging>
</error>

<error id="ERR-RELAY-02" http_code="504">
  <condition>Salad API request times out after 30 seconds (no response received)</condition>
  <message>{"error": "transcription_timeout", "message": "Transcription service did not respond within 30 seconds. Please retry in 60 seconds.", "retry_after": 60}</message>
  <recovery>
    - Cancel Salad API HTTP connection
    - Mark relay_job status: "failed", error_code: "timeout"
    - Return 504 Gateway Timeout with Retry-After: 60 header
    - Log timeout: [ERROR] Salad API timeout: {relay_job_id, duration: 30000ms}
    - Desktop Agent should implement exponential backoff: retry in 60s, 120s, 240s
    - If timeout rate exceeds 5%, alert operations team (possible Salad degradation)
  </recovery>
  <logging>
    level: ERROR
    message: "Salad API request timeout"
    context: {relay_job_id, tenant_id, duration_ms: 30000, retry_count}
  </logging>
</error>

<error id="ERR-RELAY-03" http_code="502">
  <condition>Salad API is unreachable (network failure, DNS failure, service down)</condition>
  <message>{"error": "transcription_service_unavailable", "message": "Transcription service is temporarily unavailable. Please retry later.", "support_contact": "support@leapable.ai"}</message>
  <recovery>
    - HTTP client raises ConnectionError or DNSError
    - Mark relay_job status: "failed", error_code: "network_error"
    - Return 502 Bad Gateway to Desktop Agent
    - Log network failure: [CRITICAL] Salad API unreachable: {error_type, error_message}
    - Send PagerDuty alert if Salad unreachable for >5 minutes
    - Desktop Agent should retry with exponential backoff
    - Operations team verifies Salad API status page, checks network connectivity
  </recovery>
  <logging>
    level: CRITICAL
    message: "Salad API unreachable"
    context: {relay_job_id, tenant_id, error_type: "ConnectionError", error_message}
  </logging>
</error>

<error id="ERR-RELAY-04" http_code="502">
  <condition>Salad API response is malformed (invalid JSON, missing required fields, wrong types)</condition>
  <message>{"error": "invalid_transcription_response", "message": "Transcription service returned an invalid response. Support has been notified.", "correlation_id": "uuid"}</message>
  <recovery>
    - Platform validates Salad response schema: {transcript: str, word_count: int, confidence_score: float}
    - Validation fails with SchemaValidationError
    - Mark relay_job status: "failed", error_code: "invalid_response"
    - Return 502 Bad Gateway with correlation_id for support tracking
    - Log schema error: [ERROR] Invalid Salad response: {schema_error, raw_response_preview}
    - Send error to Sentry with Salad response body (up to 1KB)
    - Operations team investigates Salad API change or bug
  </recovery>
  <logging>
    level: ERROR
    message: "Salad API response schema validation failed"
    context: {relay_job_id, tenant_id, schema_error, raw_response_sample}
  </logging>
</error>

<error id="ERR-RELAY-05" http_code="429">
  <condition>Salad API rate limit exceeded (too many requests from Platform)</condition>
  <message>{"error": "rate_limit_exceeded", "message": "Transcription quota exceeded. Retry after 120 seconds.", "retry_after": 120, "quota_info": "Contact support to increase quota"}</message>
  <recovery>
    - Salad API returns 429 Too Many Requests with Retry-After: 120 header
    - Platform parses Retry-After header
    - Mark relay_job status: "failed", error_code: "rate_limit"
    - Return 429 to Desktop Agent with Retry-After header
    - Log rate limit: [WARN] Salad API rate limit exceeded: {current_quota, retry_after}
    - Alert operations: "Transcription quota reached, consider increasing limit"
    - Desktop Agent respects Retry-After header, does not retry immediately
  </recovery>
  <logging>
    level: WARN
    message: "Salad API rate limit exceeded"
    context: {tenant_id, relay_job_id, retry_after_seconds: 120}
  </logging>
</error>

<error id="ERR-RELAY-06" http_code="409">
  <condition>Duplicate relay request detected (same audio_hash already in progress or completed within 24 hours)</condition>
  <message>{"error": "duplicate_request", "message": "Transcription for this audio hash is already in progress or completed.", "existing_relay_job_id": "uuid", "status": "processing"}</message>
  <recovery>
    - Platform queries relay_jobs: SELECT * WHERE tenant_id = ? AND audio_hash = ? AND created_at > NOW() - INTERVAL 24 HOURS
    - Existing job found with status "processing" or "completed"
    - Return 409 Conflict with existing relay_job_id
    - If existing job is "completed": response includes cached transcript
    - If existing job is "processing": Desktop Agent should poll GET /v1/transcription/relay/{existing_relay_job_id}
    - Deduplication reduces redundant Salad API calls and cost
  </recovery>
  <logging>
    level: INFO
    message: "Duplicate relay request detected"
    context: {tenant_id, audio_hash, existing_relay_job_id, existing_status}
  </logging>
</error>

<error id="ERR-RELAY-07" http_code="401">
  <condition>API key is invalid or missing (Desktop Agent authentication failed)</condition>
  <message>{"error": "invalid_api_key", "message": "Authentication failed. Please provide a valid API key in the X-API-Key header."}</message>
  <recovery>
    - Tenant resolution middleware validates API key
    - API key hash not found in tenant registry OR X-API-Key header missing
    - Return 401 Unauthorized immediately (do not process request)
    - Log failed auth: [WARN] Authentication failed: {api_key_prefix, source_ip}
    - Desktop Agent should verify API key configuration
    - Do NOT reveal whether tenant exists (prevent enumeration)
  </recovery>
  <logging>
    level: WARN
    message: "Relay authentication failed"
    context: {api_key_prefix: first 8 chars, source_ip, attempted_endpoint}
  </logging>
</error>

<error id="ERR-RELAY-08" http_code="404">
  <condition>Relay job ID does not exist or belongs to different tenant (status query)</condition>
  <message>{"error": "not_found", "message": "Relay job not found."}</message>
  <recovery>
    - Desktop Agent requests GET /v1/transcription/relay/{relay_job_id}
    - Platform queries relay_jobs: SELECT * WHERE relay_job_id = ? AND tenant_id = ?
    - Query returns zero rows (job does not exist OR belongs to different tenant)
    - Return 404 Not Found (not 403 to avoid leaking existence)
    - Log query attempt: [INFO] Relay job not found: {relay_job_id, tenant_id}
    - Desktop Agent should verify relay_job_id is correct
    - Tenant isolation enforced: cannot access other tenant's relay jobs
  </recovery>
  <logging>
    level: INFO
    message: "Relay job not found or unauthorized access"
    context: {relay_job_id, tenant_id, query_result: "not_found"}
  </logging>
</error>

</error_states>

<test_plan>

<test_case id="TC-RELAY-01" type="integration" req_ref="REQ-RELAY-01, REQ-RELAY-06">
  <description>Verify relay endpoint accepts valid audio hash and returns relay_job_id</description>
  <steps>
    1. Generate valid SHA-256 hash: audio_hash = hashlib.sha256(b"test audio").hexdigest() (64 chars)
    2. Create test tenant, obtain API key
    3. POST /v1/transcription/relay with headers: {X-API-Key: api_key}, body: {audio_hash, metadata: {duration_seconds: 300}}
    4. Verify response: 202 Accepted
    5. Verify response body: {relay_job_id: UUID, status: "pending"}
    6. Verify relay_jobs table: SELECT * WHERE relay_job_id = ? returns {tenant_id, audio_hash, status: "pending"}
  </steps>
  <expected>Request accepted, relay_job created in database with correct tenant attribution</expected>
  <teardown>Delete test relay_job and tenant</teardown>
</test_case>

<test_case id="TC-RELAY-02" type="integration" req_ref="REQ-RELAY-06">
  <description>Verify relay endpoint rejects invalid audio hash formats</description>
  <steps>
    1. Create test tenant, obtain API key
    2. POST /v1/transcription/relay with invalid hashes:
       - "invalid" (not hex)
       - "A1B2C3..." (uppercase, 64 chars)
       - "a1b2c3" (correct hex, but only 6 chars)
    3. Verify all return 400 Bad Request
    4. Verify response body: {error: "validation_error", field: "audio_hash", message: "..."}
    5. Verify no relay_job records created
  </steps>
  <expected>All invalid formats rejected with descriptive validation errors</expected>
</test_case>

<test_case id="TC-RELAY-03" type="integration" req_ref="REQ-RELAY-02, REQ-RELAY-03">
  <description>Verify successful relay to Salad API and transcript returned</description>
  <steps>
    1. Mock Salad API endpoint POST /transcribe to return: {transcript: "Hello world", word_count: 2, confidence_score: 0.98}
    2. Create test tenant, submit valid relay request
    3. Verify Platform sends Salad request with:
       - Authorization: Bearer ${SALAD_API_KEY}
       - X-Tenant-ID: {tenant_id}
       - Body: {audio_hash, metadata}
    4. Verify Platform receives Salad response
    5. Verify Platform returns 200 OK to Desktop Agent with: {transcript: "Hello world", word_count: 2, confidence_score: 0.98}
    6. Verify relay_job updated: {status: "completed", transcript: "Hello world", completed_at}
  </steps>
  <expected>Transcript successfully relayed from Salad to Desktop Agent, relay_job marked completed</expected>
  <cleanup>Clear mock Salad API, delete test data</cleanup>
</test_case>

<test_case id="TC-RELAY-04" type="integration" req_ref="REQ-RELAY-05">
  <description>Verify Salad API timeout (>30s) returns 504 Gateway Timeout</description>
  <steps>
    1. Mock Salad API to delay response by 35 seconds (exceeds 30s timeout)
    2. Create test tenant, submit relay request
    3. Start timer
    4. Verify Platform waits approximately 30 seconds
    5. Verify Platform returns 504 Gateway Timeout to Desktop Agent
    6. Verify response includes: {error: "transcription_timeout", message: "...", retry_after: 60}
    7. Verify Retry-After: 60 header present
    8. Verify relay_job status: "failed", error_code: "timeout"
    9. Verify logs contain: [ERROR] Salad API timeout: {relay_job_id}
  </steps>
  <expected>Timeout enforced at 30 seconds, 504 returned with retry guidance</expected>
  <performance_assertion>Total request duration should be ~30 seconds (not 35 seconds)</performance_assertion>
</test_case>

<test_case id="TC-RELAY-05" type="integration" req_ref="REQ-RELAY-07">
  <description>Verify duplicate audio hash returns cached transcript (deduplication)</description>
  <steps>
    1. Mock Salad API to return: {transcript: "Cached transcript", word_count: 2}
    2. Submit relay request with audio_hash: "abc123..." (64 chars)
    3. Verify Salad API called, transcript returned, relay_job status: "completed"
    4. Submit second relay request with same audio_hash within 24 hours
    5. Verify Platform queries relay_jobs for duplicate
    6. Verify Platform returns 200 OK with cached transcript immediately (no Salad API call)
    7. Verify Salad API mock was NOT called second time
    8. Verify relay_cache_hits_total metric incremented
  </steps>
  <expected>Duplicate request returns cached result without calling Salad API, reducing cost</expected>
</test_case>

<test_case id="TC-RELAY-06" type="integration" req_ref="REQ-RELAY-08">
  <description>Verify Salad response schema validation rejects malformed responses</description>
  <steps>
    1. Mock Salad API to return invalid responses:
       - {transcript: 123} (wrong type)
       - {word_count: 5} (missing transcript field)
       - Invalid JSON: "{ malformed
    2. Submit relay request for each invalid response
    3. Verify Platform catches schema validation error
    4. Verify Platform returns 502 Bad Gateway to Desktop Agent
    5. Verify response body: {error: "invalid_transcription_response", message: "..."}
    6. Verify relay_job status: "failed", error_code: "invalid_response"
    7. Verify logs contain: [ERROR] Invalid Salad response: {schema_error}
  </steps>
  <expected>All malformed Salad responses rejected with 502 error, not forwarded to Desktop Agent</expected>
</test_case>

<test_case id="TC-RELAY-07" type="integration" req_ref="REQ-RELAY-04">
  <description>Verify comprehensive logging for successful and failed relay requests</description>
  <steps>
    1. Enable DEBUG logging level
    2. Submit successful relay request (Salad returns 200)
    3. Verify logs include:
       - [INFO] Relay request received: {relay_job_id, tenant_id, audio_hash}
       - [INFO] Forwarding to Salad API: {relay_job_id}
       - [INFO] Salad response received: {status_code: 200, response_time_ms}
       - [INFO] Transcript delivered: {relay_job_id, word_count}
    4. Submit failed relay request (Salad returns 500)
    5. Verify logs include:
       - [ERROR] Salad API error: {status_code: 500, response_body}
    6. Verify all logs are structured JSON parsable
    7. Verify correlation: all log entries for same relay include relay_job_id
  </steps>
  <expected>Complete audit trail captured in logs for debugging and analysis</expected>
</test_case>

<test_case id="TC-RELAY-08" type="integration" req_ref="REQ-RELAY-10">
  <description>Verify tenant isolation: Desktop Agents cannot access other tenant's relay jobs</description>
  <steps>
    1. Create tenant_A, submit relay request, capture relay_job_id_A
    2. Create tenant_B, authenticate with tenant_B API key
    3. Attempt GET /v1/transcription/relay/{relay_job_id_A} using tenant_B credentials
    4. Verify Platform queries: SELECT * FROM relay_jobs WHERE relay_job_id = ? AND tenant_id = tenant_B
    5. Verify query returns zero rows (job belongs to tenant_A)
    6. Verify response: 404 Not Found (not 403 to avoid leaking existence)
    7. Verify tenant_B cannot access relay_job_id_A
    8. Verify tenant_A can access relay_job_id_A with tenant_A credentials
  </steps>
  <expected>Tenant isolation enforced, cross-tenant relay job access blocked</expected>
</test_case>

<test_case id="TC-RELAY-09" type="e2e" story_ref="US-RELAY-01, US-RELAY-02, US-RELAY-03">
  <description>End-to-end relay flow: Desktop Agent submits audio hash, receives transcript</description>
  <steps>
    1. Start local Salad API mock server on port 8080
    2. Configure Platform: SALAD_API_URL=http://localhost:8080
    3. Create test tenant, obtain API key
    4. Desktop Agent POSTs /v1/transcription/relay:
       - Headers: {X-API-Key: api_key}
       - Body: {audio_hash: "valid_sha256_hash", metadata: {duration_seconds: 180}}
    5. Verify Platform receives request, validates API key
    6. Verify Platform forwards to Salad mock: POST /transcribe
    7. Salad mock returns: {transcript: "Integration test transcript", word_count: 3, confidence_score: 0.99}
    8. Verify Platform returns 200 OK to Desktop Agent with transcript
    9. Desktop Agent generates embedding locally from transcript
    10. Desktop Agent submits embedding to /v1/insights (alignment computation)
  </steps>
  <expected>Complete flow from audio hash to alignment insight works seamlessly</expected>
  <cleanup>Stop Salad mock server, delete test tenant and relay_job</cleanup>
</test_case>

<test_case id="TC-RELAY-10" type="security" req_ref="REQ-RELAY-10">
  <description>Verify Salad API credentials never exposed to Desktop Agents</description>
  <steps>
    1. Review relay endpoint response bodies (all error and success cases)
    2. Verify SALAD_API_KEY never appears in:
       - HTTP response headers
       - HTTP response bodies
       - Error messages
       - Logs sent to client
    3. Verify only Platform backend code has access to SALAD_API_KEY (environment variable)
    4. Verify Desktop Agents only need their tenant API key (X-API-Key)
    5. Attempt to extract Salad credentials via timing attacks, error message analysis
    6. Verify no information leakage
  </steps>
  <expected>Salad API credentials remain server-side, never exposed to Desktop Agents</expected>
</test_case>

</test_plan>

<integration_points>

<integration id="INT-RELAY-01">
  <component>Authentication Middleware</component>
  <description>Relay endpoint depends on tenant authentication to validate API keys and inject tenant context</description>
  <contract>
    - Input: X-API-Key header from Desktop Agent request
    - Output: request.state.tenant_id (UUID)
    - Error: 401 if API key invalid, middleware blocks request before relay processing
  </contract>
  <related_spec>SPEC-AUTH</related_spec>
</integration>

<integration id="INT-RELAY-02">
  <component>Salad API (External Service)</component>
  <description>Platform forwards audio hashes to Salad's transcription API and retrieves text transcripts</description>
  <contract>
    - Endpoint: POST ${SALAD_API_URL}/transcribe
    - Request headers: {Authorization: Bearer ${SALAD_API_KEY}, X-Tenant-ID: tenant_id}
    - Request body: {audio_hash: string, metadata: object}
    - Response 200: {transcript: string, word_count: int, confidence_score: float, language_detected: string}
    - Response 400: Invalid audio hash
    - Response 401: Authentication failed
    - Response 429: Rate limit exceeded
    - Response 500: Internal server error
    - Timeout: 30 seconds
  </contract>
  <error_handling>
    - Timeout: Return 504 Gateway Timeout to Desktop Agent
    - 401: Log CRITICAL alert, return 502 (mask internal auth failure)
    - 500: Return 502 Bad Gateway
    - Network errors: Return 502 Bad Gateway
  </error_handling>
</integration>

<integration id="INT-RELAY-03">
  <component>Database (relay_jobs table)</component>
  <description>Relay requests are tracked in relay_jobs table for status queries and audit</description>
  <contract>
    - Table: relay_jobs (tenant_id, relay_job_id, audio_hash, status, transcript, error_code, created_at, completed_at)
    - Unique constraint: (tenant_id, audio_hash, DATE(created_at)) for deduplication
    - Status values: "pending", "processing", "completed", "failed"
    - Retention: 24 hours hot storage, then archive for 90 days
  </contract>
  <related_spec>SPEC-TENANT (tenant database isolation)</related_spec>
</integration>

<integration id="INT-RELAY-04">
  <component>Logging & Monitoring (Sentry, Metrics)</component>
  <description>Relay operations are logged and tracked for observability</description>
  <contract>
    - Logs: Structured JSON with {relay_job_id, tenant_id, status, duration_ms}
    - Metrics: relay_requests_total{status}, relay_duration_seconds{quantile}, salad_api_errors_total{status_code}
    - Errors: Sent to Sentry with tags {component: "relay", tenant_id, error_type}
    - Alerts: PagerDuty on Salad auth failures, timeout rate >10%
  </contract>
</integration>

</integration_points>

<compliance_mapping>

<compliance_requirement id="COMP-AUDIT-01">
  <regulation>SOC 2 Trust Services Criteria CC7.2 (Monitoring)</regulation>
  <requirement>System activities are monitored and anomalies are detected</requirement>
  <satisfied_by>
    - REQ-RELAY-04: Comprehensive logging of all relay requests with tenant_id
    - US-RELAY-04: Metrics tracking request volume, success rates, error types
    - Audit logs retained for 90 days for compliance review
  </satisfied_by>
</compliance_requirement>

<compliance_requirement id="COMP-PRIVACY-01">
  <regulation>GDPR Article 25 (Data Protection by Design)</regulation>
  <requirement>Implement appropriate technical measures to protect personal data</requirement>
  <satisfied_by>
    - REQ-RELAY-10: Tenant isolation prevents cross-tenant access to transcripts
    - Audio hashes are content-addressed (no PII in hash itself)
    - Transcripts stored only temporarily (24 hours) for caching, then purged
  </satisfied_by>
</compliance_requirement>

</compliance_mapping>

<open_questions>

<question id="Q-RELAY-01" priority="medium">
  <question_text>Should relay requests be asynchronous with callback URLs instead of synchronous blocking?</question_text>
  <context>Current design: Desktop Agent submits relay request, blocks waiting for transcript (synchronous). Alternative: Desktop Agent provides callback URL, Platform calls back when transcript ready (asynchronous).</context>
  <implications>
    - Synchronous: Simpler Desktop Agent logic, but connection must remain open for 5-30 seconds
    - Asynchronous: More resilient to network interruptions, but requires Desktop Agent to host callback endpoint
    - Recommendation: Start with synchronous (simpler), add async callbacks in Phase 2 if needed
  </implications>
  <decision_needed_by>Phase 6 implementation start (before relay endpoint development)</decision_needed_by>
</question>

<question id="Q-RELAY-02" priority="high">
  <question_text>What is Salad API's rate limit and pricing model?</question_text>
  <context>REQ-RELAY-07 implements deduplication to reduce Salad API calls. Need to understand: requests per minute limit, cost per transcription, quota management.</context>
  <implications>
    - Rate limits: Platform may need to implement queuing if limit is low (e.g., 10 req/min)
    - Pricing: Affects deduplication cache retention (longer cache = more cost savings)
    - Quota: Platform may need per-tenant transcription quotas to prevent abuse
  </implications>
  <decision_needed_by>Before Phase 6 implementation (need Salad API documentation)</decision_needed_by>
</question>

<question id="Q-RELAY-03" priority="low">
  <question_text>Should relay_jobs table be tenant-scoped (in tenant DB) or centralized (master DB)?</question_text>
  <context>Current design: relay_jobs in master DB (shared across tenants) with tenant_id column. Alternative: relay_jobs in each tenant's isolated database.</context>
  <implications>
    - Master DB: Easier cross-tenant monitoring, simpler queries for ops dashboards
    - Tenant DB: Better tenant isolation, but harder to aggregate metrics
    - Recommendation: Master DB (relay metadata does not contain sensitive PII, only audio_hash and status)
  </implications>
  <decision_needed_by>Phase 1 (database schema design)</decision_needed_by>
</question>

</open_questions>

</functional_spec>
