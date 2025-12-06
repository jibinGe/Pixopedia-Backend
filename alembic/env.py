# alembic/env.py
from __future__ import annotations
import os, sys
from logging.config import fileConfig
from sqlalchemy import pool, create_engine
from sqlalchemy.engine import Connection
from alembic import context

# make project root importable
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# import settings + Base metadata only (do not import session/engine)
try:
    from app.core.config import settings
    from app.db.base import Base
    # import your models so Base.metadata is populated
    import models.models
except Exception as e:
    raise RuntimeError("Failed to import app settings/metadata: " + str(e))

# Alembic config
config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

# Prepare a sync DB URL for Alembic (strip asyncpg if present)
raw_db_url = str(settings.DATABASE_URL)
ALEMBIC_DB_URL = raw_db_url.replace("+asyncpg", "")

# Debugging help (remove or comment out in production)
print("Alembic will connect to:", ALEMBIC_DB_URL)

# target metadata for 'autogenerate'
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = ALEMBIC_DB_URL
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode using a sync engine built from settings."""
    connectable = create_engine(ALEMBIC_DB_URL, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        do_run_migrations(connection)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
