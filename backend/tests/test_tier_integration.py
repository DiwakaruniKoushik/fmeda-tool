# backend/tests/test_tier_integration.py

"""
Integration tests across multiple tiers.
Tests tier transitions, reprocessing, and cross-tier scenarios.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_tier_integration.py -v
"""
import pytest
from unittest.mock import AsyncMock, patch

from domain.services.fmeda_processor import FMEDAProcessor
from infrastructure.database.common.connection import db_manager
from infrastructure.database.models import SafetyMechanism, Project  # ADD Project HERE
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


class TestTierTransitions:
    """Test project behavior across tier transitions"""
    
    @pytest.mark.asyncio
    async def test_tier1_project_reprocessed_in_tier2(
        self, test_project_tier1, mock_settings_tier1, mock_settings_tier2
    ):
        """Test that Tier 1 project can be reprocessed with Tier 2 features after upgrade"""
        project = test_project_tier1["project"]
        
        # First: Process in Tier 1
        mock_tier1_response = {
            "failure_cause": "Tier 1 analysis",
            "effect_of_failure": "Tier 1 effect"
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_tier1_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier1):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    tier1_results, _ = await processor.process_project(project.id)
        
        # Verify Tier 1 results
        assert len(tier1_results) == 1
        assert tier1_results[0].safety_mechanism_id is None
        assert tier1_results[0].failure_mode_coverage == "None"
        
        # Now: Add mechanisms to project (simulating tier upgrade requirement)
        mechanisms = []
        with db_manager.get_session() as db:
            # Refresh project in this session
            db_project = db.query(Project).filter(Project.id == project.id).first()
            
            for i in range(3):
                mech = SafetyMechanism(
                    project_id=db_project.id,
                    name=f"Upgraded Mech {i}",
                    description=f"Added for Tier 2"
                )
                db.add(mech)
            db.commit()
            
            # Get mechanisms while still in session
            mechanisms = db.query(SafetyMechanism).filter(
                SafetyMechanism.project_id == db_project.id
            ).all()
            
            # Store mechanism IDs
            mech_ids = [m.id for m in mechanisms]
        
        # Reprocess in Tier 2
        mock_tier2_response = {
            "failure_cause": "Tier 2 analysis",
            "effect_of_failure": "Tier 2 effect",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(mech_ids[0]), "coverage": "High"},
                {"mechanism_id": str(mech_ids[1]), "coverage": "Medium"},
                {"mechanism_id": str(mech_ids[2]), "coverage": "Low"}
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_tier2_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier2):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    tier2_results, _ = await processor.process_project(project.id)
        
        # Verify Tier 2 results have mechanism analysis
        assert len(tier2_results) == 1
        assert tier2_results[0].safety_mechanism_id == mech_ids[0]
        assert tier2_results[0].failure_mode_coverage == "High"
        assert tier2_results[0].residual_fit < tier1_results[0].residual_fit  # Better coverage
    
    @pytest.mark.asyncio
    async def test_tier1_project_requires_mechanisms_for_tier2_processing(
        self, test_project_tier1, mock_settings_tier2
    ):
        """Test that Tier 1 project without mechanisms fails Tier 2 processing"""
        project = test_project_tier1["project"]
        
        with patch('domain.services.fmeda_processor.settings', mock_settings_tier2):
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                
                with pytest.raises(ValueError) as exc:
                    await processor.process_project(project.id)
                
                assert "requires 1-5 safety mechanisms" in str(exc.value)


class TestCrossTierValidation:
    """Test validation across tier boundaries"""
    
    def test_mechanism_count_validation_tier1_vs_tier2(
        self, test_project_tier1, test_project_tier2, 
        mock_settings_tier1, mock_settings_tier2
    ):
        """Test that mechanism count validation differs by tier"""
        # Tier 1: Can process without mechanisms
        with patch('domain.services.fmeda_processor.settings', mock_settings_tier1):
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                # Should not raise during init
                assert processor.tier_level == "core"
        
        # Tier 2: Cannot process without mechanisms
        with patch('domain.services.fmeda_processor.settings', mock_settings_tier2):
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                # Will raise during process_project call (tested above)
                assert processor.tier_level == "residual"


class TestReprocessingScenarios:
    """Test reprocessing projects across tiers"""
    
    @pytest.mark.asyncio
    async def test_same_project_different_tier_different_results(
        self, test_project_tier3, mock_settings_tier2, mock_settings_tier3
    ):
        """Test that same project produces different results in different tiers"""
        project = test_project_tier3["project"]
        mechanisms = test_project_tier3["mechanisms"]
        
        # Process in Tier 2 (no latent)
        mock_tier2_response = {
            "failure_cause": "Test cause",
            "effect_of_failure": "Test effect",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "Medium"}
                for m in mechanisms
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_tier2_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier2):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    tier2_results, _ = await processor.process_project(project.id)
        
        # Process in Tier 3 (with latent)
        mock_tier3_response = {
            "failure_cause": "Test cause",
            "effect_of_failure": "Test effect",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "Medium"}
                for m in mechanisms
            ],
            "latent_failure_cause": "Latent analysis",
            "latent_safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "Low"}
                for m in mechanisms
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_tier3_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier3):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    tier3_results, _ = await processor.process_project(project.id)
        
        # Compare results
        tier2_result = tier2_results[0]
        tier3_result = tier3_results[0]
        
        # Tier 2: No latent fields
        assert tier2_result.latent_failure_cause is None
        assert tier2_result.latent_safety_mechanism_id is None
        
        # Tier 3: Has latent fields
        assert tier3_result.latent_failure_cause is not None
        assert tier3_result.latent_safety_mechanism_id is not None
        
        # Latent FIT should differ
        assert tier3_result.latent_fit != tier2_result.latent_fit


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])