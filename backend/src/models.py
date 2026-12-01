from sqlalchemy import (
    JSON, BigInteger, Boolean, Column, ForeignKey, Index, Integer, MetaData, String, Table, Text,
)


metadata = MetaData()
users = Table(
    "users", metadata,
    Column("email", String(160), primary_key=True),
    Column("role", String(16), nullable=False),
    Column("password_hash", String(256), nullable=False),
)
inputs = Table(
    "input_batches", metadata,
    Column("id", String(36), primary_key=True),
    Column("label", String(100), nullable=False),
    Column("owner", String(160), ForeignKey("users.email"), nullable=False),
    Column("checksum", String(64), nullable=False),
    Column("payload", JSON, nullable=False),
    Column("is_demo", Boolean, nullable=False),
    Column("created_at_ms", BigInteger, nullable=False),
)
runs = Table(
    "runs", metadata,
    Column("id", String(36), primary_key=True),
    Column("input_id", String(36), ForeignKey("input_batches.id"), nullable=False),
    Column("actor", String(160), ForeignKey("users.email"), nullable=False),
    Column("status", String(16), nullable=False),
    Column("created_at_ms", BigInteger, nullable=False),
    Column("finished_at_ms", BigInteger),
    Column("attempts", Integer, nullable=False),
    Column("claim", String(36)),
    Column("lease_at_ms", BigInteger),
    Column("error", Text),
    Index("runs_claim_order", "status", "created_at_ms"),
)
results = Table(
    "run_evidence", metadata,
    Column("run_id", String(36), ForeignKey("runs.id"), primary_key=True),
    Column("checksum", String(64), nullable=False),
    Column("evidence", JSON, nullable=False),
)
audits = Table(
    "audit_events", metadata,
    Column("id", String(36), primary_key=True),
    Column("actor", String(160), ForeignKey("users.email"), nullable=False),
    Column("action", String(24), nullable=False),
    Column("subject", String(36), nullable=False),
    Column("created_at_ms", BigInteger, nullable=False),
    Index("audit_created", "created_at_ms"),
)
billing_closings = Table(
    "billing_closings", metadata,
    Column("id", String(36), primary_key=True),
    Column("range_start_ms", BigInteger),
    Column("range_end_ms", BigInteger, nullable=False),
    Column("status", String(16), nullable=False),
    Column("pending", Integer, unique=True),
    Column("actor", String(160), ForeignKey("users.email"), nullable=False),
    Column("total_bytes", BigInteger),
    Column("run_count", Integer),
    Column("page_count", Integer),
    Column("checksum", String(64)),
    Column("created_at_ms", BigInteger, nullable=False),
    Column("closed_at_ms", BigInteger),
    Index("billing_closings_created", "created_at_ms"),
)
billing_run_entries = Table(
    "billing_run_entries", metadata,
    Column("run_id", String(36), ForeignKey("runs.id"), primary_key=True),
    Column("closing_id", String(36), ForeignKey("billing_closings.id"), nullable=False),
    Column("owner", String(160), ForeignKey("users.email"), nullable=False),
    Column("finished_at_ms", BigInteger, nullable=False),
    Index("billing_run_entries_closing", "closing_id"),
)
billing_page_entries = Table(
    "billing_page_entries", metadata,
    Column("closing_id", String(36), ForeignKey("billing_closings.id"), primary_key=True),
    Column("line_id", String(16), primary_key=True),
    Column("sample_pitch_mm", Integer, primary_key=True),
    Column("digest", String(64), primary_key=True),
    Column("stored_bytes", BigInteger, nullable=False),
    Column("owners", JSON, nullable=False),
)
billing_shares = Table(
    "billing_shares", metadata,
    Column("closing_id", String(36), ForeignKey("billing_closings.id"), primary_key=True),
    Column("owner", String(160), ForeignKey("users.email"), primary_key=True),
    Column("share_bytes", BigInteger, nullable=False),
)
