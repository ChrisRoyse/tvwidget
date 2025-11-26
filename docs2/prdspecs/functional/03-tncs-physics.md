<?xml version="1.0" encoding="UTF-8"?>
<functional_spec id="SPEC-TNCS" version="1.0">

<metadata>
  <title>True North Constellation System (TNCS) Physics Engine</title>
  <status>approved</status>
  <owner>Leapable Engineering Team</owner>
  <last_updated>2025-11-26</last_updated>
  <related_specs>
    <spec_ref>SPEC-EMBED</spec_ref>
    <spec_ref>SPEC-TENANT</spec_ref>
    <spec_ref>SPEC-DASH</spec_ref>
  </related_specs>
  <implements_prd_sections>
    <section>7.0 True North Constellation System</section>
    <section>7.1 Orbital Mechanics Model</section>
    <section>6.2.5 North Star Composite Generation</section>
  </implements_prd_sections>
</metadata>

<overview>
The True North Constellation System (TNCS) Physics Engine is the core mathematical framework that transforms semantic vector embeddings into orbital mechanics visualizations, enabling intuitive understanding of organizational alignment. This system uses physics-based metaphors—cosine similarity as gravitational pull, alignment scores as orbital distance, and temporal changes as orbital velocity—to quantify how closely employee communications align with company mission, vision, and values.

## What This Feature Accomplishes
The TNCS Physics Engine computes alignment scores between employee communication embeddings and the organization's North Star composite vector, translating abstract 768-dimensional cosine similarities into tangible orbital physics metrics. Each employee or org unit is represented as a "planet" orbiting the company's "North Star," with orbital distance indicating alignment strength, orbital velocity showing alignment trends, and orbital decay detecting alignment deterioration.

## Why It Exists
Traditional alignment metrics (surveys, KPIs) are lagging indicators that provide quarterly snapshots. TNCS provides real-time, continuous alignment measurement derived from actual work artifacts (emails, meeting transcripts, documents). The physics metaphor makes high-dimensional semantic similarity intuitive:
- **Cosine similarity 0.8-1.0** → Close orbit (strong alignment)
- **Cosine similarity 0.4-0.6** → Distant orbit (weak alignment)
- **Increasing distance over time** → Orbital decay (alignment deteriorating)
- **Autonomy radius threshold** → Safe operational zone

This enables proactive intervention before misalignment manifests as turnover, conflicts, or strategic drift.

## Who Benefits
- **Desktop Agents**: Submit alignment signals with confidence that physics calculations are mathematically consistent with their local embeddings
- **Employees**: View intuitive orbital visualizations showing personal alignment with company values
- **Managers**: Monitor team alignment trends via velocity indicators and orbital decay alerts
- **Executives**: Identify organizational units requiring cultural intervention before problems escalate
- **Data Scientists**: Access raw alignment scores, velocity vectors, and orbital parameters for advanced analytics

## Mathematical Foundations
The TNCS Physics Engine implements the following core equations:

**1. Alignment Score (Cosine Similarity)**
```
alignment_score = cos(θ) = (A · B) / (||A|| × ||B||)
where A = signal embedding (768-dim), B = North Star composite (768-dim)
Result: 0.0 (orthogonal, no alignment) to 1.0 (identical, perfect alignment)
```

**2. Orbital Distance**
```
orbital_distance = 1 - alignment_score
Result: 0.0 (perfect alignment, closest orbit) to 1.0 (no alignment, maximum distance)
```

**3. North Star Composite Vector**
```
North_Star = w_m × Mission_centroid + w_v × Vision_centroid + w_val × Values_centroid
Default weights: w_m = 0.30, w_v = 0.30, w_val = 0.40
where Mission_centroid = mean(mission_document_embeddings)
Normalization: North_Star = North_Star / ||North_Star|| (L2 normalization)
```

**4. Orbital Velocity**
```
velocity = Δ(alignment_score) / Δt
         = (alignment_score_t2 - alignment_score_t1) / (time_t2 - time_t1)
Positive velocity: alignment improving (moving closer to North Star)
Negative velocity: orbital decay (moving away from North Star)
```

**5. Autonomy Radius**
```
autonomy_radius = configurable threshold (default: 0.3)
if orbital_distance > autonomy_radius:
    trigger_alert("Entity outside autonomy radius")
```

## Architectural Principles
1. **Mathematical Consistency**: Server-side calculations use identical embedding model (nomic-embed-text-v1.5) as Desktop Agents
2. **Tenant Isolation**: All alignment computations query tenant-isolated North Star vectors
3. **Idempotent Physics**: Re-computing alignment for same signal+North Star always yields identical results
4. **Graceful Degradation**: Missing North Star → block computation, zero vectors → NaN handling
5. **Performance**: Sub-10ms cosine similarity computation for 768-dimensional vectors
</overview>

<user_stories>

