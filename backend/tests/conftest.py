"""
Pytest configuration and shared fixtures for tier testing.
"""
import sys
import os

# Add backend directory to Python path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

import pytest
from unittest.mock import Mock, patch
from uuid import uuid4

from infrastructure.database.common.connection import db_manager
from infrastructure.database.models import (
    Project, Component, SafetyGoal, SafetyMechanism, SystemConfig
)
from domain.models.component import ComponentType
from config.settings import Settings

@pytest.fixture
def mock_settings_tier1():
    """Mock settings for Tier 1 (Core Product)"""
    with patch('config.settings.settings') as mock_settings:
        mock_settings.enable_residual_analysis = False
        mock_settings.enable_latent_analysis = False
        mock_settings.get_current_tier.return_value = "core"
        mock_settings.get_tier_level.return_value = 1
        mock_settings.default_ai_enabled_fields = {
            "failure_cause": True,
            "effect_of_failure": True,
            "safety_mechanism_analysis": False,
            "latent_failure_cause": False,
            "latent_safety_mechanism_analysis": False
        }
        yield mock_settings


@pytest.fixture
def mock_settings_tier2():
    """Mock settings for Tier 2 (Residual Analysis)"""
    with patch('config.settings.settings') as mock_settings:
        mock_settings.enable_residual_analysis = True
        mock_settings.enable_latent_analysis = False
        mock_settings.get_current_tier.return_value = "residual"
        mock_settings.get_tier_level.return_value = 2
        mock_settings.default_ai_enabled_fields = {
            "failure_cause": True,
            "effect_of_failure": True,
            "safety_mechanism_analysis": True,
            "latent_failure_cause": False,
            "latent_safety_mechanism_analysis": False
        }
        yield mock_settings


@pytest.fixture
def mock_settings_tier3():
    """Mock settings for Tier 3 (Latent Analysis)"""
    with patch('config.settings.settings') as mock_settings:
        mock_settings.enable_residual_analysis = True
        mock_settings.enable_latent_analysis = True
        mock_settings.get_current_tier.return_value = "latent"
        mock_settings.get_tier_level.return_value = 3
        mock_settings.default_ai_enabled_fields = {
            "failure_cause": True,
            "effect_of_failure": True,
            "safety_mechanism_analysis": True,
            "latent_failure_cause": True,
            "latent_safety_mechanism_analysis": True
        }
        yield mock_settings


@pytest.fixture
def test_project_tier1():
    """Create a test project for Tier 1 (no mechanisms)"""
    with db_manager.get_session() as db:
        # Create project
        project = Project(
            name="Tier 1 Test Project",
            description="Testing Core Product tier",
            status="components_loaded",
            ai_enabled_fields={
                "failure_cause": True,
                "effect_of_failure": True,
                "safety_mechanism_analysis": False,
                "latent_failure_cause": False,
                "latent_safety_mechanism_analysis": False
            }
        )
        db.add(project)
        db.flush()
        
        # Create component
        component = Component(
            project_id=project.id,
            name="R1",
            type=ComponentType.RESISTOR,
            subtype="fixed_low_dissipation_film",
            nodes=["n1", "n2"],
            fit_rate=10.0,
            failure_modes={"Open circuit": 100.0}
        )
        db.add(component)
        db.flush()
        
        # Create safety goal
        goal = SafetyGoal(
            project_id=project.id,
            name="SR1: No unintended acceleration",
            description="System shall prevent unintended vehicle acceleration"
        )
        db.add(goal)
        db.flush()
        
        # No mechanisms for Tier 1
        
        db.commit()
        
        yield {
            "project": project,
            "component": component,
            "goal": goal,
            "mechanisms": []
        }
        
        # Cleanup
        db.delete(project)
        db.commit()


@pytest.fixture
def test_project_tier2():
    """Create a test project for Tier 2 (with mechanisms)"""
    with db_manager.get_session() as db:
        # Create project
        project = Project(
            name="Tier 2 Test Project",
            description="Testing Residual Analysis tier",
            status="components_loaded",
            ai_enabled_fields={
                "failure_cause": True,
                "effect_of_failure": True,
                "safety_mechanism_analysis": True,
                "latent_failure_cause": False,
                "latent_safety_mechanism_analysis": False
            }
        )
        db.add(project)
        db.flush()
        
        # Create component
        component = Component(
            project_id=project.id,
            name="R1",
            type=ComponentType.RESISTOR,
            subtype="fixed_low_dissipation_film",
            nodes=["n1", "n2"],
            fit_rate=10.0,
            failure_modes={"Open circuit": 100.0}
        )
        db.add(component)
        db.flush()
        
        # Create safety goal
        goal = SafetyGoal(
            project_id=project.id,
            name="SR1: No unintended acceleration",
            description="System shall prevent unintended vehicle acceleration"
        )
        db.add(goal)
        db.flush()
        
        # Create 3 safety mechanisms
        mechanisms = []
        for i in range(3):
            mech = SafetyMechanism(
                project_id=project.id,
                name=f"Mechanism {i+1}",
                description=f"Safety mechanism {i+1} description"
            )
            db.add(mech)
            mechanisms.append(mech)
        
        db.commit()
        
        yield {
            "project": project,
            "component": component,
            "goal": goal,
            "mechanisms": mechanisms
        }
        
        # Cleanup
        db.delete(project)
        db.commit()


@pytest.fixture
def test_project_tier3():
    """Create a test project for Tier 3 (full analysis)"""
    with db_manager.get_session() as db:
        # Create project
        project = Project(
            name="Tier 3 Test Project",
            description="Testing Latent Analysis tier",
            status="components_loaded",
            ai_enabled_fields={
                "failure_cause": True,
                "effect_of_failure": True,
                "safety_mechanism_analysis": True,
                "latent_failure_cause": True,
                "latent_safety_mechanism_analysis": True
            }
        )
        db.add(project)
        db.flush()
        
        # Create component
        component = Component(
            project_id=project.id,
            name="R1",
            type=ComponentType.RESISTOR,
            subtype="fixed_low_dissipation_film",
            nodes=["n1", "n2"],
            fit_rate=10.0,
            failure_modes={"Open circuit": 100.0}
        )
        db.add(component)
        db.flush()
        
        # Create safety goal
        goal = SafetyGoal(
            project_id=project.id,
            name="SR1: No unintended acceleration",
            description="System shall prevent unintended vehicle acceleration"
        )
        db.add(goal)
        db.flush()
        
        # Create 5 safety mechanisms
        mechanisms = []
        for i in range(5):
            mech = SafetyMechanism(
                project_id=project.id,
                name=f"Mechanism {i+1}",
                description=f"Safety mechanism {i+1} description"
            )
            db.add(mech)
            mechanisms.append(mech)
        
        db.commit()
        
        yield {
            "project": project,
            "component": component,
            "goal": goal,
            "mechanisms": mechanisms
        }
        
        # Cleanup
        db.delete(project)
        db.commit()

@pytest.fixture(scope="function")
def reset_system_config():
    """
    Reset SystemConfig before each test to ensure isolation.
    This prevents tier progression from one test affecting another.
    """
    with db_manager.get_session() as db:
        # Delete existing config
        db.query(SystemConfig).delete()
        db.commit()
    
    yield
    