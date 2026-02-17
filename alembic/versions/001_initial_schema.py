"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-02-16
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enums
    project_status = sa.Enum("planning", "in_progress", "review", "submitted", "complete", "archived", name="projectstatus")
    project_type = sa.Enum("hvac", "plumbing", "piping", "fire_protection", "mechanical", "multi_discipline", "other", name="projecttype")
    project_size = sa.Enum("small", "medium", "large", "xl", name="projectsize")
    project_priority = sa.Enum("low", "normal", "high", "urgent", name="projectpriority")
    drawing_file_type = sa.Enum("dwg", "dxf", "pdf", "dwf", name="drawingfiletype")
    discipline = sa.Enum("mechanical", "plumbing", "fire", "electrical", "arch", name="discipline")
    reference_type = sa.Enum("xref", "copy", "inspiration", "supersedes", name="referencetype")
    client_type = sa.Enum("architect", "engineer", "consultant", "contractor", "owner", "other", name="clienttype")
    org_type = sa.Enum("education", "healthcare", "government", "commercial", "industrial", "residential", "other", name="orgtype")
    project_role = sa.Enum("prime_consultant", "sub_consultant", "architect", "contractor", "owner", name="projectrole")
    event_type = sa.Enum("created", "modified", "deleted", "renamed", "moved", name="eventtype")
    milestone_type = sa.Enum("auto", "manual", name="milestonetype")

    op.create_table(
        "projects",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("project_number", sa.String(20), unique=True, nullable=False),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("project_type", project_type, nullable=False, server_default="other"),
        sa.Column("status", project_status, nullable=False, server_default="planning"),
        sa.Column("priority", project_priority, nullable=False, server_default="normal"),
        sa.Column("directory_path", sa.Text, nullable=False),
        sa.Column("estimated_size", project_size),
        sa.Column("actual_hours", sa.Numeric(10, 2)),
        sa.Column("start_date", sa.Date),
        sa.Column("due_date", sa.Date),
        sa.Column("completed_date", sa.Date),
        sa.Column("tags", ARRAY(sa.String)),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_projects_project_number", "projects", ["project_number"])
    op.create_index("ix_projects_status", "projects", ["status"])
    op.create_index("ix_projects_project_type", "projects", ["project_type"])
    op.create_index("ix_projects_created_at", "projects", ["created_at"])
    op.create_index("ix_projects_updated_at", "projects", ["updated_at"])

    op.create_table(
        "drawings",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("file_path", sa.Text, nullable=False),
        sa.Column("file_type", drawing_file_type, nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger),
        sa.Column("title", sa.String(500)),
        sa.Column("sheet_number", sa.String(50)),
        sa.Column("discipline", discipline),
        sa.Column("revision", sa.String(50)),
        sa.Column("revision_date", sa.Date),
        sa.Column("dwg_version", sa.String(100)),
        sa.Column("thumbnail_path", sa.Text),
        sa.Column("checksum", sa.String(64)),
        sa.Column("last_modified", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_drawings_project_id", "drawings", ["project_id"])
    op.create_index("ix_drawings_filename", "drawings", ["filename"])

    op.create_table(
        "drawing_references",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("source_drawing_id", UUID(as_uuid=True), sa.ForeignKey("drawings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_drawing_id", UUID(as_uuid=True), sa.ForeignKey("drawings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reference_type", reference_type, nullable=False),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_drawing_references_source", "drawing_references", ["source_drawing_id"])
    op.create_index("ix_drawing_references_target", "drawing_references", ["target_drawing_id"])

    op.create_table(
        "file_entries",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_path", sa.Text, unique=True, nullable=False),
        sa.Column("file_name", sa.String(500), nullable=False),
        sa.Column("file_type", sa.String(50)),
        sa.Column("file_size_bytes", sa.BigInteger),
        sa.Column("mime_type", sa.String(200)),
        sa.Column("checksum", sa.String(64)),
        sa.Column("last_modified", sa.DateTime(timezone=True)),
        sa.Column("first_seen", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("last_seen", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("is_deleted", sa.Boolean, server_default="false"),
    )
    op.create_index("ix_file_entries_project_id", "file_entries", ["project_id"])
    op.create_index("ix_file_entries_file_path", "file_entries", ["file_path"])

    op.create_table(
        "clients",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("client_type", client_type, nullable=False, server_default="other"),
        sa.Column("contact_name", sa.String(300)),
        sa.Column("email", sa.String(300)),
        sa.Column("phone", sa.String(50)),
        sa.Column("address", sa.Text),
        sa.Column("website", sa.String(500)),
        sa.Column("notes", sa.Text),
        sa.Column("directory_path", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_clients_name", "clients", ["name"])

    op.create_table(
        "organizations",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("org_type", org_type, nullable=False, server_default="other"),
        sa.Column("contact_name", sa.String(300)),
        sa.Column("email", sa.String(300)),
        sa.Column("phone", sa.String(50)),
        sa.Column("address", sa.Text),
        sa.Column("notes", sa.Text),
        sa.Column("directory_path", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_organizations_name", "organizations", ["name"])

    op.create_table(
        "project_clients",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("client_id", UUID(as_uuid=True), sa.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False),
        sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="SET NULL")),
        sa.Column("role", project_role, nullable=False, server_default="prime_consultant"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_project_clients_project_id", "project_clients", ["project_id"])
    op.create_index("ix_project_clients_client_id", "project_clients", ["client_id"])
    op.create_index("ix_project_clients_project_client", "project_clients", ["project_id", "client_id"])

    op.create_table(
        "activity_log",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_path", sa.Text),
        sa.Column("event_type", event_type, nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger),
        sa.Column("details", JSONB),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_activity_log_project_id", "activity_log", ["project_id"])
    op.create_index("ix_activity_log_timestamp", "activity_log", ["timestamp"])

    op.create_table(
        "project_milestones",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", UUID(as_uuid=True), sa.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("milestone_type", milestone_type, nullable=False, server_default="manual"),
        sa.Column("trigger_rule", sa.Text),
        sa.Column("achieved_at", sa.DateTime(timezone=True)),
        sa.Column("notes", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_project_milestones_project_id", "project_milestones", ["project_id"])


def downgrade() -> None:
    op.drop_table("project_milestones")
    op.drop_table("activity_log")
    op.drop_table("project_clients")
    op.drop_table("organizations")
    op.drop_table("clients")
    op.drop_table("file_entries")
    op.drop_table("drawing_references")
    op.drop_table("drawings")
    op.drop_table("projects")

    for name in [
        "milestonetype", "eventtype", "projectrole", "orgtype", "clienttype",
        "referencetype", "discipline", "drawingfiletype", "projectpriority",
        "projectsize", "projecttype", "projectstatus",
    ]:
        op.execute(f"DROP TYPE IF EXISTS {name}")