<story id="US-TNCS-01" priority="must-have">
  <narrative>
    As a Desktop Agent submitting an alignment signal
    I want the platform to compute cosine similarity against the tenant's North Star
    So that I can determine how closely this communication aligns with company values
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I submit a valid 768-dimensional embedding vector via POST /v1/insights</given>
      <when>The tenant has a computed North Star vector stored in company_profile</when>
      <then>
        - The system retrieves the North Star vector from the tenant's database
        - The system computes cosine_similarity = (signal · north_star) / (||signal|| × ||north_star||)
        - The alignment_score is stored in alignment_insights table as FLOAT between 0.0 and 1.0
        - The orbital_distance is computed as 1 - alignment_score
        - The response returns {"alignment_score": 0.85, "orbital_distance": 0.15}
        - Computation completes within 10ms
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I submit an embedding vector but the North Star is undefined (null)</given>
      <when>The computation attempts to retrieve North Star from company_profile</when>
      <then>
        - The system returns 400 Bad Request
        - Response body: {"error": "north_star_undefined", "message": "Company North Star not configured. Please upload mission/vision/values documents."}
        - The alignment signal is NOT stored in alignment_insights
        - The error is logged at WARN level with tenant_id context
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I submit an embedding vector where one component is NaN (corrupted data)</given>
      <when>The cosine similarity computation encounters NaN</when>
      <then>
        - The numpy.dot() operation returns NaN
        - The system detects NaN via np.isnan(alignment_score)
        - The system returns 400 Bad Request: {"error": "invalid_embedding", "message": "Embedding contains invalid values (NaN)"}
        - The error is logged at ERROR level with full embedding metadata
        - No database write occurs
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I submit an embedding with all zeros (zero vector)</given>
      <when>The cosine similarity computation calculates vector magnitude</when>
      <then>
        - The magnitude ||signal|| = 0
        - Division by zero is avoided via np.linalg.norm() returning 0
        - The system detects zero-magnitude vector
        - The system returns 400 Bad Request: {"error": "zero_vector", "message": "Embedding is a zero vector (no semantic content)"}
        - The error is logged at WARN level
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TNCS-02" priority="must-have">
  <narrative>
    As the TNCS Physics Engine
    I want to calculate orbital distance as the inverse of alignment score
    So that higher alignment (cosine similarity) corresponds to closer orbits
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>An alignment signal has cosine_similarity = 0.85</given>
      <when>The system computes orbital_distance</when>
      <then>
        - orbital_distance = 1 - 0.85 = 0.15
        - The value is stored in alignment_insights.orbital_position JSONB: {"distance": 0.15}
        - Dashboard visualization places entity at distance 0.15 from North Star
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>An alignment signal has cosine_similarity = 0.0 (orthogonal vectors)</given>
      <when>The system computes orbital_distance</when>
      <then>
        - orbital_distance = 1 - 0.0 = 1.0 (maximum distance)
        - This is a valid state (entity completely misaligned)
        - Dashboard visualization places entity at outermost orbit
        - No error is raised
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>An alignment signal has cosine_similarity = 1.0 (perfect alignment)</given>
      <when>The system computes orbital_distance</when>
      <then>
        - orbital_distance = 1 - 1.0 = 0.0 (closest possible orbit)
        - Dashboard visualization places entity directly adjacent to North Star
        - This represents perfect alignment with company values
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TNCS-03" priority="must-have">
  <narrative>
    As the TNCS Physics Engine
    I want to track orbital velocity as the rate of alignment score change over time
    So that I can detect whether alignment is improving or deteriorating
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>An employee has two alignment insights separated by 7 days</given>
      <when>The system computes orbital velocity</when>
      <then>
        - Retrieve most recent two insights: alignment_score_t1 = 0.70 (7 days ago), alignment_score_t2 = 0.80 (today)
        - Compute time_delta: Δt = 7 days = 604800 seconds
        - Compute velocity: v = (0.80 - 0.70) / 604800 = 1.65e-7 alignment_score/second
        - Store velocity in alignment_insights.orbital_position JSONB: {"velocity": 1.65e-7}
        - Positive velocity indicates improving alignment (moving closer to North Star)
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>An employee has two alignment insights with decreasing scores</given>
      <when>Alignment score changes from 0.85 to 0.60 over 3 days</when>
      <then>
        - Δt = 3 days = 259200 seconds
        - velocity = (0.60 - 0.85) / 259200 = -9.65e-7 (negative velocity)
        - Negative velocity indicates orbital decay (alignment deteriorating)
        - Dashboard visualization shows downward velocity arrow
        - If velocity is negative for 3 consecutive measurements, trigger decay alert
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>An employee has only one alignment insight (no prior data)</given>
      <when>The system attempts to compute velocity</when>
      <then>
        - Insufficient data for velocity calculation (requires ≥2 data points)
        - velocity is set to 0.0
        - orbital_position JSONB: {"velocity": 0.0, "velocity_computable": false}
        - Dashboard shows "Insufficient data for velocity" tooltip
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>An employee submits multiple insights within 1 second (burst)</given>
      <when>Δt < 1 second between insights</when>
      <then>
        - Use only the most recent insight from the burst (deduplication)
        - Velocity calculation uses insights separated by at least 1 hour
        - This prevents velocity calculation noise from rapid bursts
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TNCS-04" priority="must-have">
  <narrative>
    As a Manager monitoring team alignment
    I want to detect orbital decay (sustained negative velocity)
    So that I can intervene before misalignment causes cultural problems
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>An employee has 3 consecutive alignment insights with negative velocity</given>
      <when>The system computes velocity for the 3rd consecutive negative measurement</when>
      <then>
        - The system detects orbital_decay pattern: [v1 < 0, v2 < 0, v3 < 0]
        - The system sets orbital_decay_detected = true in alignment_insights
        - An alert is generated: {"employee_id": "...", "decay_rate": average(v1, v2, v3), "duration_days": 21}
        - If webhook is configured for orbital_decay events, the webhook is triggered
        - Manager dashboard shows red orbital decay icon for this employee
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>Orbital decay is detected but then alignment recovers (positive velocity)</given>
      <when>The next insight shows positive velocity</when>
      <then>
        - The orbital_decay_detected flag is reset to false
        - The decay alert is cleared from the dashboard
        - Manager receives recovery notification (optional webhook)
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>An employee's alignment oscillates (positive, negative, positive velocities)</given>
      <when>The system evaluates decay detection logic</when>
      <then>
        - Decay is NOT detected (requires 3 consecutive negative velocities)
        - The employee is flagged as "volatile alignment" instead
        - Manager sees yellow warning indicator (not red decay alert)
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TNCS-05" priority="must-have">
  <narrative>
    As an Admin configuring the platform
    I want to set the autonomy radius threshold per org unit
    So that different teams can have different alignment tolerance levels
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I configure autonomy_radius = 0.25 for the Engineering org unit</given>
      <when>An employee in Engineering has orbital_distance = 0.30</when>
      <then>
        - The system compares: orbital_distance (0.30) > autonomy_radius (0.25)
        - The employee is flagged as "outside autonomy radius"
        - An alert is generated: {"employee_id": "...", "orbital_distance": 0.30, "autonomy_radius": 0.25}
        - Dashboard shows red boundary ring at distance 0.25 from North Star
        - Employee visualization is rendered outside the boundary ring
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I configure different autonomy radii for different org units</given>
      <when>Engineering has radius 0.20, Sales has radius 0.40</when>
      <then>
        - Engineering employee with orbital_distance = 0.25 is flagged (0.25 > 0.20)
        - Sales employee with orbital_distance = 0.35 is NOT flagged (0.35 < 0.40)
        - Dashboard shows org-unit-specific boundary rings when filtering by org unit
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>No autonomy radius is configured for an org unit</given>
      <when>The system evaluates autonomy radius violation</when>
      <then>
        - The system uses the default autonomy_radius = 0.30
        - Default is stored in company_profile.autonomy_radius_default
        - Org units can override by setting orgunit.autonomy_radius_override
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I set autonomy_radius = 0.0 (invalid configuration)</given>
      <when>I attempt to save the configuration</when>
      <then>
        - The system rejects the value with 400 Bad Request
        - Response: {"error": "invalid_autonomy_radius", "message": "Autonomy radius must be between 0.1 and 0.9"}
        - Current configuration is not changed
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TNCS-06" priority="should-have">
  <narrative>
    As an Admin uploading new mission/vision/values documents
    I want the North Star composite vector to be automatically recomputed
    So that alignment calculations reflect the updated company strategy
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I upload a new mission document that replaces the existing mission</given>
      <when>The document processing completes and embeddings are generated</when>
      <then>
        - The system computes mission_centroid = mean(all_mission_embeddings)
        - The system retrieves existing vision_centroid and values_centroid
        - The system recomputes North_Star = 0.30×mission_centroid + 0.30×vision_centroid + 0.40×values_centroid
        - The North Star is L2-normalized: North_Star = North_Star / ||North_Star||
        - The new North Star is stored in company_profile.north_star_vector
        - The update timestamp is recorded: north_star_last_updated = current_timestamp
        - All subsequent alignment calculations use the new North Star
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I update the MVV weight configuration from (30%, 30%, 40%) to (25%, 25%, 50%)</given>
      <when>I save the new weights</when>
      <then>
        - The system recomputes North_Star using new weights
        - North_Star = 0.25×mission_centroid + 0.25×vision_centroid + 0.50×values_centroid
        - The North Star is re-normalized
        - Historical alignment scores are NOT recomputed (immutable history)
        - Future alignment calculations use the new North Star
        - A changelog entry is created: {old_weights, new_weights, north_star_version}
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I delete the mission document (no mission embeddings remain)</given>
      <when>The system attempts to compute North Star</when>
      <then>
        - mission_centroid = null (no embeddings to average)
        - The system cannot compute North Star (missing required component)
        - North Star is set to null in company_profile
        - Alignment computation is blocked until mission document is re-uploaded
        - Dashboard shows "North Star undefined" warning
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-TNCS-07" priority="should-have">
  <narrative>
    As a Data Scientist analyzing alignment patterns
    I want access to raw orbital position data (angle, distance, velocity)
    So that I can build custom analytics and predictive models
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I query the alignment_insights table for an employee</given>
      <when>I retrieve the orbital_position JSONB column</when>
      <then>
        - The JSONB contains: {"angle": 45.2, "distance": 0.15, "velocity": 1.2e-7}
        - angle: orbital angle in degrees (0-360), computed from embedding space projection
        - distance: orbital_distance as previously defined
        - velocity: alignment score change rate
        - All values are IEEE 754 double precision floats
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I want to export all orbital positions for the past 90 days</given>
      <when>I use the /v1/analytics/orbital-data API endpoint</when>
      <then>
        - The API returns CSV or JSON with columns: [employee_id, timestamp, angle, distance, velocity, alignment_score]
        - Data is filtered by tenant_id (automatic via API key)
        - Export is paginated (1000 rows per page)
        - Export completes within 5 seconds for 100k rows
      </then>
    </criterion>
  </acceptance_criteria>
