<?xml version="1.0" encoding="UTF-8"?>
<functional_spec id="SPEC-DASHBOARD" version="1.0">

<metadata>
  <title>Dashboard (Cockpit) - TNCS Visualization Interface</title>
  <status>approved</status>
  <owner>Leapable Engineering Team</owner>
  <last_updated>2025-11-26</last_updated>
  <related_specs>
    <spec_ref>SPEC-TENANT</spec_ref>
    <spec_ref>SPEC-TNCS</spec_ref>
    <spec_ref>SPEC-AUTH</spec_ref>
  </related_specs>
  <implements_prd_sections>
    <section>8.0 Feature: The Dashboard (Cockpit)</section>
    <section>7.0 Feature: TNCS Physics Engine</section>
    <section>6.1.1 UI Components</section>
  </implements_prd_sections>
</metadata>

<overview>
The Dashboard (Cockpit) is the primary visual interface for managers and executives to monitor organizational alignment through the True North Constellation System (TNCS) physics-based visualization. This specification defines the real-time orbital mechanics visualization, alignment trend analytics, and interactive drill-down capabilities that transform abstract cultural metrics into actionable intelligence.

## What This Feature Accomplishes
The Cockpit renders organizational alignment as an interactive orbital system where the company's Mission, Vision, and Values (MVV) form the "Sun" at the center, and teams/individuals orbit at distances proportional to their alignment scores. The dashboard provides real-time visibility into cultural health, orbital decay alerts, and historical trend analysis across organizational hierarchies (Tenant → SubTenant → OrgUnit → Individual Employee).

## Why It Exists
Traditional culture dashboards present alignment as static bar charts or percentages, which fail to convey the dynamic nature of organizational behavior. The TNCS visualization leverages orbital mechanics metaphors to create intuitive understanding:
1. **Distance from Sun**: Closer orbits indicate stronger alignment with company values
2. **Orbital Velocity**: Positive velocity shows improving alignment, negative velocity indicates drift
3. **Orbital Decay**: Entities drifting away from the Sun trigger retention alerts
4. **Autonomy Radius**: Visual boundaries show acceptable alignment thresholds per team

This transforms abstract cosine similarity scores (0.0-1.0) into visual patterns managers can act on: "Sarah's orbit is decaying rapidly" is more actionable than "Sarah's alignment score dropped from 0.82 to 0.71."

## Who Benefits
- **Managers**: Monitor team alignment in real-time, receive alerts when team members drift beyond autonomy radius
- **Executives**: View cross-organizational rollup (Enterprise tier only), identify misaligned departments
- **HR Teams**: Proactive retention insights—identify disengaged employees before voluntary attrition
- **Individual Contributors**: Personal alignment dashboard shows self-assessment and historical trends

## Architectural Principles
1. **Real-Time Updates**: WebSocket subscription delivers new alignment insights within 2 seconds of computation
2. **Physics-Based Rendering**: D3.js force simulation accurately renders orbital mechanics (gravity, velocity, decay)
3. **Hierarchical Drill-Down**: Click OrgUnit → view individual employees → view individual insights
4. **Responsive Design**: Optimized for desktop (primary), tablet (secondary), mobile (read-only)
5. **Tenant-Scoped Data**: All queries filtered by tenant_id—no cross-tenant data leakage
6. **Accessibility**: WCAG 2.1 AA compliance (keyboard navigation, screen reader support, color contrast)
</overview>

<user_stories>

