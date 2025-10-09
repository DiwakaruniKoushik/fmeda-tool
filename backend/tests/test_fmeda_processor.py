# backend/tests/test_fmeda_processor.py
# Update the TestResponseValidation class

"""
Tests for FMEDA processor service.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_fmeda_processor.py -v
"""

import pytest
import asyncio
from uuid import uuid4
from unittest.mock import Mock, AsyncMock, patch

from domain.services.fmeda_processor import FMEDAProcessor
from infrastructure.database.models import (
    Project, Component, SafetyGoal, SafetyMechanism
)
from domain.models.component import ComponentType

class TestFITCalculation:
    """Test FIT calculation logic"""
    
    def test_calculate_fit_no_coverage(self):
        """Test FIT calculation with no coverage"""
        processor = FMEDAProcessor(Mock())
        
        residual, latent = processor._calculate_fit_values(
            fit_rate=100.0,
            distribution=50.0,
            primary_coverage="None",
            latent_coverage="None"
        )
        
        assert residual == pytest.approx(50.0)
        assert latent == pytest.approx(0.0)

    def test_calculate_fit_high_primary_coverage(self):
        """Test FIT with high primary coverage"""
        processor = FMEDAProcessor(Mock())
        
        residual, latent = processor._calculate_fit_values(
            fit_rate=100.0,
            distribution=100.0,
            primary_coverage="High",  # 99%
            latent_coverage="None"
        )
        
        # Residual = 100 * 1.0 * (1 - 0.99) = 1.0
        # Latent = 100 * 1.0 * 0.99 * (1 - 0.0) = 99.0
        assert residual == pytest.approx(1.0, rel=1e-6)
        assert latent == pytest.approx(99.0, rel=1e-6)

    def test_calculate_fit_medium_coverages(self):
        """Test FIT with medium coverages"""
        processor = FMEDAProcessor(Mock())
        
        residual, latent = processor._calculate_fit_values(
            fit_rate=100.0,
            distribution=100.0,
            primary_coverage="Medium",  # 90%
            latent_coverage="Medium"    # 80%
        )
        
        # Residual = 100 * 1.0 * (1 - 0.90) = 10.0
        # Latent = 100 * 1.0 * 0.90 * (1 - 0.80) = 18.0
        assert residual == pytest.approx(10.0, rel=1e-6)
        assert latent == pytest.approx(18.0, rel=1e-6)
    
    def test_calculate_fit_partial_distribution(self):
        """Test FIT with partial distribution"""
        processor = FMEDAProcessor(Mock())
        
        residual, latent = processor._calculate_fit_values(
            fit_rate=100.0,
            distribution=25.0,
            primary_coverage="Low",
            latent_coverage="Low"
        )
        
        assert residual == pytest.approx(10.0)
        assert latent == pytest.approx(6.0)

class TestResponseValidation:
    """Test AI response validation"""
    
    def test_validate_valid_response(self):
        """Test validation passes for valid response"""
        processor = FMEDAProcessor(Mock())
        
        mechanisms = [
            SafetyMechanism(
                id=uuid4(),
                project_id=uuid4(),
                name=f"Mech {i}",
                description="Test"
            )
            for i in range(5)
        ]
        
        response = {
            "failure_cause": "Test cause",
            "effect_of_failure": "Test effect",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "High"}
                for m in mechanisms
            ],
            "latent_failure_cause": "Test latent",
            "latent_safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "Medium"}
                for m in mechanisms
            ]
        }
        
        # Should not raise - use Tier 3 (latent) for full validation
        processor._validate_ai_response(response, mechanisms, "latent")
    
    def test_validate_missing_field(self):
        """Test validation fails when field missing"""
        processor = FMEDAProcessor(Mock())
        mechanisms = []
        
        response = {
            "failure_cause": "Test",
            # Missing effect_of_failure
        }
        
        with pytest.raises(ValueError) as exc:
            processor._validate_ai_response(response, mechanisms, "core")
        
        assert "missing required field" in str(exc.value).lower()
    
    def test_validate_wrong_mechanism_count(self):
        """Test validation fails with wrong number of mechanisms"""
        processor = FMEDAProcessor(Mock())
        mechanisms = [Mock(id=uuid4()) for _ in range(5)]
        
        response = {
            "failure_cause": "Test",
            "effect_of_failure": "Test",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(uuid4()), "coverage": "High"}
                # Only 1 instead of 5
            ]
        }
        
        with pytest.raises(ValueError) as exc:
            processor._validate_ai_response(response, mechanisms, "residual")
        
        assert "Expected 5 mechanism analyses" in str(exc.value)
    
    def test_validate_invalid_coverage(self):
        """Test validation fails with invalid coverage level"""
        processor = FMEDAProcessor(Mock())
        
        mechanisms = [Mock(id=uuid4()) for _ in range(5)]
        
        response = {
            "failure_cause": "Test",
            "effect_of_failure": "Test",
            "safety_mechanism_analysis": [
                {"mechanism_id": str(m.id), "coverage": "Invalid"}
                for m in mechanisms
            ]
        }
        
        with pytest.raises(ValueError) as exc:
            processor._validate_ai_response(response, mechanisms, "residual")
        
        assert "Invalid coverage level" in str(exc.value)