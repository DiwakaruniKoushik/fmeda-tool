"""
Integration tests for processing API endpoints.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_processing_api.py -v
"""
import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from main import app
from infrastructure.database.connection import db_manager
from infrastructure.database.models import (
    Project, Component, SafetyRequirement, SafetyMechanism
)
from domain.models.component import ComponentType

client = TestClient(app)


@pytest.fixture
def setup_test_project():
    """Create a test project with all required data"""
    with db_manager.get_session() as db:
        # Create project
        project = Project(
            name="Test Processing Project",
            description="For API testing",
            status="components_loaded"
        )
        db.add(project)
        db.flush()
        
        # Create component with failure modes
        component = Component(
            project_id=project.id,
            name="R1",
            type=ComponentType.RESISTOR,
            subtype="fixed_low_dissipation_film",
            nodes=["n1", "n2"],
            fit_rate=10.0,
            failure_modes={
                "Open circuit": 60.0,
                "Drift": 40.0
            }
        )
        db.add(component)
        db.flush()
        
        # Create safety requirement
        requirement = SafetyRequirement(
            project_id=project.id,
            name="SR1",
            description="No unintended acceleration"
        )
        db.add(requirement)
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
            "project_id": str(project.id),
            "component_id": str(component.id),
            "requirement_id": str(requirement.id),
            "mechanism_ids": [str(m.id) for m in mechanisms]
        }
        
        # Cleanup
        db.delete(project)
        db.commit()


class TestProcessingEndpoints:
    """Test processing API endpoints"""
    
    def test_start_processing_success(self, setup_test_project):
        """Test starting processing with valid project"""
        project_id = setup_test_project["project_id"]
        
        response = client.post(f"/api/v1/projects/{project_id}/process")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "processing_id" in data
        assert "websocket_url" in data
        assert data["total_components"] == 1
        assert data["total_failure_modes"] == 2
        assert data["total_safety_requirements"] == 1
        assert data["estimated_ai_calls"] == 2  # 2 failure modes * 1 requirement
    
    def test_start_processing_project_not_found(self):
        """Test starting processing with non-existent project"""
        fake_id = str(uuid4())
        
        response = client.post(f"/api/v1/projects/{fake_id}/process")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_get_fmeda_rows_empty(self, setup_test_project):
        """Test getting FMEDA rows before processing"""
        project_id = setup_test_project["project_id"]
        
        response = client.get(f"/api/v1/projects/{project_id}/fmeda-rows")
        
        assert response.status_code == 200
        assert response.json() == []
    
    def test_get_fmeda_summary_no_results(self, setup_test_project):
        """Test getting summary with no results"""
        project_id = setup_test_project["project_id"]
        
        response = client.get(f"/api/v1/projects/{project_id}/fmeda-summary")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["has_results"] is False
        assert data["total_rows"] == 0
    
    def test_start_processing_with_fewer_mechanisms(self):
        """Test processing works with 1-5 mechanisms (not just 5)"""
        with db_manager.get_session() as db:
            # Create project with only 3 mechanisms
            project = Project(name="Test", status="components_loaded")
            db.add(project)
            db.flush()
            
            component = Component(
                project_id=project.id,
                name="R1",
                type=ComponentType.RESISTOR,
                nodes=["n1", "n2"],
                fit_rate=10.0,
                failure_modes={"Open": 100.0}
            )
            db.add(component)
            
            requirement = SafetyRequirement(
                project_id=project.id,
                name="SR1",
                description="Test"
            )
            db.add(requirement)
            
            # Only 3 mechanisms
            for i in range(3):
                mech = SafetyMechanism(
                    project_id=project.id,
                    name=f"Mech {i}",
                    description="Test"
                )
                db.add(mech)
            
            db.commit()
            
            # Should work with 3 mechanisms
            response = client.post(f"/api/v1/projects/{project.id}/process")
            assert response.status_code == 200
            
            db.delete(project)
            db.commit()


class TestCommitEndpoint:
    """Test FMEDA row commit endpoint"""
    
    def test_commit_rows_success(self, setup_test_project):
        """Test committing FMEDA rows"""
        project_id = setup_test_project["project_id"]
        
        # Create mock FMEDA rows
        rows = [
            {
                "component_id": setup_test_project["component_id"],
                "safety_requirement_id": setup_test_project["requirement_id"],
                "component_name": "R1",
                "component_type": "resistor",
                "component_subtype": "fixed_low_dissipation_film",
                "failure_rate_fit": 10.0,
                "failure_mode": "Open circuit",
                "failure_mode_distribution": 60.0,
                "failure_cause": "Thermal stress",
                "violates_safety_goal": True,
                "effect_of_failure": "Circuit malfunction",
                "safety_mechanism_id": setup_test_project["mechanism_ids"][0],
                "failure_mode_coverage": "High",
                "residual_fit": 0.06,
                "latent_fault_possible": True,
                "latent_failure_cause": "If mechanism fails",
                "latent_safety_mechanism_id": setup_test_project["mechanism_ids"][1],
                "latent_coverage": "Medium",
                "latent_fit": 0.12
            }
        ]
        
        request_data = {
            "rows": rows,
            "user_reviewed": True
        }
        
        response = client.post(
            f"/api/v1/projects/{project_id}/fmeda-rows/commit",
            json=request_data
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert data["rows_committed"] == 1
        assert data["project_id"] == project_id
        assert "metrics" in data
        assert data["metrics"]["total_fit"] > 0
    
    def test_commit_recalculates_fit(self, setup_test_project):
        """Test that commit recalculates FIT based on coverage"""
        project_id = setup_test_project["project_id"]
        
        # Submit row with specific coverage
        rows = [
            {
                "component_id": setup_test_project["component_id"],
                "safety_requirement_id": setup_test_project["requirement_id"],
                "component_name": "R1",
                "component_type": "resistor",
                "component_subtype": None,
                "failure_rate_fit": 100.0,
                "failure_mode": "Open",
                "failure_mode_distribution": 100.0,
                "failure_cause": "Test",
                "violates_safety_goal": True,
                "effect_of_failure": "Test",
                "safety_mechanism_id": setup_test_project["mechanism_ids"][0],
                "failure_mode_coverage": "High",  # 99% coverage
                "residual_fit": 999.0,  # Wrong value - should be recalculated
                "latent_fault_possible": True,
                "latent_failure_cause": "Test",
                "latent_safety_mechanism_id": setup_test_project["mechanism_ids"][1],
                "latent_coverage": "None",
                "latent_fit": 999.0  # Wrong value - should be recalculated
            }
        ]
        
        response = client.post(
            f"/api/v1/projects/{project_id}/fmeda-rows/commit",
            json={"rows": rows, "user_reviewed": True}
        )
        
        assert response.status_code == 200
        
        # Get committed rows
        get_response = client.get(f"/api/v1/projects/{project_id}/fmeda-rows")
        committed_rows = get_response.json()
        
        assert len(committed_rows) == 1
        
        # Check recalculated values
        # High coverage (99%): residual = 100 * 1.0 * (1 - 0.99) = 1.0
        # Latent with None coverage: latent = 100 * 1.0 * 0.99 * (1 - 0.0) = 99.0
        assert committed_rows[0]["residual_fit"] == pytest.approx(1.0, rel=1e-6)
        assert committed_rows[0]["latent_fit"] == pytest.approx(99.0, rel=1e-6)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])