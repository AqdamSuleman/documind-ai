"""Store original uploads and ordered page text alongside existing documents."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.create_table(
        "document_sources",
        sa.Column(
            "document_id",
            sa.Uuid(),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("media_type", sa.String(32), nullable=False),
        sa.Column("original", sa.LargeBinary(), nullable=False),
        sa.Column("pages", ARRAY(sa.Text()), nullable=False),
        sa.UniqueConstraint("sha256", name="uq_sources_sha256"),
        sa.CheckConstraint("cardinality(pages) > 0", name="ck_sources_pages"),
        sa.CheckConstraint("octet_length(original) > 0", name="ck_sources_original"),
    )


def downgrade() -> None:
    op.drop_table("document_sources")
