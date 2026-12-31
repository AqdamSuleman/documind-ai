"""Alembic uses the same settings and table definitions as the application."""

from alembic import context

from documind.config import load_settings
from documind.database import Base, create_db_engine


def run_migrations() -> None:
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(
        dialect_name="postgresql", target_metadata=Base.metadata, literal_binds=True
    )
    run_migrations()
else:
    engine = create_db_engine(load_settings())
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            run_migrations()
    finally:
        engine.dispose()