</story>

</user_stories>

<requirements>

<requirement id="REQ-TNCS-01" story_ref="US-TNCS-01" priority="must">
  <description>Alignment score MUST be cosine similarity between signal embedding and North Star vector, computed as (A · B) / (||A|| × ||B||), resulting in range 0.0-1.0</description>
  <rationale>Cosine similarity is the standard metric for semantic similarity in embedding space. It is scale-invariant (only measures angle, not magnitude), making it ideal for comparing normalized embeddings. Range 0.0-1.0 provides intuitive interpretation: 1.0 = perfect alignment, 0.5 = moderate alignment, 0.0 = no alignment.</rationale>
  <validation>
    - Compute cosine similarity for test vectors: A = [1,0,0,...], B = [1,0,0,...] → expect 1.0
    - Compute for orthogonal vectors: A = [1,0,0,...], B = [0,1,0,...] → expect 0.0
    - Compute for opposite vectors: A = [1,0,0,...], B = [-1,0,0,...] → expect -1.0 (though negative alignment should be rare)
    - Verify computation completes in <10ms for 768-dimensional vectors
  </validation>
</requirement>

<requirement id="REQ-TNCS-02" story_ref="US-TNCS-02" priority="must">
  <description>Orbital distance MUST be calculated as 1 - cosine_similarity, such that closer alignment yields smaller orbital distance</description>
  <rationale>The orbital metaphor requires distance to be inversely proportional to alignment. Cosine similarity 1.0 (perfect alignment) → distance 0.0 (closest orbit). Cosine similarity 0.0 (no alignment) → distance 1.0 (furthest orbit). This creates an intuitive visual: strongly aligned entities orbit close to the North Star.</rationale>
  <validation>
    - Test: cosine_similarity = 1.0 → orbital_distance = 0.0
    - Test: cosine_similarity = 0.5 → orbital_distance = 0.5
    - Test: cosine_similarity = 0.0 → orbital_distance = 1.0
    - Verify orbital_distance is always in range [0.0, 1.0]
  </validation>
</requirement>

<requirement id="REQ-TNCS-03" story_ref="US-TNCS-06" priority="must">
  <description>North Star composite MUST be weighted centroid of mission (default 30%), vision (default 30%), values (default 40%), with L2 normalization</description>
  <rationale>The North Star represents the organization's strategic center of gravity. Mission (where we are), Vision (where we're going), and Values (how we operate) are weighted to reflect their relative importance. Default weights favor Values (40%) as the most stable cultural anchor. L2 normalization ensures North Star is a unit vector (magnitude 1.0), making cosine similarity computation equivalent to dot product.</rationale>
  <validation>
    - Create test embeddings: mission_centroid = [0.5, 0.5, 0,...], vision_centroid = [0.3, 0.7, 0,...], values_centroid = [0.8, 0.2, 0,...]
    - Compute North_Star = 0.30×mission + 0.30×vision + 0.40×values
    - Verify L2 norm: ||North_Star|| = 1.0 after normalization
    - Test with custom weights (25%, 25%, 50%), verify North Star updates correctly
  </validation>
</requirement>

