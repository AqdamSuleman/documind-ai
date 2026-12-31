"""Create the document metadata table."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("length(trim(filename)) > 0", name="ck_documents_filename"),
        sa.CheckConstraint("size_bytes >= 0", name="ck_documents_size_nonnegative"),
    )


def downgrade() -> None:
    op.drop_table("documents")
