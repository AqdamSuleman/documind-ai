"""PostgreSQL connection and the table used by the API and Alembic."""

from uuid import UUID, uuid4

from sqlalchemy import (
    URL,
    BigInteger,
    CheckConstraint,
    Engine,
    ForeignKey,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .config import Settings
from .exceptions import ConfigurationError


class Base(DeclarativeBase):
    """Registry of database tables used for migrations."""


class DocumentRow(Base):
    __tablename__ = "documents"
    __table_args__ = (
        CheckConstraint("size_bytes >= 0", name="ck_documents_size_nonnegative"),
        CheckConstraint("length(trim(filename)) > 0", name="ck_documents_filename"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int] = mapped_column(BigInteger)


class SourceRow(Base):
    """One immutable source per upload. Metadata-only records have no source."""

    __tablename__ = "document_sources"
    __table_args__ = (
        UniqueConstraint("sha256", name="uq_sources_sha256"),
        CheckConstraint("cardinality(pages) > 0", name="ck_sources_pages"),
        CheckConstraint("octet_length(original) > 0", name="ck_sources_original"),
    )

    document_id: Mapped[UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    sha256: Mapped[str] = mapped_column(String(64))
    media_type: Mapped[str] = mapped_column(String(32))
    # Load the large fields only when explicitly accessed.
    original: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)
    pages: Mapped[list[str]] = mapped_column(ARRAY(Text), deferred=True)


def create_db_engine(settings: Settings) -> Engine:
    if not settings.db_password:
        raise ConfigurationError("Set DOCUMIND_DB_PASSWORD before using PostgreSQL.")

    # URL.create handles special characters in passwords without string formatting.
    url = URL.create(
        "postgresql+psycopg",
        username=settings.db_user,
        password=settings.db_password.get_secret_value(),
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name,
    )
    return create_engine(
        url,
        pool_pre_ping=True,
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )


class ChunkRow(Base):
    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_chunks_document_index"),
        CheckConstraint("chunk_index >= 0 AND page_number > 0", name="ck_chunk_order"),
        CheckConstraint(
            "start_char >= 0 AND end_char > start_char "
            "AND end_char - start_char = length(text)",
            name="ck_chunk_offsets",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    document_id: Mapped[UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE")
    )
    chunk_index: Mapped[int]
    page_number: Mapped[int]
    start_char: Mapped[int]
    end_char: Mapped[int]
    strategy: Mapped[str] = mapped_column(String(16))
    heading: Mapped[str | None] = mapped_column(String(255))
    text: Mapped[str] = mapped_column(Text)