<requirement id="REQ-TNCS-04" story_ref="US-TNCS-06" priority="should">
  <description>Weights for MVV components MUST be configurable per tenant, with validation: each weight in [0.0, 1.0] and sum = 1.0</description>
  <rationale>Different organizations prioritize different aspects of strategy. Startups may emphasize Vision (where we're going), while mature companies may emphasize Values (cultural consistency). Configuration flexibility enables customization while validation prevents invalid weight distributions.</rationale>
  <validation>
    - Test valid weights: [0.25, 0.25, 0.50] → accepted, sum = 1.0
    - Test invalid weights: [0.30, 0.30, 0.30] → rejected, sum = 0.90 ≠ 1.0
    - Test invalid weights: [0.50, 0.60, 0.40] → rejected, sum = 1.50 ≠ 1.0
    - Test negative weight: [0.50, -0.20, 0.70] → rejected, negative value
  </validation>
</requirement>

<requirement id="REQ-TNCS-05" story_ref="US-TNCS-03" priority="must">
  <description>Orbital velocity MUST be calculated as Δ(alignment_score) / Δt over configurable time window, with minimum 2 data points required</description>
  <rationale>Velocity indicates whether alignment is improving (positive velocity) or deteriorating (negative velocity). Temporal derivative requires at least 2 data points. Time window filtering (e.g., ignore insights < 1 hour apart) prevents noise from rapid bursts. Velocity units: alignment_score_change per second.</rationale>
  <validation>
    - Insert 2 insights: t1 = 2025-01-01 00:00:00, score=0.70; t2 = 2025-01-08 00:00:00, score=0.80
    - Δt = 7 days = 604800 seconds
    - velocity = (0.80 - 0.70) / 604800 = 1.65e-7
    - Verify velocity is positive (alignment improving)
    - Test with single insight: velocity = 0.0, velocity_computable = false
  </validation>
</requirement>

<requirement id="REQ-TNCS-06" story_ref="US-TNCS-04" priority="must">
  <description>Orbital decay MUST be detected when velocity is negative for 3 consecutive measurements, triggering alert and webhook (if configured)</description>
  <rationale>Sustained negative velocity indicates systematic misalignment, not random fluctuation. Three consecutive negative measurements filter out noise while catching genuine decay early enough for intervention. Alerts enable proactive management action before misalignment manifests as turnover or conflict.</rationale>
  <validation>
    - Insert 3 insights with negative velocities: v1 = -1e-7, v2 = -2e-7, v3 = -1.5e-7
    - Verify orbital_decay_detected = true after 3rd insight
    - Verify alert generated with average decay_rate = -1.5e-7
    - Insert 4th insight with positive velocity: v4 = +1e-7
    - Verify orbital_decay_detected resets to false
  </validation>
</requirement>

<requirement id="REQ-TNCS-07" story_ref="US-TNCS-05" priority="must">
  <description>Autonomy radius MUST be configurable per OrgUnit with default 0.30, validation range [0.1, 0.9], triggering alerts when orbital_distance > autonomy_radius</description>
  <rationale>Autonomy radius defines the acceptable alignment tolerance zone. Different teams may require different thresholds: creative teams may operate with higher autonomy (radius 0.40), while compliance teams require tight alignment (radius 0.15). Validation prevents extreme values (0.0 would flag everyone, 1.0 would flag no one).</rationale>
  <validation>
    - Set orgunit.autonomy_radius = 0.25
    - Insert insight with orbital_distance = 0.30
    - Verify alert generated: "Employee outside autonomy radius"
    - Insert insight with orbital_distance = 0.20
    - Verify NO alert generated (within radius)
    - Attempt to set radius = 0.0 → rejected
    - Attempt to set radius = 1.5 → rejected
  </validation>
</requirement>

<requirement id="REQ-TNCS-08" story_ref="US-TNCS-07" priority="must">
  <description>System MUST store orbital position as JSONB {angle: FLOAT, distance: FLOAT, velocity: FLOAT} in alignment_insights table</description>
  <rationale>JSONB provides schema flexibility for future extensions (e.g., acceleration, trajectory predictions) while enabling efficient indexing and querying. Storing angle enables 2D orbital visualization in dashboard. All values are IEEE 754 double precision for mathematical consistency.</rationale>
  <validation>
    - Insert alignment insight with computed orbital position
    - Query: SELECT orbital_position FROM alignment_insights WHERE insight_id = '...'
    - Verify returned JSONB structure: {"angle": 45.2, "distance": 0.15, "velocity": 1.2e-7}
    - Verify PostgreSQL can index JSONB field for query performance
  </validation>
</requirement>

<requirement id="REQ-TNCS-09" story_ref="US-TNCS-07" priority="should">
  <description>Value-specific alignment scores MUST be computed for each core value embedding (cosine similarity vs individual values), enabling per-value alignment analytics</description>
  <rationale>Organizations often have 3-5 core values (e.g., "Innovation," "Customer Focus," "Integrity"). Employees may align strongly with some values but not others. Per-value alignment enables targeted interventions: "Your Innovation score is high, but Customer Focus is low." This requires comparing signal against each value embedding individually, not just the aggregated North Star.</rationale>
  <validation>
    - Create 3 value embeddings: innovation_vector, customer_focus_vector, integrity_vector
    - Compute per-value scores:
      - alignment_innovation = cos(signal, innovation_vector)
      - alignment_customer = cos(signal, customer_focus_vector)
      - alignment_integrity = cos(signal, integrity_vector)
    - Store in alignment_insights.value_breakdown JSONB: {"innovation": 0.85, "customer_focus": 0.60, "integrity": 0.90}
    - Dashboard displays radar chart of per-value alignment
  </validation>
</requirement>

<requirement id="REQ-TNCS-10" story_ref="US-TNCS-06" priority="must">
  <description>North Star vector MUST be recomputed when MVV weights change OR new MVV documents are uploaded, with version tracking for audit trail</description>
  <rationale>North Star is derived from MVV documents and weights. When either changes, the North Star changes, affecting all future alignment calculations. Version tracking enables answering "Why did alignment scores change?" and prevents confusion when comparing pre/post North Star update scores. Historical insights are NOT recomputed (immutable audit trail).</rationale>
  <validation>
    - Upload new mission document, verify North Star recomputed
    - Update weights from (30%, 30%, 40%) to (25%, 25%, 50%), verify North Star recomputed
    - Verify company_profile.north_star_version incremented
    - Verify north_star_last_updated timestamp updated
    - Query historical insights, verify alignment_score unchanged (historical immutability)
    - Create new insight after North Star update, verify it uses new North Star
  </validation>
</requirement>

</requirements>

<edge_cases>

<edge_case id="EC-TNCS-01" req_ref="REQ-TNCS-01">
  <scenario>Employee has zero alignment signals (new hire with no communication data)</scenario>
  <expected_behavior>
    - Dashboard query for employee returns zero rows from alignment_insights
    - Dashboard displays "Insufficient data" placeholder with message: "No alignment data yet. Check back after first analysis."
    - No orbital position is rendered (employee not displayed in constellation)
    - Manager view shows employee in "Untracked" list
  </expected_behavior>
  <mitigation>
    - Desktop Agent submits first signal within 7 days of hire
    - Admin can manually upload representative work sample to bootstrap alignment data
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-02" req_ref="REQ-TNCS-01">
  <scenario>Cosine similarity computation returns NaN due to zero-vector embedding (all components = 0)</scenario>
  <expected_behavior>
    - numpy.linalg.norm(zero_vector) returns 0.0
    - Division: (A · B) / (||A|| × ||B||) → division by zero
    - numpy.dot(A, B) / (0.0 × ||B||) → NaN
    - System detects NaN via np.isnan(alignment_score)
    - Return 400 Bad Request: {"error": "zero_vector", "message": "Signal embedding is a zero vector (no semantic content). Please check embedding generation."}
    - Log ERROR with full embedding context: {employee_id, signal_hash, embedding_sample: [0.0, 0.0, 0.0, ...]}
    - Do NOT store insight in database
  </expected_behavior>
  <mitigation>
    - Desktop Agent validates embeddings are non-zero before submission
    - Server-side validation rejects zero vectors before physics computation
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-03" req_ref="REQ-TNCS-03">
  <scenario>North Star vector is undefined because admin has not uploaded mission, vision, or values documents</scenario>
  <expected_behavior>
    - company_profile.north_star_vector = null
    - Desktop Agent submits alignment signal
    - System attempts to retrieve North Star: SELECT north_star_vector FROM company_profile WHERE tenant_id = '...'
    - Query returns null
    - Return 400 Bad Request: {"error": "north_star_undefined", "message": "Company North Star not configured. Please upload mission/vision/values documents in Visioneering Studio."}
    - Desktop Agent queues signal for retry in 24 hours
    - Admin receives email notification: "Action required: Upload MVV documents to enable alignment tracking"
  </expected_behavior>
  <mitigation>
    - Onboarding checklist requires MVV documents upload before enabling Desktop Agents
    - Platform blocks Desktop Agent API key generation until North Star is computed
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-04" req_ref="REQ-TNCS-02">
  <scenario>Alignment score is exactly 0.0 (orthogonal vectors, no semantic overlap)</scenario>
  <expected_behavior>
    - cosine_similarity = 0.0 (valid result)
    - orbital_distance = 1 - 0.0 = 1.0 (maximum distance)
    - This is a valid state, not an error
    - Insight is stored normally
    - Dashboard visualization places employee at outermost orbit (distance 1.0)
    - If autonomy_radius = 0.30, alert is triggered: "Employee outside autonomy radius (distance 1.0 > 0.30)"
    - This indicates complete misalignment, requiring immediate intervention
  </expected_behavior>
  <mitigation>
    - Manager receives high-severity alert
    - System flags for manual review: "No semantic overlap with company values detected"
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-05" req_ref="REQ-TNCS-05">
  <scenario>Orbital velocity calculation requires 2+ data points, but employee has only 1 alignment insight</scenario>
  <expected_behavior>
    - System queries: SELECT alignment_score, timestamp FROM alignment_insights WHERE employee_id = '...' ORDER BY timestamp DESC LIMIT 2
    - Query returns 1 row (insufficient data)
    - velocity = 0.0 (default)
    - orbital_position JSONB: {"angle": 45.2, "distance": 0.15, "velocity": 0.0, "velocity_computable": false}
    - Dashboard tooltip: "Velocity unavailable (requires 2+ measurements)"
    - No decay detection is performed (requires velocity computation)
  </expected_behavior>
  <mitigation>
    - Desktop Agent submits signals daily, ensuring velocity computable within 24 hours
    - Dashboard hides velocity indicator until 2+ data points exist
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-06" req_ref="REQ-TNCS-05">
  <scenario>Desktop Agent submits 10 alignment signals within 1 minute (burst during meeting)</scenario>
  <expected_behavior>
    - All 10 signals are stored in alignment_insights (no data loss)
    - Velocity calculation filters to insights separated by ≥1 hour
    - Example: 10 insights at t=0s, t=5s, t=10s, ..., t=45s
    - Velocity query: SELECT * FROM alignment_insights WHERE employee_id = '...' AND timestamp >= (NOW() - INTERVAL '7 days') AND timestamp NOT IN (insights within 1 hour of each other)
    - This prevents velocity noise from rapid bursts
    - Effective insights for velocity: t=0s, t=1hour, t=2hours, ...
  </expected_behavior>
  <mitigation>
    - Desktop Agent implements client-side batching: aggregate signals over 5-minute windows
    - Server-side deduplication based on signal_hash
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-07" req_ref="REQ-TNCS-06">
  <scenario>Orbital decay is detected, but admin has not configured webhooks (no external system to notify)</scenario>
  <expected_behavior>
    - Decay detection logic runs: 3 consecutive negative velocities detected
    - orbital_decay_detected = true
    - System checks webhook configuration: SELECT webhook_url FROM webhook_config WHERE tenant_id = '...' AND event_type = 'orbital_decay'
    - Query returns zero rows (no webhook configured)
    - No webhook is triggered (graceful degradation)
    - Alert is still logged in internal alerts table
    - Manager dashboard shows decay alert (in-app notification)
    - Email notification sent to tenant admin (fallback channel)
  </expected_behavior>
  <mitigation>
    - Onboarding encourages webhook configuration for proactive alerts
    - In-app notifications ensure decay is visible even without webhooks
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-08" req_ref="REQ-TNCS-07">
  <scenario>Admin sets autonomy_radius = 0.0, which would flag every employee as outside the radius</scenario>
  <expected_behavior>
    - Admin attempts to save autonomy_radius = 0.0 via PUT /v1/config/autonomy-radius
    - Server validation: if autonomy_radius < 0.1 OR autonomy_radius > 0.9: reject
    - Return 400 Bad Request: {"error": "invalid_autonomy_radius", "message": "Autonomy radius must be between 0.1 and 0.9", "provided_value": 0.0}
    - Current configuration unchanged
    - UI shows validation error tooltip: "Radius too small (0.0). Minimum allowed: 0.1"
  </expected_behavior>
  <mitigation>
    - Frontend form validation prevents submission of invalid values
    - Backend validation provides defense in depth
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-09" req_ref="REQ-TNCS-03">
  <scenario>Admin deletes all mission documents, making North Star uncomputable (missing required MVV component)</scenario>
  <expected_behavior>
    - Document deletion triggers North Star recomputation
    - System retrieves embeddings: mission_embeddings = [] (empty), vision_embeddings = [...], values_embeddings = [...]
    - mission_centroid = null (cannot compute mean of empty list)
    - North Star computation: North_Star = 0.30×null + 0.30×vision_centroid + 0.40×values_centroid → fails
    - company_profile.north_star_vector = null
    - north_star_last_updated = current_timestamp
    - north_star_status = "undefined_missing_mission"
    - Desktop Agent submissions blocked with 400 error: "North Star undefined"
    - Admin receives CRITICAL alert: "North Star unavailable: Mission documents deleted. Alignment tracking disabled."
    - Dashboard shows red banner: "Alignment tracking paused. Re-upload mission documents to resume."
  </expected_behavior>
  <mitigation>
    - Document deletion requires confirmation: "Deleting this mission document will disable alignment tracking. Continue?"
    - System retains soft-deleted documents for 30 days (recoverable)
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-10" req_ref="REQ-TNCS-05">
  <scenario>Time delta between insights is extremely large (employee inactive for 6 months, then returns)</scenario>
  <expected_behavior>
    - Last insight: t1 = 2024-06-01, alignment_score = 0.80
    - New insight: t2 = 2025-01-01, alignment_score = 0.70
    - Δt = 214 days = 18,489,600 seconds
    - velocity = (0.70 - 0.80) / 18,489,600 = -5.4e-9 (extremely small negative velocity)
    - Velocity is stored normally
    - Decay detection logic: check if velocity < 0 for 3 consecutive measurements
    - Since this is the first measurement after 6 months, decay is NOT detected (requires 3 consecutive negatives)
    - Dashboard shows velocity arrow (slightly downward, but negligible magnitude)
    - Tooltip: "Alignment decreased slightly over 6-month period"
  </expected_behavior>
  <mitigation>
    - Velocity visualization uses log scale to show small magnitudes
    - Inactive employees (no insights for >90 days) are flagged separately
  </mitigation>
</edge_case>

<edge_case id="EC-TNCS-11" req_ref="REQ-TNCS-10">
  <scenario>Admin updates MVV weights during peak usage hours, causing temporary inconsistency in alignment calculations</scenario>
  <expected_behavior>
    - Admin updates weights at 10:00 AM: (30%, 30%, 40%) → (25%, 25%, 50%)
    - North Star recomputation starts in background Celery task (async)
    - During recomputation (0-5 seconds), incoming insights use OLD North Star
    - Once recomputation completes, incoming insights use NEW North Star
    - company_profile.north_star_version increments: v1 → v2
    - All insights store north_star_version: insights before 10:00:05 have version=v1, after have version=v2
    - Dashboard shows version indicator: "Alignment scores as of North Star v2 (updated 2025-01-01 10:00 AM)"
    - Comparing pre/post update scores requires version awareness
  </expected_behavior>
  <mitigation>
    - Admin receives warning: "Updating weights will change alignment calculations. Schedule during off-peak hours?"
    - North Star updates are atomic (transaction-based)
    - Insights table includes north_star_version for audit trail
  </mitigation>
</edge_case>

</edge_cases>

<error_states>

<error id="ERR-TNCS-01" http_code="400">
  <condition>North Star vector is undefined (null) when attempting alignment computation</condition>
  <message>{"error": "north_star_undefined", "message": "Company North Star not configured. Please upload mission/vision/values documents in Visioneering Studio.", "action_required": "admin_upload_mvv"}</message>
  <recovery>
    - Return 400 to Desktop Agent immediately (do not attempt computation)
    - Desktop Agent queues signal for retry in 24 hours
    - Admin receives email: "Action required: North Star undefined, alignment tracking disabled"
    - Platform dashboard shows red banner: "Configure North Star to enable alignment tracking"
    - Once MVV documents uploaded and North Star computed, queued signals are reprocessed
  </recovery>
  <logging>
    level: WARN
    message: "Alignment computation blocked: North Star undefined"
    context: {tenant_id: "uuid", employee_id: "uuid", signal_hash: "abc123"}
  </logging>
</error>

<error id="ERR-TNCS-02" http_code="400">
  <condition>Signal embedding contains NaN values (corrupted data)</condition>
  <message>{"error": "invalid_embedding", "message": "Embedding contains invalid values (NaN). Please check embedding generation.", "embedding_sample": [NaN, 0.5, 0.3, ...]}</message>
  <recovery>
    - Return 400 to Desktop Agent with embedding sample for debugging
    - Desktop Agent logs error locally: "Embedding generation produced NaN"
    - Desktop Agent retries embedding generation from original text
    - If retry fails 3 times, Desktop Agent alerts user: "Communication analysis failed. Contact support."
    - Server logs ERROR with full context for investigation
  </recovery>
  <logging>
    level: ERROR
    message: "Invalid embedding: NaN detected"
    context: {tenant_id: "uuid", employee_id: "uuid", signal_hash: "abc123", embedding_sample: [NaN, 0.5, ...]}
  </logging>
</error>

<error id="ERR-TNCS-03" http_code="400">
  <condition>Signal embedding is a zero vector (all components = 0.0)</condition>
  <message>{"error": "zero_vector", "message": "Signal embedding is a zero vector (no semantic content). Please check embedding generation.", "magnitude": 0.0}</message>
  <recovery>
    - Return 400 to Desktop Agent
    - Desktop Agent checks original text: if text is empty, report to user: "No content to analyze"
    - If text is non-empty, retry embedding generation (potential model failure)
    - Server logs ERROR: "Zero vector submitted, possible embedding model failure"
  </recovery>
  <logging>
    level: ERROR
    message: "Zero vector submitted"
    context: {tenant_id: "uuid", employee_id: "uuid", signal_hash: "abc123", text_length: 150}
  </logging>
</error>

<error id="ERR-TNCS-04" http_code="400">
  <condition>Autonomy radius value is outside valid range [0.1, 0.9]</condition>
  <message>{"error": "invalid_autonomy_radius", "message": "Autonomy radius must be between 0.1 and 0.9", "provided_value": 0.0, "valid_range": [0.1, 0.9]}</message>
  <recovery>
    - Reject configuration update
    - Return current valid configuration to client
    - UI shows validation error: "Radius too small/large"
    - Admin must provide valid value to proceed
  </recovery>
  <logging>
    level: WARN
    message: "Invalid autonomy radius configuration attempted"
    context: {tenant_id: "uuid", admin_id: "uuid", provided_value: 0.0}
  </logging>
</error>

<error id="ERR-TNCS-05" http_code="400">
  <condition>MVV weight configuration invalid: weights do not sum to 1.0 or contain negative values</condition>
  <message>{"error": "invalid_mvv_weights", "message": "MVV weights must sum to 1.0 and be non-negative", "provided_weights": {"mission": 0.30, "vision": 0.30, "values": 0.30}, "sum": 0.90}</message>
  <recovery>
    - Reject weight update
    - Return current valid weights
    - UI shows validation error: "Weights must sum to 100%"
    - Provide suggested fix: auto-normalize weights to sum=1.0
  </recovery>
  <logging>
    level: WARN
    message: "Invalid MVV weight configuration"
    context: {tenant_id: "uuid", provided_weights: {mission: 0.30, vision: 0.30, values: 0.30}, sum: 0.90}
  </logging>
</error>

<error id="ERR-TNCS-06" http_code="500">
  <condition>Cosine similarity computation encounters unexpected numerical error (overflow, underflow)</condition>
  <message>{"error": "computation_error", "message": "Alignment computation failed due to numerical error. Support has been notified.", "correlation_id": "uuid"}</message>
  <recovery>
    - Log CRITICAL error with full embedding context
    - Return 500 to Desktop Agent
    - Desktop Agent queues signal for retry in 1 hour
    - Operations team investigates: check for extreme embedding values, model corruption
    - If issue persists, revert to previous North Star version
  </recovery>
  <logging>
    level: CRITICAL
    message: "Cosine similarity computation failed"
    context: {tenant_id: "uuid", signal_hash: "abc123", north_star_version: 2, error: "FloatingPointError"}
  </logging>
</error>

<error id="ERR-TNCS-07" http_code="500">
  <condition>North Star recomputation fails during MVV document update</condition>
  <message>{"error": "north_star_recomputation_failed", "message": "North Star update failed. Previous version retained. Support has been notified.", "correlation_id": "uuid"}</message>
  <recovery>
    - Transaction rollback: retain previous North Star vector
    - company_profile.north_star_vector unchanged
    - Log CRITICAL error with full context
    - Admin receives alert: "North Star update failed. Previous configuration retained."
    - Operations team investigates: check embeddings integrity, database constraints
    - Manual retry after issue resolution
  </recovery>
  <logging>
    level: CRITICAL
    message: "North Star recomputation failed"
    context: {tenant_id: "uuid", trigger: "mvv_document_update", error: "...", stack_trace: "..."}
  </logging>
</error>

</error_states>

<test_plan>

<test_case id="TC-TNCS-01" type="unit" req_ref="REQ-TNCS-01">
  <description>Verify cosine similarity computation for known test vectors</description>
  <steps>
    1. Create test vectors: signal = [1.0, 0.0, 0.0, ..., 0.0] (768 dims), north_star = [1.0, 0.0, 0.0, ..., 0.0]
    2. Compute cosine_similarity = PhysicsEngine.cosine_similarity(signal, north_star)
    3. Assert cosine_similarity == 1.0 (identical vectors)
    4. Create orthogonal vectors: signal = [1.0, 0.0, ...], north_star = [0.0, 1.0, 0.0, ...]
    5. Compute cosine_similarity
    6. Assert cosine_similarity == 0.0 (orthogonal)
    7. Create opposite vectors: signal = [1.0, 0.0, ...], north_star = [-1.0, 0.0, ...]
    8. Compute cosine_similarity
    9. Assert cosine_similarity == -1.0 (opposite directions)
  </steps>
  <expected>All cosine similarity calculations match theoretical values</expected>
</test_case>

<test_case id="TC-TNCS-02" type="unit" req_ref="REQ-TNCS-02">
  <description>Verify orbital distance calculation for various alignment scores</description>
  <steps>
    1. alignment_score = 1.0 → orbital_distance = PhysicsEngine.orbital_distance(1.0)
    2. Assert orbital_distance == 0.0
    3. alignment_score = 0.5 → orbital_distance = PhysicsEngine.orbital_distance(0.5)
    4. Assert orbital_distance == 0.5
    5. alignment_score = 0.0 → orbital_distance = PhysicsEngine.orbital_distance(0.0)
    6. Assert orbital_distance == 1.0
  </steps>
  <expected>Orbital distance correctly inverts alignment score (distance = 1 - score)</expected>
</test_case>

<test_case id="TC-TNCS-03" type="integration" req_ref="REQ-TNCS-03">
  <description>Verify North Star composite vector generation with weighted centroid</description>
  <steps>
    1. Create test embeddings:
       - mission_embeddings = [[0.5, 0.5, 0, ..., 0], [0.6, 0.4, 0, ..., 0]]
       - vision_embeddings = [[0.3, 0.7, 0, ..., 0]]
       - values_embeddings = [[0.8, 0.2, 0, ..., 0], [0.7, 0.3, 0, ..., 0], [0.9, 0.1, 0, ..., 0]]
    2. Compute centroids:
       - mission_centroid = mean(mission_embeddings) = [0.55, 0.45, 0, ..., 0]
       - vision_centroid = mean(vision_embeddings) = [0.3, 0.7, 0, ..., 0]
       - values_centroid = mean(values_embeddings) = [0.8, 0.2, 0, ..., 0]
    3. Compute North Star: north_star = 0.30×mission_centroid + 0.30×vision_centroid + 0.40×values_centroid
    4. Compute expected: [0.30×0.55 + 0.30×0.3 + 0.40×0.8, 0.30×0.45 + 0.30×0.7 + 0.40×0.2, 0, ..., 0]
    5. L2 normalize: north_star = north_star / ||north_star||
    6. Assert ||north_star|| == 1.0
    7. Assert north_star matches expected weighted centroid
  </steps>
  <expected>North Star is weighted centroid of MVV, L2-normalized to unit vector</expected>
</test_case>

<test_case id="TC-TNCS-04" type="integration" req_ref="REQ-TNCS-05">
  <description>Verify orbital velocity calculation from time-series alignment data</description>
  <steps>
    1. Insert alignment insight: employee_id="emp1", timestamp=2025-01-01 00:00:00, alignment_score=0.70
    2. Insert alignment insight: employee_id="emp1", timestamp=2025-01-08 00:00:00, alignment_score=0.80
    3. Call PhysicsEngine.compute_velocity(employee_id="emp1")
    4. Expected Δt = 7 days = 604800 seconds
    5. Expected velocity = (0.80 - 0.70) / 604800 = 1.65e-7
    6. Assert returned velocity == 1.65e-7 (within floating-point tolerance)
    7. Insert 3rd insight: timestamp=2025-01-15, alignment_score=0.75 (decreasing)
    8. Recompute velocity using last 2 insights (2025-01-08 and 2025-01-15)
    9. Expected velocity = (0.75 - 0.80) / 604800 = -8.27e-8 (negative, decay)
    10. Assert velocity < 0 (decay detected)
  </steps>
  <expected>Velocity correctly computes temporal derivative of alignment score</expected>
</test_case>

<test_case id="TC-TNCS-05" type="integration" req_ref="REQ-TNCS-06">
  <description>Verify orbital decay detection with 3 consecutive negative velocities</description>
  <steps>
    1. Insert 4 alignment insights for employee_id="emp1":
       - t1: score=0.80, velocity=0 (first measurement)
       - t2: score=0.75, velocity=-8.27e-8 (negative)
       - t3: score=0.70, velocity=-8.27e-8 (negative)
       - t4: score=0.65, velocity=-8.27e-8 (negative, 3rd consecutive)
    2. After t4 insertion, call PhysicsEngine.detect_orbital_decay(employee_id="emp1")
    3. Assert orbital_decay_detected == true
    4. Assert decay_alert generated with average velocity = -8.27e-8
    5. Insert t5: score=0.70, velocity=+8.27e-8 (positive, recovery)
    6. Rerun decay detection
    7. Assert orbital_decay_detected == false (decay cleared)
  </steps>
  <expected>Decay detected after 3 consecutive negative velocities, cleared on recovery</expected>
</test_case>

<test_case id="TC-TNCS-06" type="integration" req_ref="REQ-TNCS-07">
  <description>Verify autonomy radius violation detection and alerting</description>
  <steps>
    1. Configure orgunit.autonomy_radius = 0.25 for "Engineering" org unit
    2. Insert alignment insight: employee_id="eng1" (in Engineering), orbital_distance=0.30
    3. System checks: orbital_distance (0.30) > autonomy_radius (0.25) → violation
    4. Assert alert generated: {"employee_id": "eng1", "orbital_distance": 0.30, "autonomy_radius": 0.25}
    5. Insert alignment insight: employee_id="eng2" (in Engineering), orbital_distance=0.20
    6. System checks: 0.20 <= 0.25 → no violation
    7. Assert NO alert generated for eng2
    8. Configure Sales orgunit.autonomy_radius = 0.40
    9. Insert insight: employee_id="sales1" (in Sales), orbital_distance=0.35
    10. Assert NO alert (0.35 < 0.40)
  </steps>
  <expected>Autonomy radius violations correctly detected per org unit configuration</expected>
</test_case>

<test_case id="TC-TNCS-07" type="integration" req_ref="REQ-TNCS-10">
  <description>Verify North Star recomputation when MVV weights change</description>
  <steps>
    1. Initialize North Star with weights: mission=0.30, vision=0.30, values=0.40
    2. Compute initial North Star: north_star_v1
    3. Store in company_profile: north_star_vector=north_star_v1, north_star_version=1
    4. Submit alignment signal, verify alignment_score computed using north_star_v1
    5. Update weights: mission=0.25, vision=0.25, values=0.50
    6. Trigger North Star recomputation via PUT /v1/config/mvv-weights
    7. Verify new North Star computed: north_star_v2 (using new weights)
    8. Assert north_star_version incremented: 1 → 2
    9. Assert north_star_last_updated timestamp updated
    10. Submit new alignment signal
    11. Verify alignment_score computed using north_star_v2 (not north_star_v1)
    12. Query historical insights, verify old insights still reference north_star_version=1 (immutable)
  </steps>
  <expected>North Star recomputes on weight change, version tracked, historical data immutable</expected>
</test_case>

<test_case id="TC-TNCS-08" type="e2e" story_ref="US-TNCS-01">
  <description>End-to-end: Desktop Agent submits signal, alignment computed, orbital position stored</description>
  <steps>
    1. Setup: Create tenant with North Star configured (mission, vision, values uploaded)
    2. Desktop Agent generates embedding locally: signal_embedding = [0.6, 0.4, 0, ..., 0] (768 dims)
    3. Desktop Agent POSTs to /v1/insights:
       {
         "employee_id": "emp1",
         "signal_embedding": [0.6, 0.4, ...],
         "signal_hash": "abc123",
         "timestamp": "2025-01-15T10:00:00Z"
       }
    4. Server retrieves North Star from company_profile: north_star = [0.5, 0.5, 0, ..., 0]
    5. Server computes cosine_similarity:
       - dot_product = 0.6×0.5 + 0.4×0.5 = 0.30 + 0.20 = 0.50
       - magnitude_signal = sqrt(0.6² + 0.4²) = sqrt(0.52) = 0.721
       - magnitude_north_star = sqrt(0.5² + 0.5²) = sqrt(0.50) = 0.707
       - cosine_similarity = 0.50 / (0.721 × 0.707) = 0.981
    6. Server computes orbital_distance = 1 - 0.981 = 0.019
    7. Server stores in alignment_insights:
       - alignment_score = 0.981
       - orbital_position = {"angle": 45.0, "distance": 0.019, "velocity": 0.0}
    8. Server returns 201 Created: {"insight_id": "uuid", "alignment_score": 0.981, "orbital_distance": 0.019}
    9. Verify database record created with correct values
    10. Query /v1/dashboard/employee/emp1, verify orbital position rendered
  </steps>
  <expected>Complete workflow from signal submission to orbital visualization succeeds</expected>
</test_case>

<test_case id="TC-TNCS-09" type="error_handling" req_ref="REQ-TNCS-01">
  <description>Error handling: North Star undefined, alignment computation blocked</description>
  <steps>
    1. Create tenant with NO MVV documents uploaded (North Star = null)
    2. Desktop Agent POSTs alignment signal to /v1/insights
    3. Server attempts to retrieve North Star: SELECT north_star_vector FROM company_profile WHERE tenant_id='...'
    4. Query returns null
    5. Server returns 400 Bad Request:
       {
         "error": "north_star_undefined",
         "message": "Company North Star not configured. Please upload mission/vision/values documents.",
         "action_required": "admin_upload_mvv"
       }
    6. Verify NO record created in alignment_insights
    7. Verify WARN log entry: "Alignment blocked: North Star undefined"
    8. Desktop Agent queues signal for retry in 24 hours
  </steps>
  <expected>Alignment computation gracefully fails when North Star undefined, clear error returned</expected>
</test_case>

<test_case id="TC-TNCS-10" type="error_handling" req_ref="REQ-TNCS-01">
  <description>Error handling: Zero vector embedding submitted</description>
  <steps>
    1. Desktop Agent submits signal with zero vector: signal_embedding = [0.0, 0.0, ..., 0.0]
    2. Server computes magnitude: ||signal|| = 0.0
    3. Cosine similarity computation: (signal · north_star) / (||signal|| × ||north_star||) → division by zero
    4. Server detects zero magnitude: if np.linalg.norm(signal) == 0.0: raise ZeroVectorError
    5. Server returns 400 Bad Request:
       {
         "error": "zero_vector",
         "message": "Signal embedding is a zero vector (no semantic content).",
         "magnitude": 0.0
       }
    6. Verify NO database write
    7. Verify ERROR log: "Zero vector submitted"
  </steps>
  <expected>Zero vector gracefully rejected with clear error, no database corruption</expected>
</test_case>

</test_plan>

<integration_points>

<integration id="INT-TNCS-01">
  <component>Embedding Generation Service</component>
  <description>Physics engine depends on embedding service to provide L2-normalized 768-dim vectors for North Star and signal embeddings</description>
  <contract>
    - Input: raw text (mission/vision/values documents or communication signals)
    - Output: VECTOR(768) L2-normalized (||vector|| = 1.0)
    - Validation: No NaN values, no zero vectors
  </contract>
  <related_spec>SPEC-EMBED</related_spec>
</integration>

<integration id="INT-TNCS-02">
  <component>Tenant Database (company_profile table)</component>
  <description>Physics engine retrieves North Star vector and MVV weights from tenant-isolated database</description>
  <contract>
    - Query: SELECT north_star_vector, mission_weight, vision_weight, values_weight FROM company_profile WHERE tenant_id=?
    - Returns: north_star_vector (VECTOR(768)), weights (FLOAT sum=1.0)
    - Null handling: If north_star_vector IS NULL, block alignment computation
  </contract>
  <related_spec>SPEC-TENANT</related_spec>
</integration>

<integration id="INT-TNCS-03">
  <component>Dashboard Visualization (D3.js orbital renderer)</component>
  <description>Dashboard depends on physics engine to provide orbital position data (angle, distance, velocity) for constellation rendering</description>
  <contract>
    - Input: employee_id or orgunit_id
    - Output: orbital_position JSONB: {"angle": FLOAT, "distance": FLOAT, "velocity": FLOAT}
    - Performance: Query must return orbital positions for 100 employees in <100ms
  </contract>
  <related_spec>SPEC-DASH</related_spec>
</integration>

<integration id="INT-TNCS-04">
  <component>Webhook Engine (Entanglement)</component>
  <description>Physics engine triggers webhooks when orbital decay detected or autonomy radius violated</description>
  <contract>
    - Event types: orbital_decay, autonomy_radius_violation
    - Payload: {"employee_id": "uuid", "orbital_distance": FLOAT, "velocity": FLOAT, "timestamp": ISO8601}
    - Async delivery: Webhooks queued via Celery, retried on failure
  </contract>
  <related_spec>SPEC-WEBHOOK</related_spec>
</integration>

<integration id="INT-TNCS-05">
  <component>Analytics & Reporting</component>
  <description>Analytics queries depend on alignment_insights table for historical orbital data</description>
  <contract>
    - Table: alignment_insights (employee_id, timestamp, alignment_score, orbital_position JSONB)
    - Indexes: (employee_id, timestamp) for time-series queries
    - Export: CSV/JSON export of orbital data for custom analytics
  </contract>
  <related_spec>SPEC-DASH</related_spec>
</integration>

</integration_points>

<compliance_mapping>

<compliance_requirement id="COMP-MATH-01">
  <regulation>Mathematical Consistency Requirement (PRD §3.1)</regulation>
  <requirement>Server and Desktop Agent must produce identical alignment scores for identical signal+North Star pairs</requirement>
  <satisfied_by>
    - REQ-TNCS-01: Cosine similarity using identical formula
    - REQ-TNCS-03: North Star computed from same embedding model (nomic-embed-text-v1.5)
    - Both use L2-normalized vectors ensuring scale-invariance
  </satisfied_by>
</compliance_requirement>

<compliance_requirement id="COMP-PRIVACY-01">
  <regulation>Privacy-First Constraint (PRD §3.3)</regulation>
  <requirement>No text data sent to external APIs for alignment computation</requirement>
  <satisfied_by>
    - Physics engine operates purely on embeddings (no text processing)
    - Embeddings generated locally (SPEC-EMBED)
    - All computations use tenant-isolated data (SPEC-TENANT)
  </satisfied_by>
</compliance_requirement>

<compliance_requirement id="COMP-PERF-01">
  <regulation>Performance Requirement (PRD Appendix B)</regulation>
  <requirement>Alignment computation must complete within 10ms</requirement>
  <satisfied_by>
    - REQ-TNCS-01: Cosine similarity is O(n) operation for n=768 dimensions
    - Optimized numpy operations: np.dot() with BLAS acceleration
    - Target: <10ms per computation (measured via TC-TNCS-01)
  </satisfied_by>
</compliance_requirement>

</compliance_mapping>

<open_questions>

<question id="Q-TNCS-01" priority="medium">
  <question_text>Should orbital angle be computed from embedding space projection, or assigned sequentially?</question_text>
  <context>Orbital angle (0-360°) is needed for 2D visualization. Option 1: Project 768-dim embedding to 2D using PCA, derive angle from (x,y). Option 2: Assign angles sequentially (employee 1 at 0°, employee 2 at 10°, etc.)</context>
  <implications>
    - Option 1 (PCA): Angle has semantic meaning (employees with similar work cluster together)
    - Option 2 (Sequential): Simpler, faster, but angle is arbitrary
    - Dashboard impact: Option 1 creates clusters, Option 2 creates uniform distribution
  </implications>
  <decision_needed_by>Before implementing SPEC-DASH (dashboard visualization)</decision_needed_by>
</question>

<question id="Q-TNCS-02" priority="low">
  <question_text>Should alignment velocity be smoothed (moving average) to reduce noise?</question_text>
  <context>Raw velocity can fluctuate due to single outlier signals. Moving average (e.g., last 5 measurements) would smooth trends.</context>
  <implications>
    - Smoothing reduces false positive decay alerts
    - Smoothing introduces lag (slower to detect genuine decay)
    - Alternative: Use median velocity instead of mean
  </implications>
  <decision_needed_by>Phase 2 (after initial deployment, based on real-world data)</decision_needed_by>
</question>

<question id="Q-TNCS-03" priority="high">
  <question_text>What is the minimum time window for velocity calculation to avoid noise?</question_text>
  <context>Current spec says "insights separated by ≥1 hour" for velocity. Should this be 1 day? 1 week?</context>
  <implications>
    - Shorter window (1 hour): Faster velocity updates, but noisier
    - Longer window (1 week): Smoother trends, but slower to detect decay
    - Configurable per tenant?
  </implications>
  <decision_needed_by>Before implementing REQ-TNCS-05 (velocity calculation)</decision_needed_by>
</question>

</open_questions>

</functional_spec>
