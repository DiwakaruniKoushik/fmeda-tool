"""
End-to-end tests for complete FMEDA processing pipeline.
Tests the full flow from project creation through processing to results.

Run with: docker exec -it fmeda_backend python -m pytest tests/test_e2e_processing.py -v -s
"""
import pytest
import asyncio
from uuid import uuid4
from unittest.mock import AsyncMock, patch
import json

from infrastructure.database.connection import db_manager
from infrastructure.database.models import (
    Project, Component, SafetyRequirement, SafetyMechanism
)
from domain.models.component import ComponentType
from domain.services.fmeda_processor import FMEDAProcessor


@pytest.fixture
def small_test_project():
    """Create a small test project (2 components, 2 failure modes each)"""
    with db_manager.get_session() as db:
        # Create project
        project = Project(
            name="Small E2E Test Project",
            description="End-to-end testing with 2 components",
            status="components_loaded",
            node_dependencies={
                "n1": {"R1": 1},
                "n2": {"R1": 1, "C1": 1},
                "n3": {"C1": 1}
            }
        )
        db.add(project)
        db.flush()
        
        # Create components
        r1 = Component(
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
        
        c1 = Component(
            project_id=project.id,
            name="C1",
            type=ComponentType.CAPACITOR,
            subtype="fixed_plastic_paper",
            nodes=["n2", "n3"],
            fit_rate=5.0,
            failure_modes={
                "Short circuit": 30.0,
                "Open circuit": 70.0
            }
        )
        
        db.add_all([r1, c1])
        db.flush()
        
        # Create safety requirement
        requirement = SafetyRequirement(
            project_id=project.id,
            name="SR1: No unintended acceleration",
            description="The system shall prevent unintended vehicle acceleration under all conditions"
        )
        db.add(requirement)
        db.flush()
        
        # Create 3 safety mechanisms
        mechanisms = [
            SafetyMechanism(
                project_id=project.id,
                name="Voltage monitoring",
                description="Continuously monitor supply voltage and flag out-of-range conditions"
            ),
            SafetyMechanism(
                project_id=project.id,
                name="Redundant measurement",
                description="Use independent sensor to verify critical measurements"
            ),
            SafetyMechanism(
                project_id=project.id,
                name="CRC verification",
                description="Apply cyclic redundancy check to all safety-critical data transfers"
            )
        ]
        
        for mech in mechanisms:
            db.add(mech)
        
        db.commit()
        
        yield {
            "project": project,
            "components": [r1, c1],
            "requirement": requirement,
            "mechanisms": mechanisms
        }
        
        # Cleanup
        db.delete(project)
        db.commit()


class TestEndToEndWithMockLLM:
    """Test complete processing pipeline with mocked LLM responses"""
    
    @pytest.mark.asyncio
    async def test_complete_processing_flow(self, small_test_project):
        """Test full processing pipeline with mocked LLM"""
        
        project = small_test_project["project"]
        mechanisms = small_test_project["mechanisms"]
        
        # Mock LLM response
        mock_ai_response = {
            "failure_cause": "Thermal stress causes solder joint fatigue over time",
            "effect_of_failure": "Loss of current path disrupts circuit operation, "
                                 "potentially causing system malfunction and safety hazard",
            "violates_safety_goal": True,
            "safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "High"},
                {"mechanism_id": str(mechanisms[1].id), "coverage": "Medium"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "Low"}
            ],
            "latent_fault_possible": True,
            "latent_failure_cause": "If voltage monitoring fails, the fault may go undetected",
            "latent_safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "Medium"},
                {"mechanism_id": str(mechanisms[1].id), "coverage": "Low"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "None"}
            ]
        }
        
        # Patch the LLM client
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_ai_response)
            mock_get_client.return_value = mock_client
            
            # Create processor and run
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                
                progress_updates = []
                
                async def capture_progress(data):
                    progress_updates.append(data)
                
                results, errors = await processor.process_project(
                    project.id,
                    progress_callback=capture_progress
                )
                
                # Validate results
                # 2 components × 2 failure modes × 1 requirement = 4 rows
                assert len(results) == 4
                assert len(errors) == 0
                
                # Check progress updates
                assert len(progress_updates) == 4
                assert progress_updates[-1]["completed"] == 4
                assert progress_updates[-1]["percent"] == 100.0
                
                # Validate first result
                first_result = results[0]
                assert first_result.component_name in ["R1", "C1"]
                assert first_result.failure_cause == mock_ai_response["failure_cause"]
                assert first_result.effect_of_failure == mock_ai_response["effect_of_failure"]
                assert first_result.failure_mode_coverage == "High"  # Best mechanism selected
                assert first_result.safety_mechanism_id == mechanisms[0].id
                
                # Validate FIT calculations
                # High coverage (99%): residual should be ~1% of mode FIT
                # For R1 Open (10 FIT × 60% = 6 FIT): residual = 6 × 0.01 = 0.06
                assert first_result.residual_fit < first_result.failure_rate_fit
                assert first_result.latent_fit > 0
    
    @pytest.mark.asyncio
    async def test_mechanism_selection_priority(self, small_test_project):
        """Test that mechanism selection follows High > Medium > Low > None priority"""
        
        project = small_test_project["project"]
        mechanisms = small_test_project["mechanisms"]
        
        # Mock response where second mechanism has High coverage
        mock_response = {
            "failure_cause": "Test",
            "effect_of_failure": "Test effect",
            "violates_safety_goal": True,
            "safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "Low"},
                {"mechanism_id": str(mechanisms[1].id), "coverage": "High"},  # This should be selected
                {"mechanism_id": str(mechanisms[2].id), "coverage": "Medium"}
            ],
            "latent_fault_possible": True,
            "latent_failure_cause": "Test latent",
            "latent_safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[1].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "None"}
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                results, _ = await processor.process_project(project.id)
                
                # All results should select mechanism[1] (High coverage)
                for result in results:
                    assert result.safety_mechanism_id == mechanisms[1].id
                    assert result.failure_mode_coverage == "High"
    
    @pytest.mark.asyncio
    async def test_error_handling(self, small_test_project):
        """Test that processing continues after individual failures"""
        
        project = small_test_project["project"]
        
        call_count = [0]
        
        async def mock_generate_with_failure(prompt):
            call_count[0] += 1
            if call_count[0] == 2:  # Fail on second call
                raise Exception("Simulated LLM failure")
            return {
                "failure_cause": "Test",
                "effect_of_failure": "Test",
                "violates_safety_goal": True,
                "safety_mechanism_analysis": [
                    {"mechanism_id": str(m.id), "coverage": "High"}
                    for m in small_test_project["mechanisms"]
                ],
                "latent_fault_possible": True,
                "latent_failure_cause": "Test",
                "latent_safety_mechanism_analysis": [
                    {"mechanism_id": str(m.id), "coverage": "None"}
                    for m in small_test_project["mechanisms"]
                ]
            }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(side_effect=mock_generate_with_failure)
            mock_get_client.return_value = mock_client
            
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                results, errors = await processor.process_project(project.id)
                
                # Should have 3 successful results and 1 error
                assert len(results) == 3
                assert len(errors) == 1
                
                # Check error details
                assert "Simulated LLM failure" in errors[0]["error"]


