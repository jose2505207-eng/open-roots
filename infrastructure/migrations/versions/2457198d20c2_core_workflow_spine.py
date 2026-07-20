"""core workflow spine

Revision ID: 2457198d20c2
Revises:
Create Date: 2026-07-20 15:10:53.866195

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "2457198d20c2"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Portable JSON column (D1): plain JSON everywhere, JSONB on PostgreSQL.
_JSON = sa.JSON().with_variant(JSONB(), "postgresql")


def _uuid_pk() -> sa.Column[str]:
    return sa.Column("id", sa.String(length=36), primary_key=True)


def _fk(name: str, ref: str, *, nullable: bool = False) -> sa.Column[str]:
    return sa.Column(name, sa.String(length=36), sa.ForeignKey(ref), nullable=nullable)


def _traceability_columns() -> list[sa.Column[object]]:
    """created_at/created_by_type/created_by_id/source_module/correlation_id (D5)."""
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by_type", sa.String(length=32), nullable=False),
        sa.Column("created_by_id", sa.String(length=36), nullable=False),
        sa.Column("source_module", sa.String(length=64), nullable=False),
        sa.Column("correlation_id", sa.String(length=36), nullable=False),
    ]


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "organizations",
        _uuid_pk(),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"])

    op.create_table(
        "users",
        _uuid_pk(),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "memberships",
        _uuid_pk(),
        _fk("organization_id", "organizations.id"),
        _fk("user_id", "users.id"),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("organization_id", "user_id", name="uq_membership_org_user"),
    )
    op.create_index("ix_memberships_organization_id", "memberships", ["organization_id"])
    op.create_index("ix_memberships_user_id", "memberships", ["user_id"])

    op.create_table(
        "projects",
        _uuid_pk(),
        _fk("organization_id", "organizations.id"),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=2000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_projects_organization_id", "projects", ["organization_id"])

    op.create_table(
        "farms",
        _uuid_pk(),
        _fk("organization_id", "organizations.id"),
        _fk("project_id", "projects.id", nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_farms_organization_id", "farms", ["organization_id"])
    op.create_index("ix_farms_project_id", "farms", ["project_id"])

    op.create_table(
        "fields",
        _uuid_pk(),
        _fk("organization_id", "organizations.id"),
        _fk("project_id", "projects.id", nullable=True),
        _fk("farm_id", "farms.id", nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("boundary", _JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_fields_organization_id", "fields", ["organization_id"])
    op.create_index("ix_fields_project_id", "fields", ["project_id"])

    op.create_table(
        "api_keys",
        _uuid_pk(),
        _fk("organization_id", "organizations.id"),
        _fk("user_id", "users.id", nullable=True),
        sa.Column("actor_type", sa.String(length=32), nullable=False),
        sa.Column("key_hash", sa.String(length=128), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("key_hash"),
    )
    op.create_index("ix_api_keys_organization_id", "api_keys", ["organization_id"])
    op.create_index("ix_api_keys_key_hash", "api_keys", ["key_hash"])

    op.create_table(
        "observations",
        _uuid_pk(),
        _fk("organization_id", "organizations.id"),
        _fk("project_id", "projects.id"),
        _fk("field_id", "fields.id", nullable=True),
        sa.Column("observation_type", sa.String(length=100), nullable=False),
        sa.Column("data", _JSON, nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(length=2000), nullable=True),
        *_traceability_columns(),
    )
    op.create_index("ix_observations_organization_id", "observations", ["organization_id"])
    op.create_index("ix_observations_project_id", "observations", ["project_id"])

    op.create_table(
        "proposals",
        _uuid_pk(),
        _fk("organization_id", "organizations.id"),
        _fk("project_id", "projects.id"),
        _fk("field_id", "fields.id", nullable=True),
        _fk("observation_id", "observations.id", nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=4000), nullable=True),
        sa.Column("data", _JSON, nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("reviewed_by_type", sa.String(length=32), nullable=True),
        sa.Column("reviewed_by_id", sa.String(length=36), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_notes", sa.String(length=4000), nullable=True),
        *_traceability_columns(),
    )
    op.create_index("ix_proposals_organization_id", "proposals", ["organization_id"])
    op.create_index("ix_proposals_project_id", "proposals", ["project_id"])

    op.create_table(
        "work_orders",
        _uuid_pk(),
        _fk("proposal_id", "proposals.id"),
        _fk("organization_id", "organizations.id"),
        _fk("project_id", "projects.id"),
        _fk("field_id", "fields.id", nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.String(length=4000), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        *_traceability_columns(),
        sa.UniqueConstraint("proposal_id"),
    )
    op.create_index("ix_work_orders_proposal_id", "work_orders", ["proposal_id"])
    op.create_index("ix_work_orders_organization_id", "work_orders", ["organization_id"])
    op.create_index("ix_work_orders_project_id", "work_orders", ["project_id"])

    op.create_table(
        "evidence_items",
        _uuid_pk(),
        _fk("work_order_id", "work_orders.id"),
        sa.Column("evidence_type", sa.String(length=100), nullable=False),
        sa.Column("data", _JSON, nullable=False),
        sa.Column("notes", sa.String(length=2000), nullable=True),
        *_traceability_columns(),
    )
    op.create_index("ix_evidence_items_work_order_id", "evidence_items", ["work_order_id"])

    op.create_table(
        "learning_records",
        _uuid_pk(),
        _fk("work_order_id", "work_orders.id"),
        sa.Column("summary", sa.String(length=2000), nullable=False),
        sa.Column("data", _JSON, nullable=False),
        sa.Column("outcome", sa.String(length=200), nullable=True),
        *_traceability_columns(),
    )
    op.create_index("ix_learning_records_work_order_id", "learning_records", ["work_order_id"])

    op.create_table(
        "audit_records",
        _uuid_pk(),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=36), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("actor_type", sa.String(length=32), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        _fk("organization_id", "organizations.id"),
        sa.Column("source_module", sa.String(length=64), nullable=False),
        sa.Column("correlation_id", sa.String(length=36), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("before", _JSON, nullable=True),
        sa.Column("after", _JSON, nullable=True),
        sa.Column("context", _JSON, nullable=True),
    )
    op.create_index("ix_audit_records_entity_type", "audit_records", ["entity_type"])
    op.create_index("ix_audit_records_entity_id", "audit_records", ["entity_id"])
    op.create_index("ix_audit_records_organization_id", "audit_records", ["organization_id"])
    op.create_index("ix_audit_records_correlation_id", "audit_records", ["correlation_id"])

    op.create_table(
        "event_outbox",
        _uuid_pk(),
        sa.Column("event_type", sa.String(length=150), nullable=False),
        sa.Column("event_version", sa.String(length=16), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("source_version", sa.String(length=32), nullable=False),
        sa.Column("installation_id", sa.String(length=36), nullable=True),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=True),
        sa.Column("field_id", sa.String(length=36), nullable=True),
        sa.Column("actor_type", sa.String(length=32), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("correlation_id", sa.String(length=36), nullable=False),
        sa.Column("causation_id", sa.String(length=36), nullable=True),
        sa.Column("data", _JSON, nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_event_outbox_event_type", "event_outbox", ["event_type"])
    op.create_index("ix_event_outbox_organization_id", "event_outbox", ["organization_id"])
    op.create_index("ix_event_outbox_correlation_id", "event_outbox", ["correlation_id"])
    op.create_index("ix_event_outbox_status", "event_outbox", ["status"])

    op.create_table(
        "module_event_inbox",
        _uuid_pk(),
        sa.Column("event_id", sa.String(length=150), nullable=False),
        sa.Column("event_type", sa.String(length=150), nullable=False),
        sa.Column("source_module", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", _JSON, nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("event_id"),
    )
    op.create_index("ix_module_event_inbox_event_id", "module_event_inbox", ["event_id"])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("module_event_inbox")
    op.drop_table("event_outbox")
    op.drop_table("audit_records")
    op.drop_table("learning_records")
    op.drop_table("evidence_items")
    op.drop_table("work_orders")
    op.drop_table("proposals")
    op.drop_table("observations")
    op.drop_table("api_keys")
    op.drop_table("fields")
    op.drop_table("farms")
    op.drop_table("projects")
    op.drop_table("memberships")
    op.drop_table("users")
    op.drop_table("organizations")
