# backend/tests/unit/conftest.py

"""
Pytest configuration for unit tests (no database required).
These tests only need MongoDB for reference data.
"""

import sys
import os

# Add backend directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import pytest

# Simple fixture to ensure MongoDB is available
@pytest.fixture(scope="session")
def mongo_available():
    """Check if MongoDB is available for tests"""
    from infrastructure.database.common.mongo_connection import mongo_manager
    if not mongo_manager.check_connection_sync():
        pytest.skip("MongoDB not available")
    return True