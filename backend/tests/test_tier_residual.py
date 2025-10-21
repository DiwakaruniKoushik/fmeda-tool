# backend/tests/test_tier_residual.py
"""
Tests for Tier 2 (Residual Analysis) functionality.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_tier_residual.py -v
"""
import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime

from domain.services.fmeda_processor import FMEDAProcessor
from domain.services.prompt_builder import FMEDAPromptBuilder
from infrastructure.database.common.connection import db_manager
from infrastructure.database.models import SystemConfig
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

class TestTier2Startup:
    """Test startup validation for Tier 2"""
    
    def test_upgrade_tier1_to_tier2(self, mock_settings_tier2):
        """Test upgrading from Tier 1 to Tier 2"""
        # First, ensure we have a clean slate by deleting and recreating config
        with db_manager.get_session() as db:
            # Delete any existing config
            db.query(SystemConfig).delete()
            db.commit()
            
            # Create fresh Tier 1 config
            config = SystemConfig(
                id=1,
                highest_tier_enabled="core",
                residual_enabled_at=None,
                latent_enabled_at=None
            )
            db.add(config)
            db.commit()
        
        # Now upgrade to Tier 2
        from main import validate_and_enforce_tier_progression
        with patch('config.settings.settings', mock_settings_tier2):
            validate_and_enforce_tier_progression()
        
        # Verify upgrade (in new session)
        with db_manager.get_session() as db:
            config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
            assert config.highest_tier_enabled == "residual"
            assert config.residual_enabled_at is not None
            assert config.latent_enabled_at is None
    
    def test_fresh_install_tier2(self, mock_settings_tier2):
        """Test fresh installation can start at Tier 2"""
        with db_manager.get_session() as db:
            # Clear system config
            db.query(SystemConfig).delete()
            db.commit()
            
            # Simulate startup at Tier 2
            from main import validate_and_enforce_tier_progression
            with patch('config.settings.settings', mock_settings_tier2):
                validate_and_enforce_tier_progression()
            
            # Verify system config created at Tier 2
            config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
            assert config is not None
            assert config.highest_tier_enabled == "residual"
            assert config.residual_enabled_at is not None


class TestTier2PromptBuilder:
    """Test prompt building for Tier 2"""
    
    def test_residual_prompt_structure(self, test_project_tier2):
        """Test that Residual prompt includes mechanisms but not latent analysis"""
        component = test_project_tier2["component"]
        goal = test_project_tier2["goal"]
        mechanisms = test_project_tier2["mechanisms"]
        
        prompt = FMEDAPromptBuilder.build_fmeda_prompt(
            component=component,
            failure_mode="Open circuit",
            failure_distribution=100.0,
            safety_goal=goal,
            safety_mechanisms=mechanisms,
            circuit_context="Test context",
            tier_level="residual"
        )
        
        # Verify inclusions
        assert "SAFETY MECHANISMS AVAILABLE" in prompt
        assert "ISO 26262 APPENDIX D COVERAGE GUIDANCE" in prompt
        assert f"you must evaluate all {len(mechanisms)}" in prompt
        
        # Verify task
        assert "evaluate which safety mechanisms can detect it" in prompt
        
        # Verify output format
        assert "failure_cause" in prompt
        assert "effect_of_failure" in prompt
        assert "safety_mechanism_analysis" in prompt
        assert "latent_failure_cause" not in prompt
        assert "latent_safety_mechanism_analysis" not in prompt


class TestTier2Processing:
    """Test FMEDA processing for Tier 2"""
    
    @pytest.mark.asyncio
    async def test_tier2_requires_mechanisms(self, test_project_tier1, mock_settings_tier2):
        """Test that Tier 2 processing requires mechanisms"""
        project = test_project_tier1["project"]  # Has no mechanisms
        
        with patch('domain.services.fmeda_processor.settings', mock_settings_tier2):
            with db_manager.get_session() as db:
                processor = FMEDAProcessor(db)
                
                with pytest.raises(ValueError) as exc:
                    await processor.process_project(project.id)
                
                assert "requires 1-5 safety mechanisms" in str(exc.value)
    
    @pytest.mark.asyncio
    async def test_tier2_processing_with_mechanisms(self, test_project_tier2, mock_settings_tier2):
        """Test processing with mechanisms in Tier 2"""
        project = test_project_tier2["project"]
        mechanisms = test_project_tier2["mechanisms"]
        
        # Mock AI response (Tier 2 format)
        mock_response = {
            "failure_cause": "Thermal stress causes solder joint fatigue",
            "effect_of_failure": "Circuit path is interrupted",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "High"},
                {"mechanism_id": str(mechanisms[1].id), "coverage": "Medium"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "Low"}
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier2):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    results, errors = await processor.process_project(project.id)
        
        # Verify results
        assert len(results) == 1
        assert len(errors) == 0
        
        result = results[0]
        assert result.safety_mechanism_id == mechanisms[0].id  # Best (High)
        assert result.failure_mode_coverage == "High"
        assert result.latent_failure_cause is None
        assert result.latent_coverage == "None"
    
    @pytest.mark.asyncio
    async def test_tier2_fit_calculation_with_coverage(self, test_project_tier2, mock_settings_tier2):
        """Test FIT calculation in Tier 2 with coverage"""
        project = test_project_tier2["project"]
        mechanisms = test_project_tier2["mechanisms"]
        
        mock_response = {
            "failure_cause": "Test",
            "effect_of_failure": "Test",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "High"},  # 99%
                {"mechanism_id": str(mechanisms[1].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "None"}
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier2):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    results, _ = await processor.process_project(project.id)
        
        result = results[0]
        
        # Tier 2 calculation: residual_fit = FIT × distribution × (1 - coverage%)
        # 10.0 FIT × 100% × (1 - 0.99) = 0.1
        assert result.residual_fit == pytest.approx(0.1, rel=1e-6)
        
        # Latent FIT: FIT × distribution × coverage × (1 - 0%) = 9.9
        # But latent coverage is "None" (0%), so: 10.0 × 1.0 × 0.99 × 1.0 = 9.9
        assert result.latent_fit == pytest.approx(9.9, rel=1e-6)


class TestTier2APIBehavior:
    """Test API endpoints for Tier 2"""
    
    def test_tier2_status_endpoint(self, mock_settings_tier2):
        """Test tier status endpoint returns Tier 2 info"""
        with patch('config.settings.settings', mock_settings_tier2):
            with patch('api.routers.system.settings', mock_settings_tier2):
                response = client.get("/api/v1/system/tier-status")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["current_tier"] == "residual"
        assert data["tier_level"] == 2
        assert data["features"]["residual_analysis_enabled"] is True
        assert data["features"]["latent_analysis_enabled"] is False
    
    def test_tier2_ai_config_latent_warning(self, test_project_tier2, mock_settings_tier2):
        """Test that enabling Tier 3 fields in Tier 2 returns warnings"""
        project_id = str(test_project_tier2["project"].id)
        
        with patch('config.settings.settings', mock_settings_tier2):
            with patch('api.routers.projects.settings', mock_settings_tier2):
                response = client.put(
                    f"/api/v1/projects/{project_id}/ai-config",
                    json={
                        "ai_enabled_fields": {
                            "failure_cause": True,
                            "effect_of_failure": True,
                            "safety_mechanism_analysis": True,
                            "latent_failure_cause": True,  # Tier 3 field
                            "latent_safety_mechanism_analysis": True  # Tier 3 field
                        }
                    }
                )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have warnings about Tier 3 fields
        assert len(data["warnings"]) > 0
        assert any("Tier 3" in w for w in data["warnings"])


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])