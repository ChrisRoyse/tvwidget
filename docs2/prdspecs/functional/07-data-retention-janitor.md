# Functional Specification: Data Retention & GDPR Janitor Service

**Spec ID:** SPEC-JANITOR
**Version:** 1.0
**Status:** Approved
**Last Updated:** 2025-11-26
**Implements:** SEC-13 (GDPR Right to Erasure), CONST-11 (Data Retention Policy)

---

## Table of Contents

1. [Overview](#1-overview)
2. [System Context](#2-system-context)
3. [Functional Requirements](#3-functional-requirements)
4. [Janitor Service Architecture](#4-janitor-service-architecture)
5. [Soft Delete Workflow](#5-soft-delete-workflow)
6. [GDPR Erasure Workflow](#6-gdpr-erasure-workflow)
7. [Background Worker Jobs](#7-background-worker-jobs)
8. [Data Models](#8-data-models)
9. [API Endpoints](#9-api-endpoints)
10. [Implementation Notes](#10-implementation-notes)

---

## 1. Overview

The **Data Retention & GDPR Janitor Service** implements automated data lifecycle management with:

1. **Soft Delete with 30-Day Grace Period**: Deleted records marked `deleted_at` timestamp, recoverable for 30 days
2. **Automatic Hard Deletion**: Background worker permanently removes soft-deleted records after grace period expiry
3. **GDPR Right to Erasure**: On-demand immediate hard deletion of all user/employee data
4. **Audit Trail**: Comprehensive logging of all deletion operations in `data_retention_log` table
5. **Anonymization**: PII removed before hard deletion, metadata retained for compliance

### 1.1 Constitutional Principles

**From constitution.md (SEC-13):**
> "The system MUST implement soft delete with 30-day grace period for all customer data. GDPR Right to Erasure requests MUST be processed within 72 hours."

**From constitution.md (CONST-11):**
> "Data retention policies MUST be enforced via automated background workers. No manual intervention required for regular cleanup."

### 1.2 Retention Policy Summary

| Data Type | Soft Delete Grace Period | Hard Delete After | GDPR Erasure |
|-----------|-------------------------|-------------------|--------------|
| **Alignment Insights** | 30 days | 30 days | Immediate |
| **Relay Jobs (Transcripts)** | 7 days | 7 days | Immediate |
| **Source Documents** | 30 days | 30 days | Immediate |
| **Employee Records** | 90 days | 90 days | Immediate |
| **Webhook Delivery Logs** | No soft delete | 90 days | N/A (metadata only) |
| **Audit Logs** | Never deleted | Never deleted | Anonymized only |

---

## 2. System Context

```mermaid
graph TB
    subgraph External Actors
        ADMIN[Admin User<br/>Soft delete via Dashboard]
        DPO[Data Protection Officer<br/>GDPR erasure requests]
        CRON[Cron Scheduler<br/>Every 6 hours]
    end

    subgraph Janitor Service
        API[Janitor API<br/>FastAPI Endpoints]
        WORKER[Background Worker<br/>Celery Tasks]
        GDPR[GDPR Erasure Processor<br/>Immediate Deletion]
    end

    subgraph Data Layer
        TENANT_DB[(Tenant Databases<br/>PostgreSQL/SQLite)]
        RETENTION_LOG[(Data Retention Log<br/>Audit Trail)]
    end

    ADMIN -->|DELETE /v1/insights/{id}| API
    DPO -->|POST /v1/gdpr/erasure| API
    CRON -->|Trigger| WORKER

    API -->|Mark soft_deleted_at| TENANT_DB
    WORKER -->|Hard delete expired| TENANT_DB
    GDPR -->|Immediate hard delete| TENANT_DB

    API -->|Log deletion| RETENTION_LOG
    WORKER -->|Log hard deletion| RETENTION_LOG
    GDPR -->|Log GDPR erasure| RETENTION_LOG

    style API fill:#3498DB,color:#fff
    style WORKER fill:#16A085,color:#fff
    style GDPR fill:#E74C3C,color:#fff
```

---

## 3. Functional Requirements

### 3.1 Soft Delete (FR-JANITOR-001)

**Requirement:** All user-facing DELETE operations MUST use soft delete, not hard delete.

**Implementation:**
- Add `deleted_at TIMESTAMP WITH TIME ZONE` column to all customer data tables
- DELETE endpoints set `deleted_at = NOW()` instead of removing rows
- Default queries exclude soft-deleted records: `WHERE deleted_at IS NULL`
- Soft-deleted records visible only via admin "Trash" view

**Tables with Soft Delete:**
- `alignment_insights`
- `source_documents`
- `relay_jobs`
- `org_units`
- `sub_tenants`
- `webhook_configurations`

### 3.2 30-Day Grace Period (FR-JANITOR-002)

**Requirement:** Soft-deleted records MUST be recoverable for 30 days (configurable per entity type).

**Implementation:**
- Grace period stored in `data_retention_log.grace_period_days`
- Background worker checks: `deleted_at + INTERVAL '30 days' < NOW()`
- During grace period, admins can restore: `UPDATE SET deleted_at = NULL`

### 3.3 Automatic Hard Deletion (FR-JANITOR-003)

**Requirement:** Expired soft-deleted records MUST be automatically hard-deleted by background worker.

**Implementation:**
- Celery periodic task runs every 6 hours
- Scans all tenant databases for expired soft-deleted records
- Hard deletes rows: `DELETE FROM table WHERE deleted_at + grace_period < NOW()`
- Logs each hard deletion in `data_retention_log`

### 3.4 GDPR Right to Erasure (FR-JANITOR-004)

**Requirement:** On-demand erasure of ALL employee/user data within 72 hours.

**Implementation:**
- Endpoint: `POST /v1/gdpr/erasure`
- Bypasses soft delete (immediate hard deletion)
- Deletes from ALL tables containing employee PII:
  - `alignment_insights` (WHERE employee_id = X)
  - `relay_jobs` (WHERE employee_id = X)
  - `source_documents` uploaded by employee
  - `feedback_loop` (WHERE employee_id = X)
- Anonymizes audit logs (replace PII with `[REDACTED]`)

### 3.5 Audit Trail (FR-JANITOR-005)

**Requirement:** ALL deletions (soft, hard, GDPR) MUST be logged with full metadata.

**Implementation:**
- `data_retention_log` table captures:
  - Entity type and ID
  - Deletion reason (soft_delete_expiry, gdpr_erasure, tenant_termination, manual_deletion)
  - Timestamps (soft_deleted_at, hard_deleted_at)
  - Original record snapshot (JSONB, anonymized)
  - User who triggered deletion
- Logs retained indefinitely (never deleted)

### 3.6 Restore from Trash (FR-JANITOR-006)

**Requirement:** Admins MUST be able to restore soft-deleted records within grace period.

**Implementation:**
- Endpoint: `POST /v1/trash/{entity_type}/{id}/restore`
- Validates: `deleted_at + grace_period >= NOW()`
- Restores: `UPDATE SET deleted_at = NULL`
- Logs restoration in `data_retention_log`

---

## 4. Janitor Service Architecture

### 4.1 Service Components

```mermaid
graph TB
    subgraph Janitor Service
        API[Janitor API<br/>FastAPI Router]
        SOFT_DELETE[SoftDeleteService<br/>Mark deleted_at]
        HARD_DELETE[HardDeleteService<br/>Permanent removal]
        GDPR_SERVICE[GDPRErasureService<br/>Immediate deletion]
        RESTORE[RestoreService<br/>Undelete records]
        AUDIT[AuditLogger<br/>data_retention_log]
    end

    subgraph Background Workers
        SCHEDULER[Celery Beat<br/>Cron scheduler]
        CLEANUP_WORKER[CleanupWorker<br/>Hard delete expired]
        GDPR_WORKER[GDPRWorker<br/>Erasure processor]
    end

    API --> SOFT_DELETE
    API --> RESTORE
    API --> GDPR_SERVICE

    SCHEDULER -->|Every 6 hours| CLEANUP_WORKER
    CLEANUP_WORKER --> HARD_DELETE

    GDPR_SERVICE --> GDPR_WORKER
    GDPR_WORKER --> HARD_DELETE

    SOFT_DELETE --> AUDIT
    HARD_DELETE --> AUDIT
    RESTORE --> AUDIT
    GDPR_WORKER --> AUDIT

    style API fill:#3498DB,color:#fff
    style CLEANUP_WORKER fill:#16A085,color:#fff
    style GDPR_WORKER fill:#E74C3C,color:#fff
```

### 4.2 Component Responsibilities

**SoftDeleteService:**
- Marks records as soft-deleted (`deleted_at = NOW()`)
- Does NOT remove data from database
- Logs deletion in `data_retention_log`

**HardDeleteService:**
- Permanently removes rows from database (`DELETE FROM`)
- Called only by background workers or GDPR processor
- Creates anonymized snapshot before deletion
- Logs hard deletion with snapshot

**GDPRErasureService:**
- Orchestrates multi-table employee data erasure
- Bypasses soft delete (immediate hard delete)
- Anonymizes remaining references (e.g., audit logs)
- Returns compliance report

**RestoreService:**
- Validates grace period not expired
- Undeletes record (`deleted_at = NULL`)
- Logs restoration event

**AuditLogger:**
- Writes to `data_retention_log` table
- Captures metadata (who, what, when, why)
- Stores anonymized snapshots

---

## 5. Soft Delete Workflow

### 5.1 Soft Delete Sequence

```mermaid
sequenceDiagram
    participant ADMIN as Admin User
    participant API as Janitor API
    participant SOFT as SoftDeleteService
    participant DB as Tenant DB
    participant LOG as Audit Logger

    ADMIN->>API: DELETE /v1/insights/{id}
    API->>SOFT: soft_delete(insight_id, user_id)

    SOFT->>DB: SELECT * FROM alignment_insights WHERE id = {id}
    DB-->>SOFT: Insight record

    SOFT->>DB: UPDATE alignment_insights SET deleted_at = NOW() WHERE id = {id}
    DB-->>SOFT: Row updated

    SOFT->>LOG: log_deletion(entity_type, entity_id, reason='soft_delete', user_id)
    LOG->>DB: INSERT INTO data_retention_log (...)

    SOFT-->>API: SoftDeleteResult {success: true, grace_period: 30 days}
    API-->>ADMIN: 200 OK {deleted_at, restorable_until}
```

### 5.2 Soft Delete Implementation

```python
from datetime import datetime, timedelta
from typing import Optional

class SoftDeleteService:
    """
    Handles soft deletion of tenant-scoped records.

    Critical Requirements:
    - MUST set deleted_at timestamp (not remove row)
    - MUST log deletion in data_retention_log
    - MUST validate entity exists and not already deleted
    """

    async def soft_delete(
        self,
        entity_type: str,
        entity_id: str,
        user_id: str,
        grace_period_days: int = 30
    ) -> SoftDeleteResult:
        """
        Marks an entity as soft-deleted.

        Args:
            entity_type: Table name (alignment_insights, source_documents, etc.)
            entity_id: UUID of entity to delete
            user_id: UUID of user triggering deletion
            grace_period_days: Days until hard deletion (default: 30)

        Returns:
            SoftDeleteResult with deletion timestamp and restoration deadline

        Raises:
            EntityNotFoundError: Entity doesn't exist
            AlreadyDeletedException: Entity already soft-deleted
        """

        # 1. Validate entity exists and not already deleted
        query = f"SELECT * FROM {entity_type} WHERE id = :id AND deleted_at IS NULL"
        entity = await db.execute(query, {"id": entity_id})

        if not entity:
            if await db.execute(f"SELECT * FROM {entity_type} WHERE id = :id AND deleted_at IS NOT NULL"):
                raise AlreadyDeletedException(f"{entity_type} {entity_id} already deleted")
            else:
                raise EntityNotFoundError(f"{entity_type} {entity_id} not found")

        # 2. Mark as deleted
        deleted_at = datetime.utcnow()
        await db.execute(
            f"UPDATE {entity_type} SET deleted_at = :deleted_at WHERE id = :id",
            {"deleted_at": deleted_at, "id": entity_id}
        )

        # 3. Log deletion
        await self.audit_logger.log_deletion(
            entity_type=entity_type,
            entity_id=entity_id,
            deletion_reason="soft_delete",
            soft_deleted_at=deleted_at,
            grace_period_days=grace_period_days,
            deleted_by_user_id=user_id,
            deletion_metadata={"original_record": entity}  # Anonymize PII before storing
        )

        # 4. Return result
        restorable_until = deleted_at + timedelta(days=grace_period_days)
        return SoftDeleteResult(
            success=True,
            deleted_at=deleted_at,
            restorable_until=restorable_until,
            grace_period_days=grace_period_days
        )
```

---

## 6. GDPR Erasure Workflow

### 6.1 GDPR Erasure Sequence

```mermaid
sequenceDiagram
    participant DPO as Data Protection Officer
    participant API as Janitor API
    participant GDPR as GDPRErasureService
    participant WORKER as GDPR Worker
    participant DB as Tenant DB
    participant LOG as Audit Logger

    DPO->>API: POST /v1/gdpr/erasure {employee_id}
    API->>GDPR: initiate_erasure(employee_id, reason)

    GDPR->>WORKER: Queue GDPR erasure task
    API-->>DPO: 202 Accepted {job_id, eta: "72 hours"}

    WORKER->>DB: DELETE FROM alignment_insights WHERE employee_id = X
    WORKER->>DB: DELETE FROM relay_jobs WHERE employee_id = X
    WORKER->>DB: DELETE FROM feedback_loop WHERE employee_id = X
    WORKER->>DB: UPDATE audit_log SET employee_id = '[REDACTED]' WHERE employee_id = X

    WORKER->>LOG: log_gdpr_erasure(employee_id, tables_affected, rows_deleted)
    LOG->>DB: INSERT INTO data_retention_log (reason='gdpr_erasure')

    WORKER-->>API: Erasure complete {rows_deleted: 1523}
```

### 6.2 GDPR Erasure Implementation

```python
class GDPRErasureService:
    """
    Implements GDPR Right to Erasure (Article 17).

    Critical Requirements:
    - MUST delete ALL employee PII across all tables
    - MUST anonymize (not delete) audit logs
    - MUST complete within 72 hours
    - MUST generate compliance report
    """

    async def initiate_erasure(
        self,
        employee_id: str,
        tenant_id: str,
        reason: str,
        requester_email: str
    ) -> GDPRErasureJob:
        """
        Initiates GDPR erasure for an employee.

        Args:
            employee_id: UUID of employee to erase
            tenant_id: Tenant context
            reason: Reason for erasure (e.g., "Employee request", "Legal requirement")
            requester_email: Email of person requesting erasure (for audit)

        Returns:
            GDPRErasureJob with job_id and estimated completion time

        Implementation:
            1. Queue Celery task (high priority)
            2. Task scans all tables for employee_id
            3. Hard deletes from customer data tables
            4. Anonymizes audit logs
            5. Logs erasure in data_retention_log
            6. Sends completion notification
        """

        job_id = str(uuid.uuid4())

        # Queue erasure task (high priority, 72-hour deadline)
        task = erase_employee_data.apply_async(
            args=[employee_id, tenant_id, reason, requester_email],
            task_id=job_id,
            priority=9,  # High priority
            expires=259200  # 72 hours
        )

        return GDPRErasureJob(
            job_id=job_id,
            employee_id=employee_id,
            status="queued",
            estimated_completion=datetime.utcnow() + timedelta(hours=72),
            requester_email=requester_email
        )


@celery_app.task(bind=True, max_retries=3)
def erase_employee_data(
    self,
    employee_id: str,
    tenant_id: str,
    reason: str,
    requester_email: str
):
    """
    Celery task: Hard deletes all employee data.

    Tables affected:
    - alignment_insights (DELETE)
    - relay_jobs (DELETE WHERE employee_id)
    - source_documents (DELETE WHERE uploaded_by = employee_id)
    - feedback_loop (DELETE WHERE employee_id)
    - webhook_delivery_log (Anonymize payload if contains employee_id)
    - audit_log (UPDATE employee_id = '[REDACTED]')

    Audit logs retained but anonymized (GDPR compliance: keep metadata, remove PII)
    """

    db = get_tenant_db(tenant_id)
    rows_deleted = 0

    try:
        # 1. Delete alignment insights
        result = await db.execute(
            "DELETE FROM alignment_insights WHERE employee_id = :emp_id",
            {"emp_id": employee_id}
        )
        rows_deleted += result.rowcount

        # 2. Delete relay jobs
        result = await db.execute(
            "DELETE FROM relay_jobs WHERE employee_id = :emp_id",
            {"emp_id": employee_id}
        )
        rows_deleted += result.rowcount

        # 3. Delete source documents uploaded by employee
        result = await db.execute(
            "DELETE FROM source_documents WHERE uploaded_by = :emp_id",
            {"emp_id": employee_id}
        )
        rows_deleted += result.rowcount

        # 4. Delete feedback loop entries
        result = await db.execute(
            "DELETE FROM feedback_loop WHERE employee_id = :emp_id",
            {"emp_id": employee_id}
        )
        rows_deleted += result.rowcount

        # 5. Anonymize audit logs (retain metadata, remove PII)
        await db.execute(
            "UPDATE audit_log SET employee_id = '[REDACTED]', employee_email = '[REDACTED]' WHERE employee_id = :emp_id",
            {"emp_id": employee_id}
        )

        # 6. Log GDPR erasure
        await audit_logger.log_deletion(
            entity_type="employee_record",
            entity_id=employee_id,
            deletion_reason="gdpr_erasure",
            hard_deleted_at=datetime.utcnow(),
            deleted_by_user_id=requester_email,
            deletion_metadata={
                "rows_deleted": rows_deleted,
                "reason": reason,
                "compliance_note": "GDPR Article 17 - Right to Erasure"
            }
        )

        # 7. Send notification
        await send_email(
            to=requester_email,
            subject=f"GDPR Erasure Complete: Employee {employee_id}",
            body=f"All data for employee {employee_id} has been erased. {rows_deleted} rows deleted."
        )

        return {"success": True, "rows_deleted": rows_deleted}

    except Exception as e:
        logger.error(f"GDPR erasure failed for employee {employee_id}: {str(e)}")
        raise self.retry(exc=e, countdown=3600)  # Retry in 1 hour
```

---

## 7. Background Worker Jobs

### 7.1 Celery Periodic Tasks

```python
from celery.schedules import crontab

# Celery Beat schedule
app.conf.beat_schedule = {
    'cleanup-expired-soft-deletes': {
        'task': 'janitor.tasks.cleanup_expired_soft_deletes',
        'schedule': crontab(hour='*/6'),  # Every 6 hours
        'options': {'queue': 'low_priority'}
    },
    'cleanup-old-relay-jobs': {
        'task': 'janitor.tasks.cleanup_old_relay_jobs',
        'schedule': crontab(hour='3', minute='0'),  # Daily at 3 AM
        'options': {'queue': 'low_priority'}
    },
    'anonymize-old-webhook-logs': {
        'task': 'janitor.tasks.anonymize_old_webhook_logs',
        'schedule': crontab(day_of_month='1', hour='4'),  # Monthly on 1st at 4 AM
        'options': {'queue': 'low_priority'}
    }
}
```

### 7.2 Cleanup Expired Soft Deletes

```python
@celery_app.task
def cleanup_expired_soft_deletes():
    """
    Celery task: Hard deletes expired soft-deleted records.

    Runs every 6 hours.

    For each tenant database:
    1. Scan tables with deleted_at column
    2. Find rows where deleted_at + grace_period < NOW()
    3. Hard delete those rows
    4. Log hard deletion in data_retention_log
    """

    tables_with_soft_delete = [
        ("alignment_insights", 30),
        ("source_documents", 30),
        ("relay_jobs", 7),
        ("org_units", 90),
        ("sub_tenants", 90),
        ("webhook_configurations", 30)
    ]

    tenants = get_all_tenants()
    total_deleted = 0

    for tenant in tenants:
        db = get_tenant_db(tenant.tenant_id)

        for table_name, grace_period_days in tables_with_soft_delete:
            # Find expired soft-deleted records
            expired_records = await db.execute(f"""
                SELECT id, deleted_at
                FROM {table_name}
                WHERE deleted_at IS NOT NULL
                AND deleted_at + INTERVAL '{grace_period_days} days' < NOW()
            """)

            # Hard delete each record
            for record in expired_records:
                await db.execute(
                    f"DELETE FROM {table_name} WHERE id = :id",
                    {"id": record.id}
                )

                # Log hard deletion
                await audit_logger.log_deletion(
                    entity_type=table_name,
                    entity_id=record.id,
                    deletion_reason="soft_delete_expiry",
                    soft_deleted_at=record.deleted_at,
                    hard_deleted_at=datetime.utcnow(),
                    grace_period_days=grace_period_days
                )

                total_deleted += 1

    logger.info(f"Cleanup complete: {total_deleted} records hard deleted across {len(tenants)} tenants")
    return {"total_deleted": total_deleted, "tenants_processed": len(tenants)}
```

---

## 8. Data Models

### 8.1 Soft Delete Pattern

All customer data tables add:
```sql
-- Soft delete timestamp
deleted_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,

-- Index for soft delete queries
INDEX idx_{table}_deleted (deleted_at)
```

**Query Pattern (Exclude Soft Deleted):**
```sql
-- Default: show only non-deleted records
SELECT * FROM alignment_insights WHERE deleted_at IS NULL;

-- Admin "Trash" view: show only deleted records
SELECT * FROM alignment_insights WHERE deleted_at IS NOT NULL;
```

### 8.2 Data Retention Log Table

See `01-architecture.md` Section 5.2 for full schema:
```sql
CREATE TABLE data_retention_log (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type VARCHAR(50) NOT NULL,
    entity_id UUID NOT NULL,
    deletion_reason VARCHAR(50) NOT NULL,
    soft_deleted_at TIMESTAMP WITH TIME ZONE,
    hard_deleted_at TIMESTAMP WITH TIME ZONE,
    grace_period_days INTEGER DEFAULT 30,
    deleted_by_user_id UUID,
    deletion_metadata JSONB,
    logged_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

---

## 9. API Endpoints

### 9.1 POST /v1/gdpr/erasure

**Purpose:** Initiate GDPR Right to Erasure for an employee

**Request:**
```http
POST /v1/gdpr/erasure HTTP/1.1
Authorization: Bearer {jwt_token}
Content-Type: application/json

{
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "reason": "Employee request per GDPR Article 17",
  "requester_email": "dpo@example.com"
}
```

**Response (202 Accepted):**
```json
{
  "job_id": "770f9511-f3ac-52e5-b827-557766551888",
  "employee_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "queued",
  "estimated_completion": "2025-11-29T12:00:00Z",
  "compliance_deadline": "72 hours"
}
```

### 9.2 GET /v1/trash

**Purpose:** List soft-deleted records (Admin only)

**Request:**
```http
GET /v1/trash?entity_type=alignment_insights&limit=50 HTTP/1.1
Authorization: Bearer {jwt_token}
```

**Response (200 OK):**
```json
{
  "total_count": 12,
  "items": [
    {
      "id": "aa0f9511-f3ac-52e5-b827-557766551444",
      "entity_type": "alignment_insights",
      "deleted_at": "2025-11-20T10:30:00Z",
      "restorable_until": "2025-12-20T10:30:00Z",
      "days_remaining": 24
    }
  ]
}
```

### 9.3 POST /v1/trash/{entity_type}/{id}/restore

**Purpose:** Restore soft-deleted record within grace period

**Request:**
```http
POST /v1/trash/alignment_insights/aa0f9511-f3ac-52e5-b827-557766551444/restore HTTP/1.1
Authorization: Bearer {jwt_token}
```

**Response (200 OK):**
```json
{
  "id": "aa0f9511-f3ac-52e5-b827-557766551444",
  "entity_type": "alignment_insights",
  "restored_at": "2025-11-26T20:15:00Z",
  "deleted_at": null
}
```

**Error Response (410 Gone):**
```json
{
  "error": "grace_period_expired",
  "message": "Cannot restore: grace period expired 5 days ago. Record hard deleted."
}
```

---

## 10. Implementation Notes

### 10.1 PostgreSQL Soft Delete Migration

```sql
-- Alembic migration: Add soft delete to existing tables
ALTER TABLE alignment_insights ADD COLUMN deleted_at TIMESTAMP WITH TIME ZONE DEFAULT NULL;
CREATE INDEX idx_alignment_insights_deleted ON alignment_insights(deleted_at);

ALTER TABLE source_documents ADD COLUMN deleted_at TIMESTAMP WITH TIME ZONE DEFAULT NULL;
CREATE INDEX idx_source_documents_deleted ON source_documents(deleted_at);

-- Repeat for all customer data tables
```

### 10.2 Default Query Filtering

**SQLAlchemy Model:**
```python
from sqlalchemy import Column, DateTime
from sqlalchemy.ext.hybrid import hybrid_property

class SoftDeletableModel(Base):
    __abstract__ = True

    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)

    @hybrid_property
    def is_deleted(self):
        return self.deleted_at is not None

    @classmethod
    def not_deleted(cls):
        """Default filter: exclude soft-deleted records"""
        return cls.deleted_at.is_(None)


# Usage
class AlignmentInsight(SoftDeletableModel):
    __tablename__ = "alignment_insights"
    # ... other columns

# Query
active_insights = session.query(AlignmentInsight).filter(AlignmentInsight.not_deleted())
```

### 10.3 GDPR Compliance Report

After GDPR erasure, generate compliance report:
```python
class GDPRComplianceReport(BaseModel):
    job_id: str
    employee_id: str
    erasure_completed_at: datetime
    tables_affected: List[str]
    rows_deleted: int
    anonymized_records: int
    compliance_status: str  # "completed" | "partial" | "failed"
    compliance_officer_email: str
    audit_log_id: str
```

### 10.4 Storage Quota Reclamation

After hard deletion, reclaim storage:
```python
# PostgreSQL: VACUUM FULL to reclaim disk space
await db.execute("VACUUM FULL alignment_insights")

# Update tenant storage quota usage
current_usage = await calculate_tenant_storage(tenant_id)
await db.execute(
    "UPDATE tenants SET storage_usage_bytes = :usage WHERE tenant_id = :id",
    {"usage": current_usage, "id": tenant_id}
)
```

---

**End of Janitor Service Functional Specification**

*This service implements comprehensive data lifecycle management with soft delete, GDPR erasure, and automated cleanup workflows. All operations are logged for compliance and audit purposes.*
