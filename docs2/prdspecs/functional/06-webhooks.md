<?xml version="1.0" encoding="UTF-8"?>
<functional_spec id="SPEC-WEBHOOK" version="1.0">

<metadata>
  <title>Entanglement API & Webhook Engine</title>
  <status>approved</status>
  <owner>Leapable Engineering Team</owner>
  <last_updated>2025-11-26</last_updated>
  <related_specs>
    <spec_ref>SPEC-ALIGN</spec_ref>
    <spec_ref>SPEC-TENANT</spec_ref>
    <spec_ref>SPEC-AUTH</spec_ref>
  </related_specs>
  <implements_prd_sections>
    <section>3.8 Entanglement Webhooks</section>
    <section>5.7 Webhook Security</section>
    <section>6.4 Event-Driven Integration</section>
  </implements_prd_sections>
</metadata>

<overview>
The Entanglement API & Webhook Engine enables real-time, event-driven integration between the Leapable Web Platform and external CRM/ATS systems. This specification defines how the platform delivers alignment insights, entanglement score changes, and policy compliance events to external systems via secure, reliable webhook notifications.

## What This Feature Accomplishes
The Webhook Engine provides a bidirectional event streaming system that:
1. Delivers alignment insights to CRM/ATS systems when entanglement scores cross configurable thresholds
2. Provides secure, signature-verified webhook endpoints for external systems to consume
3. Implements exponential backoff retry logic for resilient delivery in distributed systems
4. Enables real-time synchronization of entanglement events with external recruiting workflows

## Why It Exists
Traditional polling-based integrations introduce latency and inefficiency in recruiting workflows. The Webhook Engine solves critical problems:
1. **Real-time Recruiting Decisions**: Sales teams receive instant notifications when candidates achieve target alignment scores
2. **Workflow Automation**: CRM/ATS systems can trigger automated actions (interview scheduling, email campaigns) based on entanglement events
3. **Compliance Automation**: Policy violations trigger immediate notifications to compliance systems
4. **Reduced API Load**: Event-driven architecture eliminates the need for continuous polling, reducing API costs by 90%

## Who Benefits
- **CRM/ATS Administrators**: Configure webhook endpoints to receive alignment insights without custom development
- **Sales Teams**: Automated CRM updates enable faster candidate engagement when alignment scores improve
- **Platform Administrators**: Monitor webhook delivery success rates, retry metrics, and integration health
- **Integration Partners**: Signature verification ensures webhook authenticity and prevents spoofing attacks
- **Compliance Officers**: Real-time policy violation webhooks enable immediate remediation workflows

## Architectural Principles
1. **At-Least-Once Delivery**: Retry logic guarantees event delivery even during temporary CRM/ATS outages
2. **HMAC Signature Verification**: All webhook payloads include SHA-256 HMAC signatures for authenticity verification
3. **Exponential Backoff**: Failed deliveries retry with exponential delays (1s, 2s, 4s, 8s, 16s) up to 5 attempts
4. **Idempotency Keys**: Each webhook delivery includes a unique event_id enabling recipient deduplication
5. **Circuit Breaker Pattern**: Persistent endpoint failures trigger automatic disabling after 10 consecutive errors
6. **Dead Letter Queue**: Failed webhooks after max retries are stored in DLQ for manual replay
7. **Tenant Isolation**: Webhook configurations and secrets are stored in tenant-specific databases
</overview>

<user_stories>

