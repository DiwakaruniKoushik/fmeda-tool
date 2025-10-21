# backend/tests/test_tier_core.py
"""
Tests for Tier 1 (Core Product) functionality.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_tier_core.py -v
"""
import pytest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from datetime import datetime  # ADD THIS

from domain.services.fmeda_processor import FMEDAProcessor
from domain.services.prompt_builder import FMEDAPromptBuilder
from infrastructure.database.common.connection import db_manager
from infrastructure.database.models import SystemConfig
from fastapi.testclient import TestClient
from main import app


client = TestClient(app)


class TestTier1Startup:
    """Test startup validation for Tier 1"""
    
    def test_fresh_install_tier1(self, mock_settings_tier1):
        """Test fresh installation starts at Tier 1"""
        with db_manager.get_session() as db:
            # Clear system config
            db.query(SystemConfig).delete()
            db.commit()
            
            # Simulate startup
            from main import validate_and_enforce_tier_progression
            with patch('config.settings.settings', mock_settings_tier1):
                validate_and_enforce_tier_progression()
            
            # Verify system config created at Tier 1
            config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
            assert config is not None
            assert config.highest_tier_enabled == "core"
            assert config.residual_enabled_at is None
            assert config.latent_enabled_at is None
    
    def test_downgrade_from_tier2_blocked(self, mock_settings_tier1):
        """Test that downgrade from Tier 2 to Tier 1 is blocked"""
        with db_manager.get_session() as db:
            # Delete and recreate config at Tier 2
            db.query(SystemConfig).delete()
            db.commit()
            
            config = SystemConfig(
                id=1,
                highest_tier_enabled="residual",
                residual_enabled_at=datetime.utcnow(),
                latent_enabled_at=None
            )
            db.add(config)
            db.commit()
        
        # Attempt downgrade (in new session context)
        from main import validate_and_enforce_tier_progression
        with patch('config.settings.settings', mock_settings_tier1):
            validate_and_enforce_tier_progression()
        
        # Verify tier stays at Tier 2 (in new session)
        with db_manager.get_session() as db:
            config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
            assert config.highest_tier_enabled == "residual"
        
        # Verify settings were overridden
        assert mock_settings_tier1.enable_residual_analysis == True


class TestTier1PromptBuilder:
    """Test prompt building for Tier 1"""
    
    def test_core_prompt_structure(self, test_project_tier1):
        """Test that Core prompt excludes mechanism and ISO guidance"""
        component = test_project_tier1["component"]
        goal = test_project_tier1["goal"]
        
        prompt = FMEDAPromptBuilder.build_fmeda_prompt(
            component=component,
            failure_mode="Open circuit",
            failure_distribution=100.0,
            safety_goal=goal,
            safety_mechanisms=[],
            circuit_context="Test context",
            tier_level="core"
        )
        
        # Verify exclusions
        assert "SAFETY MECHANISMS AVAILABLE" not in prompt
        assert "ISO 26262 APPENDIX D COVERAGE GUIDANCE" not in prompt
        
        # Verify task description
        assert "Analyze how this specific failure mode affects the circuit." in prompt
        
        # Verify output format
        assert "failure_cause" in prompt
        assert "effect_of_failure" in prompt
        assert "safety_mechanism_analysis" not in prompt
        assert "latent_failure_cause" not in prompt


class TestTier1Processing:
    """Test FMEDA processing for Tier 1"""
    
    @pytest.mark.asyncio
    async def test_tier1_processing_no_mechanisms(self, test_project_tier1, mock_settings_tier1):
        """Test processing works without mechanisms in Tier 1"""
        project = test_project_tier1["project"]
        
        # Mock AI response (Tier 1 format)
        mock_response = {
            "failure_cause": "Thermal stress causes solder joint fatigue",
            "effect_of_failure": "Circuit path is interrupted, causing system malfunction"
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier1):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    results, errors = await processor.process_project(project.id)
        
        # Verify results
        assert len(results) == 1
        assert len(errors) == 0
        
        result = results[0]
        assert result.failure_cause == mock_response["failure_cause"]
        assert result.effect_of_failure == mock_response["effect_of_failure"]
        assert result.safety_mechanism_id is None
        assert result.failure_mode_coverage == "None"
        assert result.latent_failure_cause is None
        assert result.latent_safety_mechanism_id is None
        assert result.latent_coverage == "None"
    
    @pytest.mark.asyncio
    async def test_tier1_fit_calculation(self, test_project_tier1, mock_settings_tier1):
        """Test FIT calculation in Tier 1 (no coverage)"""
        project = test_project_tier1["project"]
        
        mock_response = {
            "failure_cause": "Test",
            "effect_of_failure": "Test"
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier1):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    results, _ = await processor.process_project(project.id)
        
        result = results[0]
        
        # Tier 1 calculation: residual_fit = FIT × distribution × (1 - 0%)
        # 10.0 FIT × 100% × (1 - 0) = 10.0
        assert result.residual_fit == pytest.approx(10.0, rel=1e-6)
        
        # Latent FIT should be 0 (no primary coverage)
        assert result.latent_fit == pytest.approx(0.0, rel=1e-6)


class TestTier1APIBehavior:
    """Test API endpoints for Tier 1"""
    
    def test_create_mechanism_in_tier1_warning(self, test_project_tier1, mock_settings_tier1):
        """Test that creating mechanism in Tier 1 succeeds but logs warning"""
        project_id = str(test_project_tier1["project"].id)
        
        with patch('config.settings.settings', mock_settings_tier1):
            with patch('api.routers.projects.settings', mock_settings_tier1):
                response = client.post(
                    f"/api/v1/projects/{project_id}/safety-mechanisms",
                    json={
                        "name": "Test Mechanism",
                        "description": "This won't be used in Tier 1"
                    }
                )
        
        # Should succeed
        assert response.status_code == 200
        # Mechanism created but not used (warning logged)
    
    def test_tier1_status_endpoint(self, mock_settings_tier1):
        """Test tier status endpoint returns Tier 1 info"""
        with patch('config.settings.settings', mock_settings_tier1):
            with patch('api.routers.system.settings', mock_settings_tier1):
                response = client.get("/api/v1/system/tier-status")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["current_tier"] == "core"
        assert data["tier_level"] == 1
        assert data["features"]["residual_analysis_enabled"] is False
        assert data["features"]["latent_analysis_enabled"] is False
    
    def test_tier1_ai_config_warnings(self, test_project_tier1, mock_settings_tier1):
        """Test that enabling Tier 2+ fields in Tier 1 returns warnings"""
        project_id = str(test_project_tier1["project"].id)
        
        with patch('config.settings.settings', mock_settings_tier1):
            with patch('api.routers.projects.settings', mock_settings_tier1):
                response = client.put(
                    f"/api/v1/projects/{project_id}/ai-config",
                    json={
                        "ai_enabled_fields": {
                            "failure_cause": True,
                            "effect_of_failure": True,
                            "safety_mechanism_analysis": True,  # Tier 2 field
                            "latent_failure_cause": True  # Tier 3 field
                        }
                    }
                )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have warnings about fields beyond tier
        assert len(data["warnings"]) > 0
        assert any("Tier 2" in w for w in data["warnings"])
        assert any("Tier 3" in w for w in data["warnings"])


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])