class TestCircuitContextBuilding:
    """Test circuit context generation"""
    
    def test_circuit_context_includes_connections(self, small_test_project):
        """Test that circuit context shows component connections"""
        from domain.services.prompt_builder import FMEDAPromptBuilder
        
        project = small_test_project["project"]
        components = small_test_project["components"]
        r1 = components[0]  # R1
        
        context = FMEDAPromptBuilder.build_circuit_context(
            r1,
            components,
            project.node_dependencies
        )
        
        assert "R1" in context
        assert "resistor" in context
        assert "n1" in context
        assert "n2" in context
        assert "C1" in context  # Connected component
        assert "Node n2 connects to:" in context


class TestFITCalculations:
    """Test FIT calculations are correct"""
    
    @pytest.mark.asyncio
    async def test_fit_calculations_accuracy(self, small_test_project):
        """Test that FIT calculations match expected ISO 26262 formulas"""
        
        project = small_test_project["project"]
        mechanisms = small_test_project["mechanisms"]
        
        mock_response = {
            "failure_cause": "Test",
            "effect_of_failure": "Test",
            "violates_safety_goal": True,
            "safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "Medium"}
                for m in mechanisms
            ],
            "latent_fault_possible": True,
            "latent_failure_cause": "Test",
            "latent_safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "Low"}
                for m in mechanisms
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                results, _ = await processor.process_project(project.id)
                
                # Find R1 Open circuit result
                r1_open = next(
                    r for r in results 
                    if r.component_name == "R1" and r.failure_mode == "Open circuit"
                )
                
                # Validate calculations
                # Base: 10 FIT, Distribution: 60%
                # Mode FIT = 10 × 0.6 = 6.0
                # Medium primary coverage (90%), Low latent coverage (60%)
                # Residual = 6.0 × (1 - 0.90) = 0.6
                # Latent = 6.0 × 0.90 × (1 - 0.60) = 2.16
                
                assert r1_open.residual_fit == pytest.approx(0.6, rel=1e-6)
                assert r1_open.latent_fit == pytest.approx(2.16, rel=1e-6)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])