<story id="US-WEBHOOK-01" priority="must-have">
  <narrative>
    As a CRM administrator
    I want to configure a webhook endpoint to receive alignment score updates
    So that our CRM automatically creates tasks when candidates exceed our alignment threshold
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am authenticated as an admin user with webhook_manage permission</given>
      <when>I submit a POST request to /v1/webhooks with url, events=['alignment.score.changed'], threshold_min=75</when>
      <then>
        - A webhook configuration record is created in my tenant's database
        - A webhook signing secret is generated using crypto.randomBytes(32)
        - The signing secret is returned ONCE in the response as webhook_secret (not stored in plaintext)
        - The webhook status is set to 'active'
        - A test webhook delivery is sent to the configured URL with event_type='webhook.test'
        - If test delivery succeeds (HTTP 200-299), webhook is marked 'active'
        - If test delivery fails, webhook is marked 'pending' and error message is returned
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I have an existing webhook configuration with status='active'</given>
      <when>I submit a PUT request to /v1/webhooks/{webhook_id} to update the URL</when>
      <then>
        - The webhook URL is updated in the database
        - A new test delivery is sent to the new URL
        - If test succeeds, webhook remains 'active'
        - If test fails, webhook is set to 'pending' and admin receives email notification
        - The signing secret remains unchanged (prevents breaking existing integrations)
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I have multiple webhook configurations for different event types</given>
      <when>I submit a GET request to /v1/webhooks</when>
      <then>
        - Response includes all webhook configurations for my tenant
        - Each webhook includes: id, url, events[], status, created_at, last_delivery_at, success_rate
        - The signing secret is NOT included in the response (security best practice)
        - Response includes pagination metadata (total_count, page, per_page)
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I need to regenerate the webhook signing secret (secret compromised)</given>
      <when>I submit a POST request to /v1/webhooks/{webhook_id}/rotate-secret</when>
      <then>
        - A new signing secret is generated using crypto.randomBytes(32)
        - The new secret is returned ONCE in the response
        - The old secret remains valid for 24 hours (grace period for migration)
        - Both secrets are accepted for signature verification during the grace period
        - After 24 hours, the old secret is deleted and only new secret is valid
        - An audit log entry is created with action='webhook_secret_rotated', admin_user_id
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-WEBHOOK-02" priority="must-have">
  <narrative>
    As a CRM system receiving webhook events
    I want to receive alignment score notifications when candidates cross my threshold
    So that our sales team can prioritize high-alignment candidates automatically
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>A webhook is configured with events=['alignment.score.changed'], threshold_min=75, status='active'</given>
      <when>An alignment analysis completes and a candidate's score changes from 68 to 82</when>
      <then>
        - The webhook delivery system enqueues an event with:
          - event_id: UUID v4 (idempotency key)
          - event_type: 'alignment.score.changed'
          - tenant_id: tenant UUID
          - timestamp: ISO 8601 UTC timestamp
          - data: { candidate_id, previous_score: 68, new_score: 82, tncs_domain, change_reason }
        - The event payload is serialized to JSON
        - An HMAC-SHA256 signature is computed: HMAC(webhook_secret, payload_json)
        - An HTTP POST request is sent to the webhook URL with headers:
          - Content-Type: application/json
          - X-Leapable-Signature: sha256={hex_signature}
          - X-Leapable-Event-Type: alignment.score.changed
          - X-Leapable-Event-Id: {event_id}
          - X-Leapable-Timestamp: {unix_timestamp}
        - The request has a 30-second timeout
        - If response is HTTP 200-299, delivery is marked 'succeeded'
        - If response is HTTP 4xx/5xx or timeout, exponential backoff retry is triggered
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>A candidate's alignment score changes from 82 to 79 (crosses threshold downward)</given>
      <when>The threshold_min is set to 80</when>
      <then>
        - A webhook event is still delivered (score crossed threshold in any direction)
        - The payload includes previous_score: 82, new_score: 79, threshold_crossed: 'downward'
        - CRM system can implement custom logic for downward vs upward crossings
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>Multiple candidates' scores change within 1 second (batch alignment analysis)</given>
      <when>5 candidates cross the alignment threshold simultaneously</when>
      <then>
        - Each candidate triggers a separate webhook event (no batching)
        - Events are delivered in parallel up to 10 concurrent requests per tenant
        - Each event has a unique event_id for idempotency
        - Delivery failures are retried independently (one failed delivery does not block others)
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>The webhook payload includes sensitive candidate data (name, email, document text)</given>
      <when>The webhook is configured with include_pii=false</when>
      <then>
        - Payload includes only candidate_id (UUID), not name/email
        - Payload includes alignment_score, tncs_domain, analysis_timestamp
        - CRM system must make a separate GET /v1/candidates/{id} API call to retrieve PII
        - This enables webhook endpoints to be hosted in lower-security environments
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-WEBHOOK-03" priority="must-have">
  <narrative>
    As a webhook recipient system
    I want failed webhook deliveries to be automatically retried with exponential backoff
    So that temporary network issues or service outages do not cause data loss
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>A webhook delivery fails with HTTP 503 Service Unavailable or connection timeout</given>
      <when>The initial delivery attempt fails</when>
      <then>
        - The delivery is marked 'failed_retry_pending' in the webhook_deliveries table
        - Retry attempt #1 is scheduled for 1 second later (2^0 seconds)
        - Retry attempt #2 is scheduled for 2 seconds after first retry (2^1 seconds)
        - Retry attempt #3 is scheduled for 4 seconds after second retry (2^2 seconds)
        - Retry attempt #4 is scheduled for 8 seconds after third retry (2^3 seconds)
        - Retry attempt #5 is scheduled for 16 seconds after fourth retry (2^4 seconds)
        - Each retry uses the same event_id and signature (idempotent delivery)
        - If any retry succeeds (HTTP 200-299), delivery is marked 'succeeded' and further retries are canceled
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>All 5 retry attempts fail (max retries exhausted)</given>
      <when>The final retry attempt fails</when>
      <then>
        - The delivery is marked 'failed_permanent' in the webhook_deliveries table
        - The webhook event is moved to the Dead Letter Queue (DLQ) with full payload and error context
        - An alert is sent to the platform operations team with: webhook_id, event_id, failure_reason, retry_count
        - The tenant admin receives an email notification: "Webhook delivery failed after 5 attempts. Event stored in DLQ."
        - The DLQ entry includes a 'replay' button in the admin dashboard to manually retry delivery
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>A webhook endpoint fails 10 consecutive deliveries across multiple events</given>
      <when>The 10th consecutive failure occurs</when>
      <then>
        - The webhook configuration status is automatically set to 'circuit_breaker_open'
        - No further deliveries are attempted for this webhook for 5 minutes (cooldown period)
        - The tenant admin receives an email: "Webhook endpoint {url} has been automatically disabled due to persistent failures."
        - After the 5-minute cooldown, a test delivery is sent automatically
        - If test succeeds, status is set back to 'active' and normal deliveries resume
        - If test fails, cooldown extends to 15 minutes and repeats up to 3 times before requiring manual re-enable
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>A webhook delivery fails with HTTP 410 Gone or HTTP 404 Not Found</given>
      <when>The recipient endpoint returns a permanent error code</when>
      <then>
        - No retries are attempted (permanent failure detected)
        - The webhook status is immediately set to 'endpoint_not_found'
        - The tenant admin receives an email with the HTTP status code and response body
        - The admin must update the webhook URL or delete the configuration
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-WEBHOOK-04" priority="must-have">
  <narrative>
    As a platform administrator
    I want to monitor webhook delivery success rates and retry metrics
    So that I can proactively identify and resolve integration issues
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am authenticated as a platform admin</given>
      <when>I navigate to the Webhook Monitoring Dashboard at /admin/webhooks/metrics</when>
      <then>
        - I see a table of all active webhooks across all tenants with columns:
          - Tenant Name
          - Webhook URL (masked except last 10 chars for security)
          - Event Types
          - Total Deliveries (last 24h)
          - Success Rate (%) (last 24h)
          - Average Retry Count
          - Current Status (active, pending, circuit_breaker_open, disabled)
          - Last Delivery Timestamp
        - I can filter by status, tenant, success_rate < threshold
        - I can click on a webhook to see detailed delivery logs
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I click on a specific webhook to view detailed logs</given>
      <when>The detail page loads</when>
      <then>
        - I see a chronological list of recent deliveries (last 100) with:
          - Event ID
          - Event Type
          - Delivery Timestamp
          - HTTP Status Code
          - Response Body (first 500 chars)
          - Retry Count
          - Total Delivery Time (ms)
        - I can replay failed deliveries by clicking "Retry Now"
        - I can view the full request payload and response headers for debugging
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>A webhook has success_rate < 80% over the last 24 hours</given>
      <when>The monitoring system runs its hourly check</when>
      <then>
        - An alert is sent to the platform operations Slack channel
        - The alert includes: tenant_name, webhook_url, success_rate, failure_count, common_error_message
        - The tenant admin receives an email notification with troubleshooting tips
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I need to analyze webhook performance trends over time</given>
      <when>I view the Webhook Analytics Dashboard</when>
      <then>
        - I see time-series graphs (last 7 days) showing:
          - Total webhook deliveries per day
          - Success rate % over time
          - Average delivery latency (p50, p95, p99)
          - Retry rate over time
        - I can export metrics as CSV for further analysis
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-WEBHOOK-05" priority="must-have">
  <narrative>
    As a webhook recipient system
    I want to verify webhook authenticity using HMAC signatures
    So that I can prevent spoofed webhook attacks and ensure data integrity
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I receive a webhook POST request from Leapable</given>
      <when>I need to verify the request is authentic and unmodified</when>
      <then>
        - I extract the X-Leapable-Signature header (format: sha256={hex_signature})
        - I extract the request body as raw bytes (before JSON parsing)
        - I compute HMAC-SHA256(webhook_secret, request_body_bytes)
        - I compare my computed signature with the provided signature using constant-time comparison
        - If signatures match, I process the webhook event
        - If signatures do not match, I return HTTP 401 Unauthorized and log the failed verification
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I am implementing webhook signature verification in Python</given>
      <when>I follow the Leapable webhook documentation</when>
      <then>
        - The documentation provides a code example:
          ```python
          import hmac
          import hashlib

          def verify_webhook_signature(webhook_secret: str, payload: bytes, signature_header: str) -> bool:
              expected_signature = hmac.new(
                  webhook_secret.encode('utf-8'),
                  payload,
                  hashlib.sha256
              ).hexdigest()

              # Extract signature from header (format: sha256=abcdef...)
              provided_signature = signature_header.split('sha256=')[1]

              # Use constant-time comparison to prevent timing attacks
              return hmac.compare_digest(expected_signature, provided_signature)
          ```
        - Similar examples are provided for Node.js, Ruby, Go, and Java
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>A malicious actor attempts to send a spoofed webhook with a forged signature</given>
      <when>The recipient system verifies the signature</when>
      <then>
        - The signature verification fails (attacker does not have the webhook_secret)
        - The recipient system returns HTTP 401 Unauthorized
        - The recipient system logs the failed attempt with source IP and timestamp
        - Leapable monitoring does NOT log this as a failed delivery (request never came from Leapable)
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I am rotating webhook secrets due to security policy (90-day rotation)</given>
      <when>I call POST /v1/webhooks/{webhook_id}/rotate-secret</when>
      <then>
        - For the next 24 hours, my recipient system must accept BOTH the old and new secrets
        - I update my webhook verification code to check both secrets during the grace period
        - After 24 hours, I remove the old secret from my verification logic
        - This grace period prevents webhook delivery failures during secret rotation
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-WEBHOOK-06" priority="should-have">
  <narrative>
    As a tenant administrator
    I want to receive webhook events for policy compliance violations
    So that our compliance team can immediately investigate alignment issues
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>A webhook is configured with events=['policy.violation.detected']</given>
      <when>An alignment analysis detects prohibited keywords (e.g., discrimination terms) in a candidate's document</when>
      <then>
        - A webhook event is delivered with:
          - event_type: 'policy.violation.detected'
          - data: { candidate_id, violation_type: 'prohibited_keyword', keyword_matched, document_id, severity: 'high' }
        - The webhook is delivered within 1 second of violation detection
        - Compliance team receives immediate notification in their case management system
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>A company's TNCS is updated with new required skills</given>
      <when>Existing candidates' alignment scores drop below the company threshold due to the TNCS update</when>
      <then>
        - A batch webhook event is delivered with:
          - event_type: 'policy.compliance.batch_change'
          - data: { tncs_update_id, affected_candidate_count, candidates: [{ id, old_score, new_score }] }
        - This enables bulk updates in the CRM without triggering 1000s of individual webhooks
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-WEBHOOK-07" priority="should-have">
  <narrative>
    As an integration partner building a Leapable CRM plugin
    I want to test webhook integrations in a sandbox environment
    So that I can validate my integration without affecting production data
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I have a development tenant account with api_environment='sandbox'</given>
      <when>I configure a webhook endpoint in sandbox mode</when>
      <then>
        - All webhook deliveries include header X-Leapable-Environment: sandbox
        - I can trigger test webhook events manually via POST /v1/webhooks/{webhook_id}/test
        - Test events include realistic sample data (not production data)
        - Sandbox webhooks are rate-limited to 100 deliveries/hour (prevent abuse)
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I am debugging webhook signature verification issues</given>
      <when>I send a test webhook delivery</when>
      <then>
        - The webhook detail page shows the exact signature computation steps:
          - Raw payload bytes (hex encoded)
          - Webhook secret (masked except first 4 and last 4 chars)
          - Computed HMAC-SHA256 signature
        - This enables me to compare with my local signature computation for debugging
      </then>
    </criterion>
  </acceptance_criteria>
