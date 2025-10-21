# tests/integration/conftest.py

"""Pytest configuration for integration tests"""
import sys
import os

backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import pytest
from infrastructure.database.common.connection import db_manager
from infrastructure.database.models import Base

@pytest.fixture(scope="session", autouse=True)  # ← autouse=True is critical!
def setup_database():
    """Ensure database tables exist for integration tests"""
    print("\n🔧 Setting up PostgreSQL tables for integration tests...")
    Base.metadata.create_all(bind=db_manager.engine)
    print("✓ PostgreSQL tables created\n")
    yield
    # No teardown - leave tables for inspection