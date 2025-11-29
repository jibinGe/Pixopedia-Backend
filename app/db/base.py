# app/db/base.py
from sqlalchemy.orm import declarative_base

# single source of truth for declarative base (used by models, session, and alembic)
Base = declarative_base()
