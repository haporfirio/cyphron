"""Add Phase 3 deep monitoring models and extend clients/monitor_configs

Revision ID: 004
Revises: 003
Create Date: 2026-03-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- New tables ---

    # Access logs (raw log storage)
    op.create_table(
        "access_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("source_ip", sa.String(45), nullable=False),
        sa.Column("method", sa.String(10), nullable=False),
        sa.Column("path", sa.String(2048), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column(
            "body_bytes_sent", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
        sa.Column("user_agent", sa.String(1024), nullable=True),
        sa.Column("referer", sa.String(2048), nullable=True),
        sa.Column("country_code", sa.String(2), nullable=True),
        sa.Column("log_format", sa.String(20), nullable=False),
        sa.Column("raw_line", sa.Text(), nullable=True),
        sa.Column("logged_at", sa.DateTime(), nullable=False),
        sa.Column(
            "ingested_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_access_logs_client_id", "access_logs", ["client_id"])
    op.create_index("ix_access_logs_source_ip", "access_logs", ["source_ip"])
    op.create_index(
        "ix_access_logs_client_time", "access_logs", ["client_id", "logged_at"]
    )
    op.create_index(
        "ix_access_logs_client_ip", "access_logs", ["client_id", "source_ip"]
    )

    # Log detections (attack/anomaly detections)
    op.create_table(
        "log_detections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("detection_type", sa.String(50), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("source_ip", sa.String(45), nullable=True),
        sa.Column("path", sa.String(2048), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("matched_pattern", sa.String(500), nullable=True),
        sa.Column("count", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column(
            "detected_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_log_detections_client_id", "log_detections", ["client_id"])

    # Technologies (fingerprinted techs)
    op.create_table(
        "technologies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("version", sa.String(50), nullable=True),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column(
            "detected_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "last_seen",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("client_id", "name", "version", name="uq_tech_per_client"),
    )
    op.create_index("ix_technologies_client_id", "technologies", ["client_id"])

    # CVE findings (vulnerability scan results)
    op.create_table(
        "cve_findings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "technology_id",
            sa.Integer(),
            sa.ForeignKey("technologies.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("cve_id", sa.String(20), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("cvss_score", sa.Float(), nullable=True),
        sa.Column("cvss_severity", sa.String(20), nullable=True),
        sa.Column("published", sa.String(30), nullable=True),
        sa.Column("nvd_url", sa.String(255), nullable=False),
        sa.Column(
            "found_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "last_checked",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("client_id", "cve_id", name="uq_cve_per_client"),
    )
    op.create_index("ix_cve_findings_client_id", "cve_findings", ["client_id"])

    # Cloudflare snapshots
    op.create_table(
        "cloudflare_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("snapshot_type", sa.String(30), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("period_start", sa.DateTime(), nullable=False),
        sa.Column("period_end", sa.DateTime(), nullable=False),
        sa.Column(
            "pulled_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_cloudflare_snapshots_client_id", "cloudflare_snapshots", ["client_id"]
    )

    # AI summaries
    op.create_table(
        "ai_summaries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "client_id",
            sa.Integer(),
            sa.ForeignKey("clients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("summary_type", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("model_used", sa.String(50), nullable=False),
        sa.Column(
            "alert_id",
            sa.Integer(),
            sa.ForeignKey("alerts.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "generated_at",
            sa.DateTime(),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_ai_summaries_client_id", "ai_summaries", ["client_id"])

    # --- Extend existing tables ---

    # Add fields to clients
    op.add_column(
        "clients",
        sa.Column("api_key", sa.String(64), nullable=True, unique=True),
    )
    op.create_index("ix_clients_api_key", "clients", ["api_key"])
    op.add_column(
        "clients",
        sa.Column("expected_countries", sa.JSON(), nullable=True),
    )
    op.add_column(
        "clients",
        sa.Column("cloudflare_token", sa.String(255), nullable=True),
    )
    op.add_column(
        "clients",
        sa.Column("cloudflare_zone_id", sa.String(64), nullable=True),
    )

    # Add fields to monitor_configs
    op.add_column(
        "monitor_configs",
        sa.Column(
            "cve_scan_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.add_column(
        "monitor_configs",
        sa.Column(
            "log_analysis_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )


def downgrade() -> None:
    # Drop new columns from monitor_configs
    op.drop_column("monitor_configs", "log_analysis_enabled")
    op.drop_column("monitor_configs", "cve_scan_enabled")

    # Drop new columns from clients
    op.drop_column("clients", "cloudflare_zone_id")
    op.drop_column("clients", "cloudflare_token")
    op.drop_column("clients", "expected_countries")
    op.drop_index("ix_clients_api_key", table_name="clients")
    op.drop_column("clients", "api_key")

    # Drop new tables (reverse order of creation)
    op.drop_index("ix_ai_summaries_client_id", table_name="ai_summaries")
    op.drop_table("ai_summaries")
    op.drop_index("ix_cloudflare_snapshots_client_id", table_name="cloudflare_snapshots")
    op.drop_table("cloudflare_snapshots")
    op.drop_index("ix_cve_findings_client_id", table_name="cve_findings")
    op.drop_table("cve_findings")
    op.drop_index("ix_technologies_client_id", table_name="technologies")
    op.drop_table("technologies")
    op.drop_index("ix_log_detections_client_id", table_name="log_detections")
    op.drop_table("log_detections")
    op.drop_index("ix_access_logs_client_ip", table_name="access_logs")
    op.drop_index("ix_access_logs_client_time", table_name="access_logs")
    op.drop_index("ix_access_logs_source_ip", table_name="access_logs")
    op.drop_index("ix_access_logs_client_id", table_name="access_logs")
    op.drop_table("access_logs")
