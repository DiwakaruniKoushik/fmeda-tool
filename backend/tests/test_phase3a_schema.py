"""
Test Phase 3A: Database Schema Updates
Run with: pytest backend/tests/test_phase3a_schema.py -v
"""
import pytest
from uuid import uuid4
from sqlalchemy.orm import Session

from infrastructure.database.models import (
    Project, Component, SafetyRequirement, SafetyMechanism, FMEDARow
)
from domain.models.component import ComponentType
from infrastructure.database.connection import db_manager


@pytest.fixture
def db_session():
    """Create a test database session"""
    session = db_manager.SessionLocal()
    yield session
    session.close()


def test_fmeda_row_relationships(db_session: Session):
    """Test that FMEDARow foreign key relationships work correctly"""
    
    # Create test project
    project = Project(
        name="Test Project",
        description="Testing Phase 3A schema",
        status="created"
    )
    db_session.add(project)
    db_session.flush()
    
    # Create test component
    component = Component(
        project_id=project.id,
        name="R1",
        type=ComponentType.RESISTOR,
        subtype="fixed_low_dissipation_film",
        nodes=["node1", "node2"],
        fit_rate=10.0,
        failure_modes={"Open circuit": 50.0, "Drift": 50.0}
    )
    db_session.add(component)
    db_session.flush()
    
    # Create safety requirement
    requirement = SafetyRequirement(
        project_id=project.id,
        name="SR1",
        description="System shall not cause unintended acceleration"
    )
    db_session.add(requirement)
    db_session.flush()
    
    # Create safety mechanisms
    mechanism1 = SafetyMechanism(
        project_id=project.id,
        name="Voltage monitoring",
        description="Monitor voltage levels continuously"
    )
    mechanism2 = SafetyMechanism(
        project_id=project.id,
        name="Redundant measurement",
        description="Use redundant sensor for verification"
    )
    db_session.add_all([mechanism1, mechanism2])
    db_session.flush()
    
    # Create FMEDA row with all relationships
    fmeda_row = FMEDARow(
        project_id=project.id,
        component_id=component.id,
        safety_requirement_id=requirement.id,
        component_name=component.name,
        component_type=component.type.value,
        component_subtype=component.subtype,
        failure_rate_fit=10.0,
        failure_mode="Open circuit",
        failure_mode_distribution=50.0,
        failure_cause="Thermal stress causes solder joint fatigue",
        violates_safety_goal=True,
        effect_of_failure="Loss of current path disrupts circuit operation",
        safety_mechanism_id=mechanism1.id,
        failure_mode_coverage="High",
        residual_fit=0.05,
        latent_fault_possible=True,
        latent_failure_cause="If voltage monitoring fails",
        latent_safety_mechanism_id=mechanism2.id,
        latent_coverage="Medium",
        latent_fit=0.02
    )
    db_session.add(fmeda_row)
    db_session.commit()
    
    # Verify relationships
    db_session.refresh(fmeda_row)
    
    assert fmeda_row.project.id == project.id
    assert fmeda_row.component.id == component.id
    assert fmeda_row.safety_requirement.id == requirement.id
    assert fmeda_row.safety_mechanism.id == mechanism1.id
    assert fmeda_row.latent_safety_mechanism.id == mechanism2.id
    
    # Verify backref relationships
    assert len(mechanism1.primary_fmeda_rows) == 1
    assert len(mechanism2.latent_fmeda_rows) == 1
    
    print("✓ All FMEDARow relationships working correctly")


def test_fmeda_row_nullable_mechanisms(db_session: Session):
    """Test that FMEDARow works with None mechanisms (coverage = None)"""
    
    # Create minimal test data
    project = Project(name="Test Project", status="created")
    db_session.add(project)
    db_session.flush()
    
    component = Component(
        project_id=project.id,
        name="C1",
        type=ComponentType.CAPACITOR,
        nodes=["n1", "n2"],
        fit_rate=5.0,
        failure_modes={"Short circuit": 100.0}
    )
    db_session.add(component)
    db_session.flush()
    
    requirement = SafetyRequirement(
        project_id=project.id,
        name="SR1",
        description="Test requirement"
    )
    db_session.add(requirement)
    db_session.flush()
    
    # FMEDA row with no mechanisms (None coverage)
    fmeda_row = FMEDARow(
        project_id=project.id,
        component_id=component.id,
        safety_requirement_id=requirement.id,
        component_name=component.name,
        component_type=component.type.value,
        failure_rate_fit=5.0,
        failure_mode="Short circuit",
        failure_mode_distribution=100.0,
        failure_cause="Dielectric breakdown",
        violates_safety_goal=True,
        effect_of_failure="Creates direct connection between nodes",
        safety_mechanism_id=None,  # No mechanism = None coverage
        failure_mode_coverage="None",
        residual_fit=5.0,
        latent_fault_possible=True,
        latent_failure_cause="No detection possible",
        latent_safety_mechanism_id=None,
        latent_coverage="None",
        latent_fit=5.0
    )
    db_session.add(fmeda_row)
    db_session.commit()
    
    # Verify null mechanisms work
    db_session.refresh(fmeda_row)
    assert fmeda_row.safety_mechanism is None
    assert fmeda_row.latent_safety_mechanism is None
    assert fmeda_row.failure_mode_coverage == "None"
    assert fmeda_row.latent_coverage == "None"
    
    print("✓ Nullable mechanisms working correctly")


def test_cascade_delete(db_session: Session):
    """Test that deleting a project cascades to FMEDA rows"""
    
    # Create test data
    project = Project(name="Delete Test", status="created")
    db_session.add(project)
    db_session.flush()
    
    component = Component(
        project_id=project.id,
        name="R1",
        type=ComponentType.RESISTOR,
        nodes=["n1", "n2"],
        fit_rate=10.0,
        failure_modes={"Open": 100.0}
    )
    requirement = SafetyRequirement(
        project_id=project.id,
        name="SR1",
        description="Test"
    )
    db_session.add_all([component, requirement])
    db_session.flush()
    
    fmeda_row = FMEDARow(
        project_id=project.id,
        component_id=component.id,
        safety_requirement_id=requirement.id,
        component_name="R1",
        component_type="resistor",
        failure_rate_fit=10.0,
        failure_mode="Open",
        failure_mode_distribution=100.0,
        failure_cause="Test",
        effect_of_failure="Test",
        failure_mode_coverage="None",
        residual_fit=10.0,
        latent_coverage="None",
        latent_fit=10.0
    )
    db_session.add(fmeda_row)
    db_session.commit()
    
    row_id = fmeda_row.id
    
    # Delete project
    db_session.delete(project)
    db_session.commit()
    
    # Verify FMEDA row was deleted
    deleted_row = db_session.query(FMEDARow).filter(FMEDARow.id == row_id).first()
    assert deleted_row is None
    
    print("✓ Cascade delete working correctly")


if __name__ == "__main__":
    print("Running Phase 3A schema tests...")
    
    # Run tests
    with db_manager.get_session() as session:
        test_fmeda_row_relationships(session)
        test_fmeda_row_nullable_mechanisms(session)
        test_cascade_delete(session)
    
    print("\n✅ All Phase 3A tests passed!")