</story>

</user_stories>

<requirements>

<requirement id="REQ-WEBHOOK-01" story_ref="US-WEBHOOK-01" priority="must">
  <description>Webhook configurations must be stored in tenant-specific databases with HTTPS-only URL validation</description>
  <rationale>Tenant isolation ensures webhook secrets cannot be accessed across tenants; HTTPS prevents man-in-the-middle attacks</rationale>
  <technical_notes>
    - URL validation regex: ^https://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$
    - Reject http:// URLs, localhost, internal IP addresses (10.x, 172.16.x, 192.168.x)
    - Store webhook_secret_hash (SHA-256) not plaintext secret in database
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-02" story_ref="US-WEBHOOK-02" priority="must">
  <description>Webhook payloads must include HMAC-SHA256 signatures using tenant-specific signing secrets</description>
  <rationale>HMAC signatures enable recipients to verify authenticity and detect payload tampering</rationale>
  <technical_notes>
    - Signature computation: HMAC-SHA256(webhook_secret, json_payload_bytes)
    - Include X-Leapable-Signature header with format: sha256={hex_signature}
    - Include X-Leapable-Timestamp header for replay attack prevention
    - Recipients should reject webhooks with timestamps > 5 minutes old
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-03" story_ref="US-WEBHOOK-03" priority="must">
  <description>Failed webhook deliveries must retry with exponential backoff: 1s, 2s, 4s, 8s, 16s (max 5 attempts)</description>
  <rationale>Exponential backoff prevents overwhelming recipient systems during outages while ensuring eventual delivery</rationale>
  <technical_notes>
    - Use background job queue (e.g., Celery, Bull) for retry scheduling
    - Store retry_count, last_retry_at, next_retry_at in webhook_deliveries table
    - Implement jitter (±20% random variation) to prevent thundering herd
    - Cancel retries if webhook is manually disabled during retry window
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-04" story_ref="US-WEBHOOK-03" priority="must">
  <description>Webhooks with 10 consecutive failed deliveries must trigger circuit breaker (auto-disable for 5 minutes)</description>
  <rationale>Circuit breaker prevents wasting resources on persistently failing endpoints and reduces alert fatigue</rationale>
  <technical_notes>
    - Track consecutive_failure_count in webhook_configurations table
    - Reset consecutive_failure_count to 0 on first successful delivery
    - Increment consecutive_failure_count on each failure (regardless of retry outcome)
    - When consecutive_failure_count >= 10, set status='circuit_breaker_open', circuit_breaker_until=now+5min
    - After cooldown, send test webhook; if succeeds, reopen circuit automatically
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-05" story_ref="US-WEBHOOK-04" priority="must">
  <description>Webhook delivery metrics must be stored for 30 days with per-event granularity</description>
  <rationale>Detailed metrics enable debugging integration issues and calculating SLAs</rationale>
  <technical_notes>
    - Store in webhook_deliveries table: event_id, webhook_id, delivered_at, http_status, response_body (truncated to 1KB), delivery_duration_ms, retry_count
    - Index on (webhook_id, delivered_at DESC) for efficient dashboard queries
    - Partition table by month for efficient 30-day retention cleanup
    - Store aggregate metrics (success_rate, avg_retry_count) in webhook_configurations table for quick dashboard loading
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-06" story_ref="US-WEBHOOK-05" priority="must">
  <description>Webhook signature verification must use constant-time comparison to prevent timing attacks</description>
  <rationale>Timing attacks can reveal signature bytes through response time analysis</rationale>
  <technical_notes>
    - Use hmac.compare_digest() in Python, crypto.timingSafeEqual() in Node.js
    - Never use string equality (==) for signature comparison
    - Document this requirement prominently in webhook integration guides
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-07" story_ref="US-WEBHOOK-02" priority="must">
  <description>Webhook events must include unique event_id (UUID v4) for idempotent delivery</description>
  <rationale>Recipients can use event_id to deduplicate webhook deliveries during retries</rationale>
  <technical_notes>
    - Generate event_id when webhook event is first enqueued (not on each retry)
    - Include event_id in X-Leapable-Event-Id header and in JSON payload
    - Recommend recipients store processed event_ids in a cache (e.g., Redis) with 24-hour TTL
    - If duplicate event_id is received, return HTTP 200 (already processed) without re-processing
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-08" story_ref="US-WEBHOOK-02" priority="should">
  <description>Webhook delivery must respect per-tenant rate limits (10 concurrent requests, 1000 deliveries/hour)</description>
  <rationale>Rate limits prevent individual tenants from overwhelming recipient systems or platform resources</rationale>
  <technical_notes>
    - Implement token bucket algorithm with refill_rate=1000/hour, bucket_size=10
    - Queue excess webhook events for delivery when rate limit window resets
    - Return HTTP 429 Too Many Requests if event queue exceeds 10,000 pending deliveries
    - Alert operations team if any tenant hits rate limits (may indicate configuration error)
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-09" story_ref="US-WEBHOOK-06" priority="should">
  <description>Webhook events must support filtering by event_type and configurable threshold values</description>
  <rationale>Reduces noise by only delivering events matching tenant-specified criteria</rationale>
  <technical_notes>
    - Support event_types: alignment.score.changed, policy.violation.detected, tncs.updated, candidate.created
    - Support filters: threshold_min (int 0-100), threshold_max (int 0-100), tncs_domains[] (array of UUIDs)
    - Evaluate filters before enqueuing webhook event (not during delivery) for efficiency
    - Document all available event types and filter options in API documentation
  </technical_notes>