<story id="US-DASH-01" priority="must-have">
  <narrative>
    As a manager monitoring my team's alignment
    I want to view a real-time TNCS orbital visualization showing each team member as a planet
    So that I can quickly identify who is drifting from our core values and take corrective action
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am a manager logged into the Dashboard with access to OrgUnit "Backend Engineering Team" (15 employees)</given>
      <when>The dashboard loads the TNCS visualization</when>
      <then>
        - The center of the visualization displays the "North Star" (Sun icon) representing our MVV composite
        - 15 planets orbit the Sun, each labeled with an employee name
        - Orbital distance is proportional to alignment score: distance = 1 - cosine_similarity
        - Employees with score 0.9 orbit close (10% of max radius)
        - Employees with score 0.5 orbit far (50% of max radius)
        - Each planet shows color-coded health: green (>0.8), yellow (0.6-0.8), red (<0.6)
        - Autonomy radius threshold is rendered as a dashed circle (default: 0.3 → 70% from center)
        - Planets beyond the autonomy radius pulse red (alert state)
        - The visualization animates smoothly (60 FPS on modern browsers)
        - Initial load time is under 3 seconds on 3G connection
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>The TNCS visualization is displayed with 15 employees</given>
      <when>I hover over a specific planet (e.g., "Sarah Johnson")</when>
      <then>
        - A tooltip appears showing:
          - Employee name: "Sarah Johnson"
          - Current alignment score: 0.72
          - Orbital velocity: -0.05 (declining)
          - Trend indicator: ↓ (downward arrow)
          - Last assessment: "2 hours ago"
          - Distance from Sun: "28% (within autonomy radius)"
        - The planet highlights (increased size/glow)
        - Other planets dim slightly (focus on hovered planet)
        - Tooltip follows mouse movement
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I click on a planet representing employee "Sarah Johnson"</given>
      <when>The click event fires</when>
      <then>
        - The dashboard navigates to Sarah's individual alignment detail view
        - Detail view shows:
          - 30-day alignment score trend chart (line graph)
          - Breakdown by MVV component: mission (0.75), vision (0.68), values (0.73)
          - Recent assessed interactions (last 10): type, timestamp, score
          - Orbital position history (animated replay of orbit over time)
        - A "Back to Team View" breadcrumb appears
        - The detail view loads within 1 second
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>The dashboard is open with the TNCS visualization active</given>
      <when>A new alignment insight arrives via WebSocket (employee "Tom Martinez" score updated from 0.65 → 0.58)</when>
      <then>
        - Tom's planet smoothly animates outward (increased orbital distance)
        - Planet color transitions from yellow to red (score dropped below 0.6)
        - Orbital velocity indicator updates to show negative velocity
        - A subtle notification appears: "Tom Martinez alignment decreased (-0.07)"
        - The notification auto-dismisses after 5 seconds
        - No full page reload occurs (real-time update)
      </then>
    </criterion>

    <criterion id="AC-05">
      <given>I am viewing the TNCS dashboard during off-hours when no new alignment data arrives</given>
      <when>No Desktop Agents submit new insights for 4 hours</when>
      <then>
        - The dashboard displays a timestamp: "Last updated: 4 hours ago"
        - Planets remain in their last computed positions (no stale animation)
        - A subtle indicator shows "Waiting for new data..."
        - The dashboard does NOT show loading spinner continuously
        - WebSocket connection remains open (heartbeat every 30 seconds)
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-DASH-02" priority="should-have">
  <narrative>
    As a manager analyzing alignment trends over time
    I want to filter the dashboard by time range (day, week, month, quarter)
    So that I can see how my team's alignment has evolved and identify patterns
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am viewing the TNCS dashboard for "Backend Engineering Team"</given>
      <when>I click the time range selector dropdown in the top-right corner</when>
      <then>
        - A dropdown menu appears with options:
          - Last 24 Hours
          - Last 7 Days (default)
          - Last 30 Days
          - Last 90 Days (Quarter)
          - Custom Range (date picker)
        - The currently selected range (Last 7 Days) is highlighted
        - Dropdown has clear visual affordance (downward caret icon)
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>The time range is currently "Last 7 Days"</given>
      <when>I select "Last 30 Days" from the dropdown</when>
      <then>
        - The dashboard queries alignment_insights table: WHERE assessment_timestamp >= NOW() - INTERVAL '30 days'
        - Orbital positions recalculate based on 30-day average alignment scores
        - Orbital velocity is computed as d(score)/dt over the 30-day window
        - The TNCS visualization re-renders with updated positions (smooth transition animation)
        - A loading indicator appears for 500ms-2s during query execution
        - The time range selector updates to show "Last 30 Days" as active
        - URL updates to include time range: ?timeRange=30d (shareable link)
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I select "Custom Range" from the time range dropdown</given>
      <when>A date picker modal appears</when>
      <then>
        - Two date inputs are displayed: "Start Date" and "End Date"
        - Date pickers use native HTML5 date inputs (accessible, mobile-friendly)
        - Default start date is 30 days ago, end date is today
        - Validation enforces: start_date < end_date, max range is 365 days
        - A "Apply" button confirms selection, "Cancel" dismisses modal
        - Invalid ranges show error message: "Date range cannot exceed 365 days"
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I set a custom range: 2024-10-01 to 2024-10-31 (31 days in October)</given>
      <when>I click "Apply"</when>
      <then>
        - Dashboard queries alignment data for October only
        - Orbital positions reflect October alignment (not current month)
        - Time range selector displays: "Oct 1 - Oct 31, 2024"
        - Historical trend charts show October data
        - URL updates: ?startDate=2024-10-01&endDate=2024-10-31
        - I can share this URL with executives to review October performance
      </then>
    </criterion>

    <criterion id="AC-05">
      <given>I select "Last 24 Hours" time range for a team that had zero alignment signals in the past day (weekend/off-hours)</given>
      <when>The dashboard queries recent insights</when>
      <then>
        - Query returns zero results: SELECT COUNT(*) FROM alignment_insights WHERE orgunit_id = 'team_id' AND assessment_timestamp >= NOW() - INTERVAL '24 hours'
        - Dashboard displays placeholder: "No alignment data in the last 24 hours. Showing last available data from 2 days ago."
        - TNCS visualization shows last computed positions (does NOT render empty state)
        - A timestamp clarifies: "Positions as of: Nov 24, 2025 3:42 PM"
        - No error message appears (this is expected behavior for off-hours)
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-DASH-03" priority="must-have">
  <narrative>
    As a manager responsible for multiple teams
    I want to drill down from OrgUnit-level view to individual employee detail
    So that I can investigate root causes of alignment issues
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am logged in with Manager role having access to 3 OrgUnits: "Backend Team", "Frontend Team", "DevOps Team"</given>
      <when>The dashboard loads at the default hierarchy level</when>
      <then>
        - The TNCS visualization shows 3 planets representing the 3 OrgUnits (aggregate view)
        - Each OrgUnit planet's position is the mean alignment score of all employees in that team
        - OrgUnit planets are labeled: "Backend (12 members)", "Frontend (8 members)", "DevOps (5 members)"
        - Planet size is proportional to team size (larger teams = larger planets)
        - A breadcrumb shows current level: "All Teams"
        - A dropdown allows switching hierarchy: "View by: Team | Individual"
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I click on the "Backend Team" planet in the OrgUnit aggregate view</given>
      <when>The click event fires</when>
      <then>
        - The dashboard transitions to individual employee view for Backend Team
        - The TNCS visualization now shows 12 planets (one per Backend Team employee)
        - Breadcrumb updates: "All Teams > Backend Team"
        - The "Back to All Teams" button appears in the top-left
        - URL updates: /dashboard/orgunit/backend-team
        - The time range selector persists (e.g., if "Last 30 Days" was selected, it remains active)
        - Transition animation: zoom into Backend Team planet, then split into 12 employee planets
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I am viewing the individual employee view for "Backend Team" (12 employees)</given>
      <when>I click on employee "Sarah Johnson"</when>
      <then>
        - The dashboard navigates to Sarah's individual detail page
        - Breadcrumb updates: "All Teams > Backend Team > Sarah Johnson"
        - Detail page shows:
          - TNCS mini-visualization (Sarah's orbit only, with North Star)
          - 30-day alignment trend line chart (score vs time)
          - MVV breakdown table: Mission (0.75), Vision (0.68), Values (0.73 avg across 3 values)
          - Individual value scores: Integrity (0.80), Innovation (0.68), Collaboration (0.72)
          - Recent assessed interactions table (last 20):
            - Columns: Date, Type (email/meeting), Summary, Score
            - Click row to expand full context (signal_summary field)
          - Orbital velocity gauge: -0.05 (declining)
          - Decay rate indicator: "Moderate risk" (yellow)
        - A "Provide Feedback" button allows Sarah to dispute assessments (if logged in as Sarah)
        - URL: /dashboard/employee/sarah-johnson
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I am on Sarah's individual detail page</given>
      <when>I click the "Back to Backend Team" link in the breadcrumb</when>
      <then>
        - Dashboard returns to Backend Team individual employee view (12 planets)
        - Sarah's planet is highlighted briefly (2-second glow effect) to orient user
        - Time range selection is preserved
        - No full page reload (SPA navigation)
      </then>
    </criterion>

    <criterion id="AC-05">
      <given>I am viewing "All Teams" aggregate view with OrgUnits</given>
      <when>I click the hierarchy dropdown and select "View by: Individual (All)"</when>
      <then>
        - Dashboard bypasses OrgUnit level, shows all employees across all teams (25 employees total)
        - Warning message appears: "Showing 25 employees. For better performance, filter by team."
        - Each planet is color-coded by team: Backend (blue), Frontend (green), DevOps (orange)
        - A legend explains color coding
        - If employee count exceeds 50, dashboard prompts: "Too many employees to visualize. Please select a specific team."
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-DASH-04" priority="should-have">
  <narrative>
    As a manager monitoring team health
    I want to receive in-app alerts when an employee's orbit decays beyond the autonomy radius
    So that I can intervene proactively before disengagement leads to attrition
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am viewing the TNCS dashboard for "Backend Team" with autonomy radius configured at 0.3 (default)</given>
      <when>Employee "Tom Martinez" receives a new alignment score of 0.55 (orbital distance = 1 - 0.55 = 0.45, exceeds 0.3 threshold)</when>
      <then>
        - The dashboard receives WebSocket event: {type: "decay_alert", employee_id: "tom_uuid", score: 0.55, distance: 0.45}
        - Tom's planet visually crosses the autonomy radius boundary (red dashed circle)
        - Planet begins pulsing red (CSS animation)
        - An alert notification slides in from the top-right:
          - Icon: ⚠️ (warning)
          - Title: "Orbital Decay Alert"
          - Message: "Tom Martinez has drifted beyond autonomy radius (distance: 0.45)"
          - Action buttons: "View Details" | "Dismiss"
        - Alert auto-dismisses after 10 seconds if no action taken
        - Alert is logged in tenant database: decay_alerts table {employee_id, timestamp, distance, dismissed: false}
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I click "View Details" on the orbital decay alert for Tom Martinez</given>
      <when>The button click event fires</when>
      <then>
        - Dashboard navigates to Tom's individual detail page
        - Alert notification dismisses
        - decay_alerts record is marked: dismissed=true, dismissed_at=NOW()
        - Tom's detail page highlights the decay issue:
          - Red banner: "⚠️ This employee is beyond autonomy radius. Consider immediate 1-on-1."
          - Trend chart shows sharp decline over past 7 days
          - Suggested actions displayed:
            - Schedule 1-on-1 meeting
            - Review recent work assignments
            - Check for external stressors
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I have dismissed an orbital decay alert for Tom Martinez</given>
      <when>I later return to the dashboard</when>
      <then>
        - The alert does NOT reappear (dismissed alerts are tracked)
        - Tom's planet still displays red pulsing (visual indicator remains)
        - An alert history panel shows dismissed alerts:
          - "Tom Martinez - Orbital decay - Nov 25, 3:42 PM - Dismissed by Manager Name"
        - I can click "Alert History" in the top-right to review past 30 days of alerts
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>Multiple employees trigger decay alerts simultaneously (3 employees cross autonomy radius within 5 minutes)</given>
      <when>Dashboard receives 3 WebSocket decay_alert events in rapid succession</when>
      <then>
        - Alerts are stacked vertically in the notification area (max 3 visible)
        - If more than 3 alerts, a summary notification appears: "⚠️ 5 total decay alerts. View all →"
        - Clicking summary opens a modal with all 5 alerts listed
        - Each alert can be dismissed individually or "Dismiss All" button is available
        - Critical alerts (distance > 0.6) are prioritized at the top
        - Sound notification plays once (not per-alert to avoid annoyance)
      </then>
    </criterion>

    <criterion id="AC-05">
      <given>I am a manager who wants to customize the autonomy radius threshold for my team</given>
      <when>I navigate to Team Settings > Autonomy Configuration</when>
      <then>
        - A slider allows adjusting autonomy radius: range 0.1 to 0.5 (default: 0.3)
        - Preview visualization shows how the boundary would change
        - Current employee count beyond threshold is displayed: "2 of 12 employees currently exceed 0.3"
        - Increasing threshold to 0.4 shows: "0 of 12 employees would exceed 0.4 (more lenient)"
        - Decreasing threshold to 0.2 shows: "5 of 12 employees would exceed 0.2 (stricter)"
        - Save button updates orgunit.autonomy_radius in database
        - TNCS visualization updates immediately with new boundary circle
      </then>
    </criterion>
  </acceptance_criteria>
</story>

<story id="US-DASH-05" priority="could-have">
  <narrative>
    As an executive with cross-organizational access (Enterprise tier only)
    I want to view a rollup dashboard aggregating alignment across all SubTenants and OrgUnits
    So that I can identify misaligned departments and compare divisional performance
  </narrative>

  <acceptance_criteria>
    <criterion id="AC-01">
      <given>I am logged in as Executive with role="executive" and tenant tier="enterprise"</given>
      <when>I access the dashboard home page</when>
      <then>
        - A "Company Overview" tab appears (in addition to "My Team" tab for managers)
        - Clicking "Company Overview" loads cross-organizational rollup view
        - TNCS visualization shows SubTenants as planets (not individual employees)
        - Example: Acme Corp has 3 SubTenants:
          - Acme Engineering (150 employees, avg alignment: 0.78)
          - Acme Sales (80 employees, avg alignment: 0.65)
          - Acme Operations (50 employees, avg alignment: 0.82)
        - Each SubTenant planet is sized proportionally to employee count
        - Clicking a SubTenant drills down to OrgUnit view within that division
      </then>
    </criterion>

    <criterion id="AC-02">
      <given>I am viewing the Company Overview rollup</given>
      <when>I click on "Acme Sales" SubTenant planet (avg alignment: 0.65, the lowest)</when>
      <then>
        - Dashboard drills down to Acme Sales OrgUnit breakdown
        - TNCS shows 5 OrgUnits within Sales:
          - Enterprise Sales (0.72)
          - SMB Sales (0.58) ← clearly misaligned
          - Sales Ops (0.68)
          - Sales Engineering (0.75)
          - Customer Success (0.62)
        - Breadcrumb: "Company Overview > Acme Sales"
        - I can click "SMB Sales" to further drill into individual contributors (12 employees)
        - A heatmap sidebar shows alignment by time: sales alignment drops every quarter-end (pattern recognition)
      </then>
    </criterion>

    <criterion id="AC-03">
      <given>I am viewing the Company Overview rollup with 3 SubTenants</given>
      <when>I enable "Comparison Mode" toggle in the top-right</when>
      <then>
        - A side-by-side panel appears showing:
          - SubTenant alignment scores (bar chart)
          - Trend over past quarter (line chart per SubTenant)
          - Statistical summary:
            - Company average: 0.75
            - Highest: Operations (0.82)
            - Lowest: Sales (0.65)
            - Std deviation: 0.09
        - The TNCS visualization remains on the left, comparison panel on the right
        - I can export comparison data as CSV: "Download Alignment Report"
      </then>
    </criterion>

    <criterion id="AC-04">
      <given>I am a manager (not executive) with access only to my team</given>
      <when>I attempt to access /dashboard/company-overview URL directly</when>
      <then>
        - Dashboard returns 403 Forbidden
        - Error message: "Company Overview requires Executive role. Contact your admin for access."
        - I am redirected to my team's dashboard: /dashboard/orgunit/my-team
        - Access attempt is logged: {user_id, attempted_url, denied_reason: "insufficient_role"}
      </then>
    </criterion>

    <criterion id="AC-05">
      <given>I am an executive viewing Company Overview for a Starter tier tenant (no SubTenants, only OrgUnits)</given>
      <when>The dashboard queries the organizational hierarchy</when>
      <then>
        - Query detects tenant tier = "starter" (no SubTenant support)
        - Company Overview displays OrgUnits directly (bypasses SubTenant level)
        - Note displays: "Company Overview shows all teams. SubTenant grouping available on Enterprise tier."
        - Functionality is otherwise identical (aggregate → OrgUnit → Individual drill-down)
      </then>
    </criterion>
  </acceptance_criteria>
</story>

</user_stories>

<requirements>

<requirement id="REQ-DASHBOARD-01" story_ref="US-DASH-01" priority="must">
  <description>Dashboard MUST render TNCS orbital visualization using D3.js with smooth 60 FPS animation on modern browsers</description>
  <rationale>The physics-based visualization is the core value proposition of the Cockpit. D3.js provides precise control over force simulations (gravity, velocity, collisions) and SVG rendering. 60 FPS ensures smooth orbital motion without jank, critical for user trust in real-time data.</rationale>
  <validation>
    - Measure FPS during orbital animation using Chrome DevTools Performance profiler
    - Assert FPS >= 55 (allowing 5 FPS margin for browser variations)
    - Test with 50 employees (stress test): FPS should remain >= 45
    - Verify smooth transitions when planets change position (no abrupt jumps)
  </validation>
</requirement>

<requirement id="REQ-DASHBOARD-02" story_ref="US-DASH-01" priority="must">
  <description>Visualization MUST show entities (employees/OrgUnits) as planets orbiting North Star (Sun), with orbital distance proportional to alignment score (distance = 1 - cosine_similarity)</description>
  <rationale>The orbital metaphor translates abstract cosine similarity into intuitive spatial relationships. Distance formula (1 - similarity) ensures: score 1.0 = zero distance (perfect alignment), score 0.0 = maximum distance (orthogonal). Visual proximity communicates alignment strength instantly.</rationale>
  <validation>
    - Create test employee with alignment score 0.9
    - Measure rendered orbital radius from Sun center
    - Assert radius = (1 - 0.9) × max_radius = 0.1 × max_radius (10% from center)
    - Repeat for score 0.5: assert radius = 0.5 × max_radius (50% from center)
    - Verify planets never overlap (collision detection enabled)
  </validation>
</requirement>

<requirement id="REQ-DASHBOARD-03" story_ref="US-DASH-01" priority="must">
  <description>Dashboard MUST display composite alignment score (0.0-1.0) with color-coded health indicators: green (>0.8), yellow (0.6-0.8), red (<0.6)</description>
  <rationale>Numerical scores lack immediate emotional impact. Color coding provides instant visual triage: green = healthy, yellow = monitor, red = urgent intervention. Thresholds align with industry retention risk benchmarks (scores <0.6 correlate with 2x attrition risk).</rationale>
  <validation>
    - Create test employee with score 0.85 (should be green)
    - Verify planet fill color is #22C55E (Tailwind green-500)
    - Create test employee with score 0.72 (should be yellow)
    - Verify planet fill color is #EAB308 (Tailwind yellow-500)
    - Create test employee with score 0.45 (should be red)
    - Verify planet fill color is #EF4444 (Tailwind red-500)
    - Verify colors meet WCAG AA contrast ratio against background (4.5:1)
  </validation>
</requirement>

<requirement id="REQ-DASHBOARD-04" story_ref="US-DASH-02" priority="should">
  <description>Dashboard MUST support time range filtering: Last 24 Hours, Last 7 Days, Last 30 Days, Last 90 Days, Custom Range (date picker)</description>
  <rationale>Alignment trends over time reveal patterns invisible in point-in-time snapshots. Weekly view (default) balances recency with trend visibility. Custom range enables quarterly reviews, performance evaluations, and post-incident analysis.</rationale>
  <validation>
    - Select "Last 30 Days" filter
    - Verify API query includes: WHERE assessment_timestamp >= NOW() - INTERVAL '30 days'
    - Verify TNCS visualization updates with 30-day aggregated scores
    - Verify orbital velocity is computed as d(score)/dt over 30-day window
    - Select "Custom Range": 2024-10-01 to 2024-10-31
    - Verify query filters: WHERE assessment_timestamp BETWEEN '2024-10-01' AND '2024-10-31'
    - Verify URL updates with time range params (shareable link)
  </validation>
</requirement>

<requirement id="REQ-DASHBOARD-05" story_ref="US-DASH-04" priority="should">
  <description>Autonomy radius threshold MUST be visualized as a dashed orbital boundary circle, with configurable threshold per OrgUnit (default: 0.3)</description>
  <rationale>Autonomy radius represents "acceptable deviation" from perfect alignment. Visualizing the boundary clarifies expectations: entities within the circle are healthy, entities outside require attention. Per-OrgUnit configuration accounts for role differences (creative teams may have wider radius than compliance teams).</rationale>
  <validation>
    - Set OrgUnit autonomy_radius = 0.3
    - Verify dashed circle rendered at radius = 0.3 × max_radius from Sun
    - Verify circle color is red (#EF4444) with opacity 0.5
    - Verify dashed pattern: stroke-dasharray="10,5"
    - Create employee with orbital distance = 0.45 (beyond 0.3 threshold)
    - Verify planet pulses red (CSS animation: scale(1.0) → scale(1.2) every 1.5s)
    - Update autonomy_radius to 0.5
    - Verify boundary circle smoothly animates to new radius
  </validation>
</requirement>

<requirement id="REQ-DASHBOARD-06" story_ref="US-DASH-01" priority="should">
  <description>Initial dashboard load MUST complete under 3 seconds on 3G connection (as measured by Lighthouse throttling)</description>
  <rationale>Managers access dashboards frequently throughout the day. Load times >3s cause abandonment and reduce usage. 3G baseline ensures global accessibility (not just high-speed corporate networks). Optimization techniques: SSR (Next.js), code splitting, image optimization, CDN caching.</rationale>
  <validation>
    - Run Lighthouse audit with 3G throttling (1.6 Mbps down, 750 Kbps up, 150ms RTT)
    - Measure Time to Interactive (TTI)
    - Assert TTI < 3000ms
    - Measure First Contentful Paint (FCP)
    - Assert FCP < 1500ms
    - Verify bundle size: main.js < 200KB gzipped
    - Verify TNCS visualization lazy-loads (not in critical path)
  </validation>
</requirement>

<requirement id="REQ-DASHBOARD-07" story_ref="US-DASH-01" priority="should">
  <description>Dashboard MUST support real-time updates via WebSocket subscription, delivering new alignment insights within 2 seconds of computation</description>
  <rationale>Stale dashboards erode trust. Real-time updates enable managers to see alignment changes as they happen (e.g., post-meeting score updates). WebSocket provides low-latency push (vs polling overhead). 2-second SLA accounts for: insight computation (500ms) + WebSocket delivery (200ms) + UI rendering (300ms) + buffer (1000ms).</rationale>
  <validation>
    - Establish WebSocket connection: ws://api.leapable.com/v1/dashboard/stream?orgunit_id={uuid}
    - Simulate new insight: INSERT INTO alignment_insights (employee_id, composite_score, assessment_timestamp)
    - Start timer on INSERT
    - Wait for WebSocket message: {type: "insight_update", employee_id, new_score}
    - Stop timer on message receipt
    - Assert latency < 2000ms
    - Verify TNCS visualization updates without page reload
    - Verify planet smoothly animates to new position (no jump)
  </validation>
</requirement>

<requirement id="REQ-DASHBOARD-08" story_ref="US-DASH-05" priority="could">
  <description>Vector Explorer MUST support dimensionality reduction visualization (t-SNE or UMAP) for 768-dimensional embeddings projected to 2D scatter plot</description>
  <rationale>Advanced users (data scientists, executives) want to explore embedding space directly. Dimensionality reduction (t-SNE/UMAP) projects 768-dim vectors to 2D while preserving semantic clustering. This reveals hidden patterns: "Engineering values cluster separately from Sales values" or "Employee X's recent communications diverge from company values."</rationale>
  <validation>
    - Navigate to Dashboard > Advanced > Vector Explorer
    - Load 100 recent alignment_insights embeddings (768-dim vectors)
    - Apply UMAP reduction: UMAP(n_components=2, n_neighbors=15, min_dist=0.1)
    - Verify 2D scatter plot rendered with D3.js
    - Each point represents an alignment insight, colored by score (green/yellow/red)
    - Hover over point shows: employee name, timestamp, score, signal summary
    - Verify reduction computation completes <5 seconds for 100 vectors
    - Verify visual clustering: high-score insights cluster together, low-score outliers visible
  </validation>
</requirement>

</requirements>

<edge_cases>

<edge_case id="EC-DASH-01" req_ref="REQ-DASHBOARD-02">
  <scenario>Team has only 1 employee: visualization attempts to render a single planet orbiting the Sun</scenario>
  <expected_behavior>
    - Single planet renders correctly at orbital distance = 1 - score
    - D3 force simulation does NOT cause jitter (no collision forces needed for 1 planet)
    - Orbital velocity is computed from historical data (if available)
    - If employee has only 1 alignment insight (no trend data), velocity = 0.0
    - Tooltip shows "Insufficient data for velocity calculation" with info icon
    - No error occurs, visualization degrades gracefully
  </expected_behavior>
</edge_case>

<edge_case id="EC-DASH-02" req_ref="REQ-DASHBOARD-04">
  <scenario>User selects time range "Last 24 Hours" but team had zero alignment signals during that period (weekend/off-hours)</scenario>
  <expected_behavior>
    - Query returns zero rows: SELECT * FROM alignment_insights WHERE orgunit_id = '...' AND assessment_timestamp >= NOW() - INTERVAL '24 hours'
    - Dashboard detects empty result set
    - Fallback query executes: retrieve last available insights (within past 7 days)
    - Placeholder message displays: "No new data in last 24 hours. Showing last available positions from 2 days ago."
    - TNCS visualization shows last computed orbital positions (frozen, not animated)
    - Timestamp clarifies: "Last updated: Nov 24, 2025 3:42 PM"
    - No empty state or error message—data still visible
  </expected_behavior>
</edge_case>

<edge_case id="EC-DASH-03" req_ref="REQ-DASHBOARD-07">
  <scenario>WebSocket connection drops mid-session (network interruption, server restart)</scenario>
  <expected_behavior>
    - WebSocket client detects disconnection via onclose event
    - Client immediately attempts reconnection with exponential backoff (1s, 2s, 4s, 8s, max 30s)
    - During reconnection, a banner appears: "⚠️ Real-time updates paused. Reconnecting..."
    - After 3 failed reconnection attempts, banner updates: "Unable to establish real-time connection. Dashboard will refresh every 60 seconds."
    - Fallback polling mode activates: API requests every 60s for new insights
    - When WebSocket reconnects, banner dismisses: "✓ Real-time updates resumed"
    - Polling stops, WebSocket push resumes
    - No data loss: missed insights are fetched via catch-up query on reconnect
  </expected_behavior>
</edge_case>

<edge_case id="EC-DASH-04" req_ref="REQ-DASHBOARD-03">
  <scenario>Employee has alignment score exactly 0.6 (boundary between yellow and red color thresholds)</scenario>
  <expected_behavior>
    - Color logic evaluates: score < 0.6 → red, score >= 0.6 → yellow
    - Score 0.6 renders as yellow (inclusive lower bound)
    - No flickering or undefined color state
    - Consistent threshold application across all visualizations (TNCS, trend charts, alerts)
    - If score transitions from 0.61 → 0.59, color smoothly transitions yellow → red (CSS transition: 300ms)
  </expected_behavior>
</edge_case>

<edge_case id="EC-DASH-05" req_ref="REQ-DASHBOARD-05">
  <scenario>Manager configures autonomy radius to 0.1 (very strict) and 11 of 12 employees exceed the threshold</scenario>
  <expected_behavior>
    - TNCS visualization shows 11 planets pulsing red (beyond autonomy radius)
    - Dashboard displays warning: "⚠️ 11 of 12 employees exceed autonomy radius (0.1). Consider adjusting threshold or addressing widespread alignment issues."
    - Alert notification does NOT trigger 11 separate alerts (would be overwhelming)
    - Single summary alert appears: "⚠️ 11 employees beyond autonomy radius. View all →"
    - Clicking summary opens a modal with all 11 employees listed, sorted by distance (worst first)
    - Autonomy configuration UI shows preview: "Setting threshold to 0.1 will flag 11 employees (92%)"
    - Recommendation appears: "Typical autonomy radius is 0.3. Thresholds <0.2 may generate excessive alerts."
  </expected_behavior>
</edge_case>

<edge_case id="EC-DASH-06" req_ref="REQ-DASHBOARD-06">
  <scenario>Dashboard loads for a large team (50 employees) on a low-end device (2015 laptop with integrated graphics)</scenario>
  <expected_behavior>
    - D3 force simulation detects performance degradation (FPS drops below 30)
    - Auto-optimization kicks in:
      - Disable collision detection (simplify physics)
      - Reduce animation frame rate to 30 FPS (still acceptable)
      - Disable planet glow effects (reduce GPU load)
    - Performance notice appears: "Performance mode enabled for large team. Animations simplified."
    - User can toggle "High Performance Mode" off in settings (force full animations)
    - If team exceeds 100 employees, TNCS visualization switches to static mode (no animation)
    - Static mode shows snapshot positions with "Play Animation" button for on-demand playback
  </expected_behavior>
</edge_case>

<edge_case id="EC-DASH-07" req_ref="REQ-DASHBOARD-08">
  <scenario>User attempts to load Vector Explorer with 10,000 embeddings (massive dataset, will crash browser if not handled)</scenario>
  <expected_behavior>
    - Vector Explorer pre-flight check: COUNT(*) FROM alignment_insights WHERE orgunit_id = '...'
    - If count > 1000, display warning modal:
      - "Vector Explorer supports up to 1000 data points. Your selection includes 10,000 insights."
      - Options:
        - "Sample 1000 random insights" (default)
        - "Show most recent 1000 insights"
        - "Apply additional filters (date range, employee)"
    - User selects "Most recent 1000"
    - Query adds LIMIT 1000 ORDER BY assessment_timestamp DESC
    - UMAP reduction proceeds with 1000 vectors
    - Visualization renders successfully without browser crash
    - Disclaimer shown: "Displaying 1000 of 10,000 total insights (most recent)"
  </expected_behavior>
</edge_case>

<edge_case id="EC-DASH-08" req_ref="REQ-DASHBOARD-01">
  <scenario>User opens dashboard on mobile device (360px viewport width, touch-only input)</scenario>
  <expected_behavior>
    - Responsive breakpoint detected: width < 768px → mobile layout
    - TNCS visualization switches to simplified view:
      - List view replaces orbital visualization (interactive SVG too small on mobile)
      - List shows employees sorted by alignment score (high to low)
      - Each row: Name | Score | Trend arrow | Color badge
    - Tap employee row navigates to detail page (same as desktop click)
    - Time range selector becomes horizontal scrollable tabs (not dropdown)
    - WebSocket real-time updates still functional
    - Mobile optimization notice: "Interactive visualization available on desktop"
    - User can request "Desktop View" via toggle (shows TNCS but may be cramped)
  </expected_behavior>
</edge_case>

</edge_cases>

<error_states>

<error id="ERR-DASH-01" http_code="403">
  <condition>User attempts to access OrgUnit dashboard without authorization (e.g., manager tries to view another manager's team)</condition>
  <message>{"error": "access_denied", "message": "You do not have permission to view this team's dashboard."}</message>
  <recovery>
    - Dashboard returns 403 Forbidden
    - User is redirected to their authorized team dashboard
    - Access attempt is logged: {user_id, attempted_orgunit_id, denied_reason: "insufficient_permissions"}
    - Error message displayed: "Access denied. You can only view teams you manage. Contact your admin to request access."
  </recovery>
  <logging>
    level: WARN
    message: "Unauthorized dashboard access attempt"
    context: {user_id, user_role, attempted_orgunit_id, authorized_orgunit_ids}
  </logging>
</error>

<error id="ERR-DASH-02" http_code="400">
  <condition>User selects invalid custom date range (start_date > end_date or range exceeds 365 days)</condition>
  <message>{"error": "invalid_date_range", "message": "Start date must be before end date, and range cannot exceed 365 days."}</message>
  <recovery>
    - Date picker validation prevents form submission
    - Error message appears below date inputs: "Invalid date range. Start date (2024-12-01) must be before end date (2024-11-01)."
    - Inputs are highlighted red (accessibility: aria-invalid="true")
    - User corrects date range
    - Validation clears on valid input
    - No API request is made with invalid dates
  </recovery>
  <logging>
    level: INFO
    message: "Invalid date range submitted"
    context: {user_id, start_date, end_date, validation_error}
  </logging>
</error>

<error id="ERR-DASH-03" http_code="500">
  <condition>TNCS visualization fails to render due to D3.js error (corrupt data, browser incompatibility)</condition>
  <message>{"error": "visualization_error", "message": "Unable to render visualization. Please refresh or contact support.", "correlation_id": "uuid"}</message>
  <recovery>
    - D3 rendering wrapped in try-catch block
    - Error caught, logged with stack trace
    - Dashboard displays fallback UI:
      - Error banner: "⚠️ Visualization failed to load. Showing table view instead."
      - Table view displays alignment data (sortable, filterable)
      - "Retry Visualization" button allows user to re-attempt rendering
    - Correlation ID displayed: "Error ID: abc-123 (provide to support)"
    - Error sent to Sentry with full context (browser, data sample, D3 version)
    - Operations team receives alert if error rate exceeds 1% of dashboard loads
  </recovery>
  <logging>
    level: ERROR
    message: "TNCS visualization rendering failed"
    context: {user_id, orgunit_id, employee_count, d3_error, stack_trace, browser_version}
  </logging>
</error>

<error id="ERR-DASH-04" http_code="504">
  <condition>Dashboard API request times out after 30 seconds (large team, slow database query)</condition>
  <message>{"error": "request_timeout", "message": "Dashboard is taking longer than expected to load. Please try a shorter time range or contact support."}</message>
  <recovery>
    - API gateway enforces 30-second timeout
    - If query exceeds timeout, request is cancelled
    - Dashboard displays timeout error page:
      - "Dashboard loading timed out. This typically happens with large teams or long time ranges."
      - Suggestions:
        - "Try selecting 'Last 7 Days' instead of 'Last 90 Days'"
        - "If viewing All Teams, try selecting a specific team"
        - "Contact support if issue persists"
      - "Retry" button reloads dashboard with suggested filters
    - Backend logs slow query for optimization: {query, execution_time, row_count}
    - If timeout occurs repeatedly for same OrgUnit, database indexing is reviewed
  </recovery>
  <logging>
    level: WARN
    message: "Dashboard query timeout"
    context: {user_id, orgunit_id, time_range, query_duration: 30000, query_sql}
  </logging>
</error>

<error id="ERR-DASH-05" http_code="200">
  <condition>WebSocket connection fails to establish (firewall blocks WebSockets, browser incompatibility)</condition>
  <message>N/A (no HTTP error, but WebSocket connection fails)</message>
  <recovery>
    - WebSocket connection attempt fails after 5 retries (exponential backoff: 1s, 2s, 4s, 8s, 16s)
    - Dashboard detects WebSocket unavailability
    - Fallback to HTTP polling mode:
      - API request every 60 seconds: GET /v1/dashboard/updates?since={last_timestamp}
      - New insights delivered via polling (higher latency than WebSocket)
    - Info banner displays: "ℹ️ Real-time updates unavailable. Dashboard refreshes every 60 seconds."
    - User experience degrades gracefully (no broken functionality)
    - IT admin guidance shown: "WebSocket connection blocked. Check firewall settings or browser extensions."
  </recovery>
  <logging>
    level: WARN
    message: "WebSocket connection failed, fallback to polling"
    context: {user_id, connection_error, browser, retry_count: 5}
  </logging>
</error>

</error_states>

<test_plan>

<test_case id="TC-DASH-01" type="e2e" story_ref="US-DASH-01">
  <description>End-to-end test: Load TNCS dashboard, verify orbital visualization renders correctly with real alignment data</description>
  <steps>
    1. Seed test database with OrgUnit "Test Team" (10 employees)
    2. Insert alignment_insights for each employee with varying scores: 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55, 0.5, 0.45
    3. Log in as Manager with access to "Test Team"
    4. Navigate to /dashboard/orgunit/test-team
    5. Wait for TNCS visualization to load (max 3 seconds)
    6. Verify Sun icon rendered at center of canvas
    7. Verify 10 planets rendered, each labeled with employee name
    8. Measure orbital distances from Sun center:
       - Employee 1 (score 0.9): assert distance ≈ 0.1 × max_radius
       - Employee 10 (score 0.45): assert distance ≈ 0.55 × max_radius
    9. Verify planet colors:
       - Employees 1-5 (scores >0.8): green
       - Employees 6-7 (scores 0.6-0.8): yellow
       - Employees 8-10 (scores <0.6): red
    10. Hover over Employee 10's planet
    11. Verify tooltip appears with: name, score (0.45), trend, last assessment timestamp
    12. Click Employee 10's planet
    13. Verify navigation to /dashboard/employee/employee-10
  </steps>
  <expected>TNCS visualization renders correctly with accurate orbital positions, colors, and interactive behavior</expected>
</test_case>

<test_case id="TC-DASH-02" type="performance" req_ref="REQ-DASHBOARD-06">
  <description>Lighthouse performance audit: Verify dashboard load time <3 seconds on 3G throttling</description>
  <steps>
    1. Open Chrome DevTools > Lighthouse
    2. Configure audit: Device = Mobile, Throttling = Simulated 3G
    3. Run Lighthouse audit on /dashboard/orgunit/test-team
    4. Wait for audit to complete (60 seconds)
    5. Review Performance score
    6. Check Time to Interactive (TTI) metric
    7. Assert TTI < 3000ms
    8. Check First Contentful Paint (FCP)
    9. Assert FCP < 1500ms
    10. Review bundle size: Verify main.js < 200KB gzipped
  </steps>
  <expected>Lighthouse Performance score >= 90, TTI < 3s, FCP < 1.5s</expected>
  <performance_target>TTI < 3000ms on 3G, Performance score >= 90</performance_target>
</test_case>

<test_case id="TC-DASH-03" type="integration" req_ref="REQ-DASHBOARD-07">
  <description>WebSocket real-time updates: Verify dashboard receives new alignment insights within 2 seconds</description>
  <steps>
    1. Open dashboard: /dashboard/orgunit/test-team
    2. Open browser DevTools > Network > WS (WebSocket tab)
    3. Verify WebSocket connection established: ws://api.leapable.com/v1/dashboard/stream?orgunit_id={uuid}
    4. Start timer
    5. Simulate new insight from Desktop Agent:
       - POST /v1/insights {employee_id: "test_employee", composite_score: 0.72, timestamp: NOW()}
    6. Wait for WebSocket message
    7. Stop timer when message received
    8. Assert latency < 2000ms
    9. Verify TNCS visualization updates:
       - Test employee's planet smoothly animates to new position (distance = 1 - 0.72 = 0.28)
       - Planet color updates to yellow (score 0.72 is in 0.6-0.8 range)
    10. Verify no full page reload occurred
  </steps>
  <expected>WebSocket delivers insight update in <2 seconds, TNCS visualization updates without reload</expected>
</test_case>

<test_case id="TC-DASH-04" type="unit" req_ref="REQ-DASHBOARD-03">
  <description>Color coding logic: Verify alignment score thresholds correctly map to colors</description>
  <steps>
    1. Test score 0.95 → assert color = green (#22C55E)
    2. Test score 0.80 → assert color = green (boundary: 0.8 is inclusive)
    3. Test score 0.75 → assert color = yellow (#EAB308)
    4. Test score 0.60 → assert color = yellow (boundary: 0.6 is inclusive)
    5. Test score 0.55 → assert color = red (#EF4444)
    6. Test score 0.00 → assert color = red
    7. Test invalid score -0.1 → assert error handled, defaults to gray (unknown)
    8. Test invalid score 1.5 → assert error handled, defaults to gray
  </steps>
  <expected>All color mappings correct, edge cases handled gracefully</expected>
</test_case>

<test_case id="TC-DASH-05" type="integration" story_ref="US-DASH-02">
  <description>Time range filtering: Verify dashboard queries correct date ranges and updates visualization</description>
  <steps>
    1. Seed database with alignment_insights spanning 90 days (daily insights for 10 employees)
    2. Load dashboard with default "Last 7 Days" filter
    3. Verify query: WHERE assessment_timestamp >= NOW() - INTERVAL '7 days'
    4. Verify TNCS shows positions based on 7-day average scores
    5. Change filter to "Last 30 Days"
    6. Intercept API request, verify WHERE clause: assessment_timestamp >= NOW() - INTERVAL '30 days'
    7. Verify TNCS re-renders with updated positions (30-day averages)
    8. Verify URL updates: ?timeRange=30d
    9. Select "Custom Range": 2024-10-01 to 2024-10-31
    10. Verify query: WHERE assessment_timestamp BETWEEN '2024-10-01 00:00:00' AND '2024-10-31 23:59:59'
    11. Verify TNCS shows October data only
    12. Verify time range selector displays: "Oct 1 - Oct 31, 2024"
  </steps>
  <expected>Time range filters correctly query database and update visualization</expected>
</test_case>

<test_case id="TC-DASH-06" type="e2e" story_ref="US-DASH-03">
  <description>Hierarchical drill-down: Verify navigation from OrgUnit aggregate → Individual employees → Employee detail</description>
  <steps>
    1. Seed database:
       - 3 OrgUnits: Backend (12 employees), Frontend (8 employees), DevOps (5 employees)
       - Each employee has alignment_insights
    2. Log in as Manager with access to all 3 OrgUnits
    3. Load dashboard: /dashboard (defaults to aggregate view)
    4. Verify TNCS shows 3 planets representing OrgUnits
    5. Verify planet sizes proportional to team size (Backend largest)
    6. Click "Backend" planet
    7. Verify navigation to /dashboard/orgunit/backend
    8. Verify TNCS now shows 12 planets (Backend employees)
    9. Verify breadcrumb: "All Teams > Backend"
    10. Click employee "Sarah Johnson"
    11. Verify navigation to /dashboard/employee/sarah-johnson
    12. Verify detail page shows:
        - TNCS mini-viz (Sarah's orbit only)
        - 30-day trend chart
        - MVV breakdown table
        - Recent interactions table (last 20)
    13. Click breadcrumb "Backend"
    14. Verify return to Backend employee view
    15. Verify Sarah's planet briefly highlights (2-second glow)
  </steps>
  <expected>Drill-down navigation works seamlessly, breadcrumbs accurate, highlighting on return</expected>
</test_case>

<test_case id="TC-DASH-07" type="integration" story_ref="US-DASH-04">
  <description>Orbital decay alerts: Verify in-app notifications trigger when employee exceeds autonomy radius</description>
  <steps>
    1. Set OrgUnit autonomy_radius = 0.3
    2. Seed employee "Tom Martinez" with alignment score 0.75 (orbital distance = 0.25, within radius)
    3. Load dashboard: /dashboard/orgunit/test-team
    4. Verify Tom's planet is inside autonomy radius circle (not pulsing)
    5. Simulate new insight: POST /v1/insights {employee_id: "tom_uuid", composite_score: 0.55}
    6. New orbital distance: 1 - 0.55 = 0.45 (exceeds 0.3 threshold)
    7. Wait for WebSocket event: {type: "decay_alert", employee_id: "tom_uuid", score: 0.55, distance: 0.45}
    8. Verify alert notification slides in from top-right:
       - Title: "Orbital Decay Alert"
       - Message: "Tom Martinez has drifted beyond autonomy radius (distance: 0.45)"
       - Buttons: "View Details" | "Dismiss"
    9. Verify Tom's planet:
       - Crosses autonomy radius boundary
       - Color changes to red
       - Begins pulsing (CSS animation)
    10. Click "View Details"
    11. Verify navigation to /dashboard/employee/tom-martinez
    12. Verify red banner: "⚠️ This employee is beyond autonomy radius..."
    13. Verify decay_alerts record created: {employee_id: tom_uuid, distance: 0.45, dismissed: true}
  </steps>
  <expected>Decay alert triggers correctly, notification displays, visual indicators activate, navigation to detail works</expected>
</test_case>

<test_case id="TC-DASH-08" type="security" story_ref="US-DASH-05">
  <description>Access control: Verify non-executive users cannot access Company Overview rollup</description>
  <steps>
    1. Create test user with role="manager" (not executive)
    2. Log in as manager
    3. Attempt direct navigation: /dashboard/company-overview
    4. Verify response: 403 Forbidden
    5. Verify error message: "Company Overview requires Executive role. Contact your admin for access."
    6. Verify redirect to authorized team dashboard: /dashboard/orgunit/my-team
    7. Verify access attempt logged: {user_id, attempted_url: "/company-overview", denied_reason: "insufficient_role", timestamp}
    8. Log out, log in as user with role="executive"
    9. Navigate to /dashboard/company-overview
    10. Verify 200 OK response
    11. Verify Company Overview tab is visible
    12. Verify TNCS shows SubTenant aggregate view
  </steps>
  <expected>Role-based access control enforced, manager blocked from executive view, access logged</expected>
</test_case>

<test_case id="TC-DASH-09" type="accessibility" req_ref="REQ-DASHBOARD-01">
  <description>Accessibility audit: Verify WCAG 2.1 AA compliance (keyboard navigation, screen reader support, color contrast)</description>
  <steps>
    1. Run automated accessibility audit: axe DevTools on /dashboard/orgunit/test-team
    2. Assert zero critical accessibility violations
    3. Verify color contrast ratios:
       - Green planet (#22C55E) on white background: ratio >= 4.5:1
       - Yellow planet (#EAB308) on white background: ratio >= 4.5:1
       - Red planet (#EF4444) on white background: ratio >= 4.5:1
    4. Test keyboard navigation:
       - Tab through dashboard controls: time range selector, hierarchy dropdown, employee list
       - Assert all interactive elements are keyboard-accessible
       - Press Enter on employee planet (keyboard equivalent of click)
       - Verify navigation to employee detail
    5. Test screen reader (NVDA/JAWS):
       - Navigate to dashboard
       - Verify Sun is announced: "North Star: Company Mission, Vision, Values"
       - Verify employee planet announced: "Employee: Sarah Johnson, Alignment Score: 0.72, Status: Yellow - Monitor"
       - Verify autonomy radius boundary announced: "Autonomy radius threshold: 0.3, 2 employees beyond threshold"
    6. Verify alt text for all visual elements
    7. Verify aria-labels for interactive SVG elements
  </steps>
  <expected>Zero critical accessibility violations, WCAG 2.1 AA compliance confirmed</expected>
</test_case>

<test_case id="TC-DASH-10" type="load" req_ref="REQ-DASHBOARD-01">
  <description>Stress test: Verify TNCS visualization maintains 45+ FPS with 50 employees (maximum supported team size)</description>
  <steps>
    1. Seed database with 50 employees in "Large Team" OrgUnit
    2. Each employee has alignment_insights with random scores 0.4-0.95
    3. Load dashboard: /dashboard/orgunit/large-team
    4. Open Chrome DevTools > Performance
    5. Start recording
    6. Wait for TNCS visualization to stabilize (5 seconds)
    7. Trigger orbital animation: simulate 5 employees receiving score updates simultaneously
    8. Planets animate to new positions (2-second animation)
    9. Stop recording after 10 seconds total
    10. Analyze frame rate:
        - Average FPS during animation
        - Minimum FPS (worst case)
    11. Assert average FPS >= 55
    12. Assert minimum FPS >= 45
    13. Verify no long tasks (>50ms) blocking main thread
    14. Verify no jank or stuttering visible to user
  </steps>
  <expected>50-employee visualization maintains 45+ FPS during animation, no performance degradation</expected>
  <performance_target>Avg FPS >= 55, Min FPS >= 45, zero long tasks >50ms</performance_target>
</test_case>

</test_plan>

<integration_points>

<integration id="INT-DASH-01">
  <component>TNCS Physics Engine</component>
  <description>Dashboard depends on TNCS service for orbital position calculations (distance, velocity, decay)</description>
  <contract>
    - Input: alignment_insights records (composite_score, assessment_timestamp)
    - Output: orbital_position {angle: degrees, distance: 0.0-1.0, velocity: -1.0 to 1.0}
    - Calculation: distance = 1 - composite_score, velocity = d(score)/dt
  </contract>
  <related_spec>SPEC-TNCS</related_spec>
</integration>

<integration id="INT-DASH-02">
  <component>Authentication & Authorization</component>
  <description>Dashboard enforces role-based access control for OrgUnit visibility</description>
  <contract>
    - Manager role: access to assigned OrgUnits only
    - Executive role: access to all OrgUnits + Company Overview
    - Employee role: access to personal dashboard only
    - Unauthorized access returns 403 Forbidden
  </contract>
  <related_spec>SPEC-AUTH</related_spec>
</integration>

<integration id="INT-DASH-03">
  <component>Tenant Context Middleware</component>
  <description>Dashboard queries filtered by tenant_id (multi-tenant isolation)</description>
  <contract>
    - All alignment_insights queries include: WHERE tenant_id = request.state.tenant_id
    - No cross-tenant data leakage
    - Tenant resolution from API key / session JWT
  </contract>
  <related_spec>SPEC-TENANT</related_spec>
</integration>

<integration id="INT-DASH-04">
  <component>WebSocket Notification Service</component>
  <description>Dashboard subscribes to real-time alignment insight updates via WebSocket</description>
  <contract>
    - WebSocket endpoint: ws://api.leapable.com/v1/dashboard/stream?orgunit_id={uuid}
    - Message format: {type: "insight_update", employee_id, new_score, orbital_position}
    - SLA: Deliver message within 2 seconds of insight computation
    - Fallback: HTTP polling every 60s if WebSocket unavailable
  </contract>
  <error_handling>
    - If WebSocket connection fails, activate polling fallback (ERR-DASH-05)
    - If WebSocket disconnects mid-session, attempt reconnect with exponential backoff
  </error_handling>
</integration>

</integration_points>

<open_questions>

<question id="Q-DASH-01" priority="medium">
  <question_text>Should managers be able to export dashboard data as CSV/PDF for offline reporting?</question_text>
  <context>Executives often request static reports for board meetings, HR reviews, or compliance audits</context>
  <implications>
    - Requires PDF rendering (e.g., puppeteer for TNCS visualization screenshots)
    - CSV export is straightforward (alignment_insights table dump)
    - Privacy concern: exported data may be stored insecurely outside platform
    - Alternative: Provide shareable dashboard links with read-only access
  </implications>
  <decision_needed_by>Phase 4 (before dashboard GA release)</decision_needed_by>
</question>

<question id="Q-DASH-02" priority="high">
  <question_text>What is the maximum supported team size for TNCS visualization performance?</question_text>
  <context>TC-DASH-10 tests 50 employees, but some enterprise teams have 100+ members</context>
  <implications>
    - 50 employees maintains 45+ FPS (acceptable)
    - 100 employees may degrade to 20 FPS (poor UX)
    - Options:
      - Hard limit: Prohibit teams >50, force subdivision into OrgUnits
      - Pagination: Show top 50 employees, paginate rest
      - Static mode: Disable animation for teams >50, show snapshot
  </implications>
  <decision_needed_by>Before enterprise pilot (need to handle large teams)</decision_needed_by>
</question>

<question id="Q-DASH-03" priority="low">
  <question_text>Should the dashboard support dark mode for managers working in low-light environments?</question_text>
  <context>Many SaaS products offer dark mode as an accessibility/preference feature</context>
  <implications>
    - Requires CSS theme switching (Tailwind dark: variants)
    - TNCS color palette must be adjusted (dark backgrounds require lighter planet colors)
    - Green/yellow/red color scheme must maintain WCAG AA contrast in dark mode
    - Increases design complexity but improves user satisfaction
  </implications>
  <decision_needed_by>Phase 5 (post-MVP feature)</decision_needed_by>
</question>

</open_questions>

</functional_spec>
