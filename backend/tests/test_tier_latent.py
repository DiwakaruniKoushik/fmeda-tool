# backend/tests/test_tier_latent.py
"""
Tests for Tier 3 (Latent Analysis) functionality.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_tier_latent.py -v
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


class TestTier3Startup:
    """Test startup validation for Tier 3"""
    
    def test_upgrade_tier2_to_tier3(self, mock_settings_tier3):
        """Test upgrading from Tier 2 to Tier 3"""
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
        
        # Upgrade to Tier 3 (in new session context)
        from main import validate_and_enforce_tier_progression
        with patch('config.settings.settings', mock_settings_tier3):
            validate_and_enforce_tier_progression()
        
        # Verify upgrade (in new session)
        with db_manager.get_session() as db:
            config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
            assert config.highest_tier_enabled == "latent"
            assert config.residual_enabled_at is not None
            assert config.latent_enabled_at is not None
    
    def test_cannot_skip_to_tier3(self):
        """Test that enabling Tier 3 without Tier 2 fails at startup"""
        from config.settings import Settings
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError) as exc:
            # Try to create settings with latent but not residual
            Settings(
                enable_residual_analysis=False,
                enable_latent_analysis=True
            )
        
        assert "requires ENABLE_RESIDUAL_ANALYSIS" in str(exc.value)


class TestTier3PromptBuilder:
    """Test prompt building for Tier 3"""
    
    def test_latent_prompt_structure(self, test_project_tier3):
        """Test that Latent prompt includes full analysis"""
        component = test_project_tier3["component"]
        goal = test_project_tier3["goal"]
        mechanisms = test_project_tier3["mechanisms"]
        
        prompt = FMEDAPromptBuilder.build_fmeda_prompt(
            component=component,
            failure_mode="Open circuit",
            failure_distribution=100.0,
            safety_goal=goal,
            safety_mechanisms=mechanisms,
            circuit_context="Test context",
            tier_level="latent"
        )
        
        # Verify all sections present
        assert "SAFETY MECHANISMS AVAILABLE" in prompt
        assert "ISO 26262 APPENDIX D COVERAGE GUIDANCE" in prompt
        
        # Verify task includes both primary and latent
        assert "both primary and latent coverage" in prompt
        
        # Verify output format
        assert "failure_cause" in prompt
        assert "effect_of_failure" in prompt
        assert "safety_mechanism_analysis" in prompt
        assert "latent_failure_cause" in prompt
        assert "latent_safety_mechanism_analysis" in prompt


class TestTier3Processing:
    """Test FMEDA processing for Tier 3"""
    
    @pytest.mark.asyncio
    async def test_tier3_full_processing(self, test_project_tier3, mock_settings_tier3):
        """Test complete processing with latent analysis"""
        project = test_project_tier3["project"]
        mechanisms = test_project_tier3["mechanisms"]
        
        # Mock AI response (Tier 3 format - full)
        mock_response = {
            "failure_cause": "Thermal stress causes solder joint fatigue",
            "effect_of_failure": "Circuit path is interrupted",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "High"},
                {"mechanism_id": str(mechanisms[1].id), "coverage": "Medium"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "Low"},
                {"mechanism_id": str(mechanisms[3].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[4].id), "coverage": "None"}
            ],
            "latent_failure_cause": "If voltage monitoring fails, fault goes undetected",
            "latent_safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "Medium"},
                {"mechanism_id": str(mechanisms[1].id), "coverage": "Low"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[3].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[4].id), "coverage": "None"}
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier3):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    results, errors = await processor.process_project(project.id)
        
        # Verify results
        assert len(results) == 1
        assert len(errors) == 0
        
        result = results[0]
        assert result.safety_mechanism_id == mechanisms[0].id  # Best primary (High)
        assert result.failure_mode_coverage == "High"
        assert result.latent_failure_cause is not None
        assert result.latent_safety_mechanism_id == mechanisms[0].id  # Best latent (Medium)
        assert result.latent_coverage == "Medium"
    
    @pytest.mark.asyncio
    async def test_tier3_fit_calculation_complete(self, test_project_tier3, mock_settings_tier3):
        """Test complete FIT calculation in Tier 3"""
        project = test_project_tier3["project"]
        mechanisms = test_project_tier3["mechanisms"]
        
        mock_response = {
            "failure_cause": "Test",
            "effect_of_failure": "Test",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "High"},  # 99%
                {"mechanism_id": str(mechanisms[1].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[3].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[4].id), "coverage": "None"}
            ],
            "latent_failure_cause": "Test",
            "latent_safety_mechanism_analysis": [
                {"mechanism_id": str(mechanisms[0].id), "coverage": "Medium"},  # 80%
                {"mechanism_id": str(mechanisms[1].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[2].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[3].id), "coverage": "None"},
                {"mechanism_id": str(mechanisms[4].id), "coverage": "None"}
            ]
        }
        
        with patch('domain.services.fmeda_processor.get_llm_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_json = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_client
            
            with patch('domain.services.fmeda_processor.settings', mock_settings_tier3):
                with db_manager.get_session() as db:
                    processor = FMEDAProcessor(db)
                    results, _ = await processor.process_project(project.id)
        
        result = results[0]
        
        # Residual FIT: 10.0 × 1.0 × (1 - 0.99) = 0.1
        assert result.residual_fit == pytest.approx(0.1, rel=1e-6)
        
        # Latent FIT: 10.0 × 1.0 × 0.99 × (1 - 0.80) = 1.98
        assert result.latent_fit == pytest.approx(1.98, rel=1e-6)


class TestTier3APIBehavior:
    """Test API endpoints for Tier 3"""
    
    def test_tier3_status_endpoint(self, mock_settings_tier3):
        """Test tier status endpoint returns Tier 3 info"""
        with patch('config.settings.settings', mock_settings_tier3):
            with patch('api.routers.system.settings', mock_settings_tier3):
                response = client.get("/api/v1/system/tier-status")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["current_tier"] == "latent"
        assert data["tier_level"] == 3
        assert data["features"]["residual_analysis_enabled"] is True
        assert data["features"]["latent_analysis_enabled"] is True
    
    def test_tier3_ai_config_no_warnings(self, test_project_tier3, mock_settings_tier3):
        """Test that all fields can be enabled in Tier 3 without warnings"""
        project_id = str(test_project_tier3["project"].id)
        
        with patch('config.settings.settings', mock_settings_tier3):
            with patch('api.routers.projects.settings', mock_settings_tier3):
                response = client.put(
                    f"/api/v1/projects/{project_id}/ai-config",
                    json={
                        "ai_enabled_fields": {
                            "failure_cause": True,
                            "effect_of_failure": True,
                            "safety_mechanism_analysis": True,
                            "latent_failure_cause": True,
                            "latent_safety_mechanism_analysis": True
                        }
                    }
                )
        
        assert response.status_code == 200
        data = response.json()
        
        # No warnings in Tier 3
        assert len(data["warnings"]) == 0


class TestTierProgression:
    """Test tier progression scenarios"""
    
    def test_complete_progression_tier1_to_tier3(self):
        """Test complete progression from Tier 1 through Tier 3"""
        # Start fresh at Tier 1
        with db_manager.get_session() as db:
            # Delete and recreate config at Tier 1
            db.query(SystemConfig).delete()
            db.commit()
            
            config = SystemConfig(
                id=1,
                highest_tier_enabled="core",
                residual_enabled_at=None,
                latent_enabled_at=None
            )
            db.add(config)
            db.commit()
        
        # Upgrade to Tier 2
        from main import validate_and_enforce_tier_progression
        from unittest.mock import Mock
        
        tier2_settings = Mock()
        tier2_settings.enable_residual_analysis = True
        tier2_settings.enable_latent_analysis = False
        tier2_settings.get_current_tier.return_value = "residual"
        tier2_settings.get_tier_level.return_value = 2
        
        with patch('config.settings.settings', tier2_settings):
            validate_and_enforce_tier_progression()
        
        with db_manager.get_session() as db:
            config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
            assert config.highest_tier_enabled == "residual"
            residual_time = config.residual_enabled_at
        
        # Upgrade to Tier 3
        tier3_settings = Mock()
        tier3_settings.enable_residual_analysis = True
        tier3_settings.enable_latent_analysis = True
        tier3_settings.get_current_tier.return_value = "latent"
        tier3_settings.get_tier_level.return_value = 3
        
        with patch('config.settings.settings', tier3_settings):
            validate_and_enforce_tier_progression()
        
        with db_manager.get_session() as db:
            config = db.query(SystemConfig).filter(SystemConfig.id == 1).first()
            assert config.highest_tier_enabled == "latent"
            assert config.residual_enabled_at == residual_time  # Unchanged
            assert config.latent_enabled_at is not None

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])