</requirement>

<requirement id="REQ-WEBHOOK-10" story_ref="US-WEBHOOK-01" priority="should">
  <description>Webhook secret rotation must support 24-hour grace period with dual-secret validation</description>
  <rationale>Grace period allows recipients to update their verification code without downtime</rationale>
  <technical_notes>
    - Store both webhook_secret_current and webhook_secret_previous in database
    - Set webhook_secret_previous_expires_at = now + 24 hours during rotation
    - Signature computation uses webhook_secret_current
    - Verification documentation instructs recipients to try both secrets during migration
    - After expiration, set webhook_secret_previous = NULL
  </technical_notes>
</requirement>

</requirements>

<edge_cases>

<edge_case id="EC-WEBHOOK-01" req_ref="REQ-WEBHOOK-03">
  <scenario>CRM endpoint returns HTTP 500 Internal Server Error on first attempt, then HTTP 200 on retry #2</scenario>
  <expected_behavior>
    - First delivery fails, retry #1 scheduled for 1 second later
    - Retry #1 fails, retry #2 scheduled for 2 seconds later
    - Retry #2 succeeds, delivery marked 'succeeded'
    - Retries #3, #4, #5 are canceled (no further attempts)
    - Total delivery attempts: 3 (initial + 2 retries)
    - Webhook consecutive_failure_count is reset to 0
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-02" req_ref="REQ-WEBHOOK-02">
  <scenario>Webhook signature verification fails because recipient parsed JSON and re-serialized (changing whitespace)</scenario>
  <expected_behavior>
    - Recipient must compute HMAC signature on raw request body bytes BEFORE JSON parsing
    - Documentation must include prominent warning: "Verify signature before parsing JSON"
    - Code examples show: signature_valid = verify_signature(request.body.raw, signature_header)
    - If recipient parses JSON first, whitespace differences will cause signature mismatch
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-03" req_ref="REQ-WEBHOOK-03">
  <scenario>Webhook endpoint is behind a load balancer that returns HTTP 503 during rolling deployment</scenario>
  <expected_behavior>
    - HTTP 503 is treated as a transient error (triggers retry)
    - Exponential backoff retry logic is applied: 1s, 2s, 4s, 8s, 16s
    - If rolling deployment completes within 31 seconds (total retry window), delivery succeeds
    - This is expected behavior; no alerts are triggered for temporary 503 errors
    - If all 5 retries fail, event moves to DLQ and admin is notified
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-04" req_ref="REQ-WEBHOOK-07">
  <scenario>Recipient processes webhook event successfully but their response times out before sending HTTP 200</scenario>
  <expected_behavior>
    - Leapable treats this as a failed delivery (no HTTP 200 received) and triggers retry
    - Recipient receives duplicate webhook with same event_id
    - Recipient checks their event_id cache, sees event already processed, returns HTTP 200 immediately without re-processing
    - This demonstrates why idempotency keys (event_id) are critical for webhook reliability
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-05" req_ref="REQ-WEBHOOK-04">
  <scenario>Webhook circuit breaker opens after 10 failures, but recipient fixes their endpoint during the 5-minute cooldown</scenario>
  <expected_behavior>
    - Circuit breaker remains open until cooldown expires (5 minutes)
    - Webhook events occurring during cooldown are queued but NOT delivered
    - After 5 minutes, Leapable sends a test webhook automatically
    - If test succeeds, circuit breaker closes and queued events are delivered
    - If test fails, circuit breaker extends cooldown to 15 minutes
    - Queued events are delivered with original event_id and timestamps (not marked as retries)
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-06" req_ref="REQ-WEBHOOK-02">
  <scenario>Tenant configures webhook URL to a localhost address (http://localhost:3000/webhooks) during development</scenario>
  <expected_behavior>
    - Webhook creation fails with HTTP 400 Bad Request
    - Error message: "Webhook URL must be a publicly accessible HTTPS endpoint. Localhost and internal IP addresses are not allowed."
    - Suggestion: "For local testing, use a tunnel service like ngrok to expose your local endpoint."
    - This prevents SSRF attacks and accidental misconfigurations
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-07" req_ref="REQ-WEBHOOK-08">
  <scenario>Tenant's batch alignment job processes 5,000 candidates, all crossing the alignment threshold simultaneously</scenario>
  <expected_behavior>
    - 5,000 webhook events are enqueued immediately
    - Delivery begins at 10 concurrent requests (per-tenant limit)
    - Rate limiter allows 1000 deliveries in first hour
    - Remaining 4,000 events are queued for delivery in hours 2-5
    - No webhook events are dropped; all are eventually delivered
    - Platform operations receives alert: "Tenant {id} has 4,000 webhook events queued (threshold: 1,000)"
    - Alert enables proactive capacity planning and investigation of potential bugs (e.g., infinite loop generating events)
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-08" req_ref="REQ-WEBHOOK-05">
  <scenario>Malicious actor captures a valid webhook payload and signature, then replays it 10 minutes later</scenario>
  <expected_behavior>
    - Recipient extracts X-Leapable-Timestamp header (Unix timestamp)
    - Recipient compares with current time: timestamp_age = now - webhook_timestamp
    - If timestamp_age > 300 seconds (5 minutes), recipient rejects webhook with HTTP 401
    - Error message: "Webhook timestamp is too old. Possible replay attack."
    - This prevents replay attacks even if signature is valid
    - Leapable documentation must recommend implementing timestamp validation
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-09" req_ref="REQ-WEBHOOK-01">
  <scenario>Tenant creates webhook, then deletes their account (tenant off-boarding)</scenario>
  <expected_behavior>
    - Tenant deletion job marks all webhook configurations as status='deleted'
    - All pending webhook deliveries for that tenant are canceled
    - Webhook delivery workers check webhook status before each delivery attempt
    - DLQ entries for deleted tenants are retained for 90 days (audit trail) then purged
    - No webhook deliveries are attempted after tenant deletion (prevents data leakage to old endpoints)
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-10" req_ref="REQ-WEBHOOK-10">
  <scenario>Tenant rotates webhook secret, but forgets to update their recipient verification code within 24 hours</scenario>
  <expected_behavior>
    - For 24 hours, both old and new secrets are valid
    - After 24 hours, webhook_secret_previous is deleted
    - Next webhook delivery uses only webhook_secret_current
    - Recipient verification fails (still using old secret)
    - Webhook delivery fails, retry logic is triggered
    - After 5 failed retries, tenant admin receives email: "Webhook deliveries failing. Did you update your verification code after secret rotation?"
    - Admin must either: (1) Update recipient code to use new secret, or (2) Rotate secret again to get a new 24-hour window
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-11" req_ref="REQ-WEBHOOK-09">
  <scenario>Tenant configures webhook with threshold_min=75 and threshold_max=85, then a candidate's score jumps from 70 to 90</scenario>
  <expected_behavior>
    - Webhook filter evaluates: 75 <= 90 <= 85 → FALSE (score exceeds threshold_max)
    - Webhook event is NOT delivered (outside configured range)
    - This enables "alert me only for mid-tier candidates" use cases
    - If tenant wants all scores above 75, they should set threshold_max=100 (or omit it)
  </expected_behavior>
</edge_case>

<edge_case id="EC-WEBHOOK-12" req_ref="REQ-WEBHOOK-03">
  <scenario>Webhook delivery worker crashes mid-retry, losing in-memory retry state</scenario>
  <expected_behavior>
    - All retry state is persisted in webhook_deliveries database table (not in-memory)
    - Fields: retry_count, last_retry_at, next_retry_at, status='failed_retry_pending'
    - When worker restarts, it queries database for deliveries with next_retry_at <= now
    - Crashed deliveries are picked up by new worker within 10 seconds (worker poll interval)
    - No deliveries are lost due to worker failures (at-least-once delivery guarantee)
  </expected_behavior>
</edge_case>

</edge_cases>

<error_states>

<error id="ERR-WEBHOOK-01" http_code="400">
  <condition>Webhook URL validation fails (not HTTPS, localhost, or malformed URL)</condition>
  <message>Invalid webhook URL. Must be a publicly accessible HTTPS endpoint.</message>
  <recovery>
    - Display specific validation error (e.g., "URL must start with https://", "Localhost URLs not allowed")
    - Show example valid URL: https://api.example.com/webhooks/leapable
    - Link to documentation on webhook URL requirements
  </recovery>
</error>

<error id="ERR-WEBHOOK-02" http_code="401">
  <condition>Webhook signature verification fails on recipient side</condition>
  <message>Webhook signature verification failed. The request may have been tampered with or the webhook secret is incorrect.</message>
  <recovery>
    - Recipient should log failed verification with: timestamp, signature_header, computed_signature, request_body_hash
    - Recipient should verify they are using the correct webhook_secret (check for recent secret rotation)
    - Recipient should verify signature computation on raw bytes BEFORE JSON parsing
    - If persistent, contact Leapable support with webhook_id for investigation
  </recovery>
</error>

<error id="ERR-WEBHOOK-03" http_code="404">
  <condition>GET /v1/webhooks/{webhook_id} but webhook_id does not exist in tenant's database</condition>
  <message>Webhook configuration not found.</message>
  <recovery>
    - Verify webhook_id is correct (typo in UUID?)
    - Check if webhook was deleted by another admin user
    - List all webhooks with GET /v1/webhooks to confirm webhook_id
  </recovery>
</error>

<error id="ERR-WEBHOOK-04" http_code="409">
  <condition>Tenant attempts to create more than 10 webhook configurations (per-tenant limit)</condition>
  <message>Maximum webhook limit reached (10 per tenant). Delete an existing webhook before creating a new one.</message>
  <recovery>
    - Display list of existing webhooks with usage statistics (deliveries, success rate)
    - Allow admin to delete unused or low-performing webhooks
    - For Enterprise customers, offer to increase limit via support ticket
  </recovery>
</error>

<error id="ERR-WEBHOOK-05" http_code="422">
  <condition>Webhook test delivery fails during creation (recipient endpoint returns non-2xx status)</condition>
  <message>Webhook test delivery failed. Endpoint returned HTTP {status_code}: {response_body}</message>
  <recovery>
    - Webhook is created with status='pending' (not active)
    - Admin must verify endpoint is accessible and returns HTTP 200 for test events
    - Admin can manually retry test delivery via POST /v1/webhooks/{webhook_id}/test
    - Once test succeeds, webhook is automatically activated
  </recovery>
</error>

<error id="ERR-WEBHOOK-06" http_code="429">
  <condition>Tenant exceeds webhook delivery rate limit (1000/hour)</condition>
  <message>Webhook delivery rate limit exceeded. Events are queued for delivery when rate limit resets.</message>
  <recovery>
    - Webhook events are queued, not dropped
    - Admin dashboard shows queue depth and estimated delivery time
    - If queue depth > 10,000, contact support to investigate potential bug (infinite loop?)
    - For Enterprise customers, offer to increase rate limit via support ticket
  </recovery>
</error>

<error id="ERR-WEBHOOK-07" http_code="500">
  <condition>Webhook delivery worker fails to enqueue event due to internal error</condition>
  <message>Internal server error while processing webhook event.</message>
  <recovery>
    - Error is logged with full stack trace and context (event data, tenant_id, webhook_id)
    - Operations team receives alert via PagerDuty
    - Event is automatically retried after 1 minute (separate from webhook delivery retries)
    - If event enqueue fails 3 times, event is moved to DLQ for manual investigation
  </recovery>
</error>

<error id="ERR-WEBHOOK-08" http_code="503">
  <condition>Webhook delivery queue is at capacity (100,000+ pending deliveries platform-wide)</condition>
  <message>Webhook delivery system is temporarily overloaded. Your event has been queued and will be delivered shortly.</message>
  <recovery>
    - New webhook events are accepted but queued with lower priority
    - Platform scales webhook delivery workers horizontally (auto-scaling)
    - Operations team investigates root cause (DDoS? Bug causing event flood?)
    - SLA: Events will be delivered within 1 hour during overload conditions
  </recovery>
</error>

</error_states>

<test_plan>

<test_case id="TC-WEBHOOK-01" type="unit" req_ref="REQ-WEBHOOK-02">
  <description>HMAC-SHA256 signature computation produces consistent, verifiable signatures</description>
  <inputs>
    - webhook_secret = "test_secret_key_12345"
    - payload = {"event_type": "alignment.score.changed", "data": {"candidate_id": "abc", "new_score": 85}}
    - serialized_payload = JSON.stringify(payload) (no extra whitespace)
  </inputs>
  <expected>
    - Signature computation: HMAC-SHA256(webhook_secret, serialized_payload)
    - Expected signature (hex): deterministic value computed by test
    - Verification: hmac.compare_digest(computed_signature, expected_signature) returns True
    - Test with different payloads to ensure signature changes
  </expected>
</test_case>

<test_case id="TC-WEBHOOK-02" type="unit" req_ref="REQ-WEBHOOK-03">
  <description>Exponential backoff retry schedule computes correct delay times</description>
  <inputs>
    - retry_count = 0, 1, 2, 3, 4 (iterations)
    - base_delay = 1 second
  </inputs>
  <expected>
    - retry_count=0 → next_retry_delay = 1s (2^0)
    - retry_count=1 → next_retry_delay = 2s (2^1)
    - retry_count=2 → next_retry_delay = 4s (2^2)
    - retry_count=3 → next_retry_delay = 8s (2^3)
    - retry_count=4 → next_retry_delay = 16s (2^4)
    - retry_count=5 → no retry (max retries exhausted)
  </expected>
</test_case>

<test_case id="TC-WEBHOOK-03" type="integration" req_ref="REQ-WEBHOOK-01">
  <description>Webhook creation validates HTTPS URLs and rejects insecure endpoints</description>
  <steps>
    1. POST /v1/webhooks with url="https://api.example.com/webhooks" → Expect HTTP 201
    2. POST /v1/webhooks with url="http://api.example.com/webhooks" → Expect HTTP 400 (not HTTPS)
    3. POST /v1/webhooks with url="https://localhost/webhooks" → Expect HTTP 400 (localhost)
    4. POST /v1/webhooks with url="https://192.168.1.100/webhooks" → Expect HTTP 400 (internal IP)
    5. POST /v1/webhooks with url="not-a-url" → Expect HTTP 400 (malformed URL)
  </steps>
  <expected>All validation rules enforced correctly</expected>
</test_case>

<test_case id="TC-WEBHOOK-04" type="integration" req_ref="REQ-WEBHOOK-03">
  <description>Failed webhook delivery triggers retry with exponential backoff</description>
  <steps>
    1. Create webhook configuration pointing to mock HTTP server
    2. Configure mock server to return HTTP 503 for first 2 requests, then HTTP 200
    3. Trigger alignment.score.changed event
    4. Observe webhook delivery attempts:
       - Attempt 1 at T+0s → HTTP 503 (fail)
       - Attempt 2 at T+1s → HTTP 503 (fail)
       - Attempt 3 at T+3s → HTTP 200 (success)
    5. Verify delivery status = 'succeeded', retry_count = 2
    6. Verify no further retry attempts after success
  </steps>
  <expected>Retry logic works as specified; delivery eventually succeeds</expected>
</test_case>

<test_case id="TC-WEBHOOK-05" type="integration" req_ref="REQ-WEBHOOK-04">
  <description>Circuit breaker opens after 10 consecutive failures</description>
  <steps>
    1. Create webhook configuration pointing to mock HTTP server
    2. Configure mock server to always return HTTP 500
    3. Trigger 10 different alignment events
    4. Verify each event fails after 5 retry attempts
    5. After 10th event failure, verify webhook status = 'circuit_breaker_open'
    6. Trigger 11th event → verify NO delivery attempt (circuit open)
    7. Wait 5 minutes (cooldown period)
    8. Verify system sends test webhook automatically
    9. If test fails, verify cooldown extends to 15 minutes
  </steps>
  <expected>Circuit breaker prevents wasting resources on failing endpoint</expected>
</test_case>

<test_case id="TC-WEBHOOK-06" type="integration" req_ref="REQ-WEBHOOK-07">
  <description>Duplicate webhook deliveries with same event_id are idempotent</description>
  <steps>
    1. Create webhook configuration pointing to mock HTTP server
    2. Configure mock server to track received event_ids in a set
    3. Trigger alignment event → webhook delivered with event_id="abc123"
    4. Simulate retry by manually triggering delivery again with same event_id
    5. Mock server receives duplicate event_id="abc123"
    6. Mock server returns HTTP 200 without re-processing (idempotent)
    7. Verify mock server's business logic only executed once
  </steps>
  <expected>Idempotency keys prevent duplicate processing</expected>
</test_case>

<test_case id="TC-WEBHOOK-07" type="integration" req_ref="REQ-WEBHOOK-05">
  <description>Webhook signature verification detects tampered payloads</description>
  <steps>
    1. Create webhook configuration and capture webhook_secret
    2. Trigger alignment event → webhook delivered to mock server
    3. Mock server extracts X-Leapable-Signature and payload
    4. Mock server computes expected signature using webhook_secret
    5. Verify computed signature matches provided signature → Test PASS
    6. Modify payload (change new_score from 85 to 90)
    7. Recompute signature with tampered payload
    8. Verify computed signature DOES NOT match provided signature → Test PASS
  </steps>
  <expected>Signature verification detects payload tampering</expected>
</test_case>

<test_case id="TC-WEBHOOK-08" type="integration" req_ref="REQ-WEBHOOK-10">
  <description>Webhook secret rotation supports 24-hour grace period</description>
  <steps>
    1. Create webhook configuration → capture webhook_secret_v1
    2. POST /v1/webhooks/{id}/rotate-secret → capture webhook_secret_v2
    3. Trigger alignment event immediately after rotation
    4. Verify webhook signature uses webhook_secret_v2 (new secret)
    5. Mock server verifies signature with webhook_secret_v1 → should FAIL
    6. Mock server verifies signature with webhook_secret_v2 → should SUCCEED
    7. Wait 23 hours, trigger another event
    8. Mock server can still verify with webhook_secret_v1 (grace period) → SUCCEED
    9. Wait until 25 hours after rotation, trigger event
    10. Mock server attempts to verify with webhook_secret_v1 → should FAIL (expired)
  </steps>
  <expected>Grace period allows seamless migration without downtime</expected>
</test_case>

<test_case id="TC-WEBHOOK-09" type="e2e" story_ref="US-WEBHOOK-02">
  <description>End-to-end webhook delivery for alignment score change</description>
  <steps>
    1. Create tenant with admin user
    2. Upload company TNCS document
    3. Configure webhook: POST /v1/webhooks with url=mock_server, events=['alignment.score.changed'], threshold_min=75
    4. Upload candidate document with initial alignment score = 68 (below threshold)
    5. Verify NO webhook delivered (below threshold)
    6. Update candidate document to improve alignment → new score = 82 (above threshold)
    7. Verify webhook delivered within 5 seconds with:
       - event_type = 'alignment.score.changed'
       - data.previous_score = 68
       - data.new_score = 82
       - data.threshold_crossed = 'upward'
       - X-Leapable-Signature header present and valid
       - X-Leapable-Event-Id header present
    8. Verify mock server returns HTTP 200
    9. Verify webhook delivery status = 'succeeded' in dashboard
  </steps>
  <expected>Complete alignment-to-webhook flow works end-to-end</expected>
</test_case>

<test_case id="TC-WEBHOOK-10" type="performance" req_ref="REQ-WEBHOOK-08">
  <description>Webhook delivery respects rate limits and concurrency constraints</description>
  <steps>
    1. Create webhook configuration for tenant
    2. Generate 1500 alignment.score.changed events simultaneously (via batch job)
    3. Monitor webhook delivery behavior:
       - Verify max 10 concurrent HTTP requests to recipient at any time
       - Verify first 1000 events delivered within 60 minutes
       - Verify remaining 500 events queued for hour 2
    4. Verify no events are dropped (all 1500 eventually delivered)
    5. Verify recipient endpoint not overwhelmed (no 429 or 503 errors from recipient)
  </steps>
  <expected>Rate limiting protects both platform and recipient from overload</expected>
</test_case>

<test_case id="TC-WEBHOOK-11" type="security" req_ref="REQ-WEBHOOK-06">
  <description>Webhook signature verification uses constant-time comparison</description>
  <steps>
    1. Implement signature verification with both constant-time and naive comparison
    2. Generate 1000 webhook signatures with varying content
    3. Measure verification time for correct signatures (all bytes match)
    4. Measure verification time for incorrect signatures (first byte differs)
    5. For naive comparison: expect measurable time difference (early exit optimization)
    6. For constant-time comparison: expect identical average time regardless of match position
    7. Verify production code uses constant-time comparison (hmac.compare_digest)
  </steps>
  <expected>Constant-time comparison prevents timing attacks on signature verification</expected>
</test_case>

<test_case id="TC-WEBHOOK-12" type="integration" req_ref="REQ-WEBHOOK-09">
  <description>Webhook event filtering applies threshold and event type filters correctly</description>
  <steps>
    1. Create webhook with events=['alignment.score.changed'], threshold_min=70, threshold_max=90
    2. Trigger events with candidate scores: 65, 75, 85, 95
    3. Verify webhook delivered for scores: 75 (in range), 85 (in range)
    4. Verify webhook NOT delivered for scores: 65 (below min), 95 (above max)
    5. Create second webhook with events=['policy.violation.detected']
    6. Trigger alignment.score.changed event → verify NOT delivered to second webhook
    7. Trigger policy.violation.detected event → verify delivered to second webhook only
  </steps>
  <expected>Filters reduce noise by only delivering relevant events to each webhook</expected>
</test_case>

</test_plan>

</functional_spec>
