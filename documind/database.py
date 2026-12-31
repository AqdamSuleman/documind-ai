"""PostgreSQL connection and the table used by the API and Alembic."""

from uuid import UUID

from sqlalchemy import BigInteger, CheckConstraint, Engine, String, URL, create_engine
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
