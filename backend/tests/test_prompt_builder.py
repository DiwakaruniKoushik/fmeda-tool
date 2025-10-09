"""
Tests for FMEDA prompt builder.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_prompt_builder.py -v
"""
import pytest
from uuid import uuid4

from domain.services.prompt_builder import FMEDAPromptBuilder
from infrastructure.database.models import Component, SafetyGoal, SafetyMechanism
from domain.models.component import ComponentType


class TestCircuitContext:
    """Test circuit context building"""
    
    def test_basic_component_context(self):
        """Test context for component with no connections"""
        component = Component(
            id=uuid4(),
            project_id=uuid4(),
            name="R1",
            type=ComponentType.RESISTOR,
            subtype="fixed_low_dissipation_film",
            nodes=["node1", "node2"],
            fit_rate=10.0,
            failure_modes={"Open": 100.0}
        )
        
        context = FMEDAPromptBuilder.build_circuit_context(
            component, [component], {}
        )
        
        assert "R1" in context
        assert "resistor" in context
        assert "fixed_low_dissipation_film" in context
        assert "node1" in context
        assert "node2" in context
    
    def test_connected_components_context(self):
        """Test context showing connected components"""
        r1 = Component(
            id=uuid4(),
            project_id=uuid4(),
            name="R1",
            type=ComponentType.RESISTOR,
            nodes=["n1", "n2"],
            fit_rate=10.0
        )
        
        c1 = Component(
            id=uuid4(),
            project_id=uuid4(),
            name="C1",
            type=ComponentType.CAPACITOR,
            nodes=["n2", "n3"],
            fit_rate=5.0
        )
        
        node_deps = {
            "n1": {"R1": 1},
            "n2": {"R1": 1, "C1": 1},
            "n3": {"C1": 1}
        }
        
        context = FMEDAPromptBuilder.build_circuit_context(
            r1, [r1, c1], node_deps
        )
        
        assert "C1" in context
        assert "capacitor" in context
        assert "Node n2 connects to:" in context
    
    def test_subcircuit_context(self):
        """Test context for subcircuit components"""
        subcircuit = Component(
            id=uuid4(),
            project_id=uuid4(),
            name="X1",
            type=ComponentType.SUBCIRCUIT,
            subcircuit="X1",
            subcircuit_description="Motor driver circuit",
            nodes=["vin", "vout", "gnd"],
            fit_rate=50.0
        )
        
        context = FMEDAPromptBuilder.build_circuit_context(
            subcircuit, [subcircuit], {}
        )
        
        assert "Motor driver circuit" in context
        assert "Subcircuit purpose" in context


# backend/tests/test_prompt_builder.py
# Update the TestFMEDAPrompt class

class TestFMEDAPrompt:
    """Test complete FMEDA prompt building"""
    
    def test_prompt_structure(self):
        """Test that prompt has all required sections"""
        component = Component(
            id=uuid4(),
            project_id=uuid4(),
            name="R1",
            type=ComponentType.RESISTOR,
            subtype="fixed_low_dissipation_film",
            nodes=["n1", "n2"],
            fit_rate=10.0,
            failure_modes={"Open": 100.0}
        )
        
        goal = SafetyGoal(
            id=uuid4(),
            project_id=uuid4(),
            name="SG1",
            description="No unintended acceleration"
        )
        
        mechanisms = [
            SafetyMechanism(
                id=uuid4(),
                project_id=uuid4(),
                name=f"Mechanism {i}",
                description=f"Description {i}"
            )
            for i in range(5)
        ]
        
        circuit_context = "R1 is a resistor\nConnected to nodes: n1, n2"
        
        # Test Tier 3 (latent) prompt - most complete
        prompt = FMEDAPromptBuilder.build_fmeda_prompt(
            component=component,
            failure_mode="Open circuit",
            failure_distribution=100.0,
            safety_goal=goal,
            safety_mechanisms=mechanisms,
            circuit_context=circuit_context,
            tier_level="latent"  # NEW: Add tier level
        )
        
        # Check for all required sections
        assert "COMPONENT INFORMATION:" in prompt
        assert "R1" in prompt
        assert "10.0 FIT" in prompt
        assert "Open circuit" in prompt
        
        assert "CIRCUIT CONTEXT:" in prompt
        assert circuit_context in prompt
        
        assert "SAFETY GOAL TO EVALUATE:" in prompt
        assert "SG1" in prompt
        assert "No unintended acceleration" in prompt
        
        assert "SAFETY MECHANISMS AVAILABLE" in prompt
        for mech in mechanisms:
            assert str(mech.id) in prompt
        
        assert "ISO 26262 APPENDIX D COVERAGE GUIDANCE:" in prompt
        assert "Electrical Elements" in prompt
        
        assert "OUTPUT FORMAT:" in prompt
        assert "failure_cause" in prompt
        assert "effect_of_failure" in prompt
        assert "safety_mechanism_analysis" in prompt
        assert "latent_safety_mechanism_analysis" in prompt
    
    def test_prompt_includes_all_mechanisms(self):
        """Test that prompt includes all 5 mechanism IDs"""
        component = Component(
            id=uuid4(),
            project_id=uuid4(),
            name="C1",
            type=ComponentType.CAPACITOR,
            nodes=["n1", "n2"],
            fit_rate=5.0
        )
        
        goal = SafetyGoal(
            id=uuid4(),
            project_id=uuid4(),
            name="SG1",
            description="Test goal"
        )
        
        mech_ids = [uuid4() for _ in range(5)]
        mechanisms = [
            SafetyMechanism(
                id=mech_id,
                project_id=uuid4(),
                name=f"Mechanism {i}",
                description=f"Desc {i}"
            )
            for i, mech_id in enumerate(mech_ids)
        ]
        
        prompt = FMEDAPromptBuilder.build_fmeda_prompt(
            component=component,
            failure_mode="Short circuit",
            failure_distribution=50.0,
            safety_goal=goal,
            safety_mechanisms=mechanisms,
            circuit_context="Test context",
            tier_level="latent"  # NEW: Add tier level
        )
        
        # All mechanism IDs should appear in the prompt
        for mech_id in mech_ids:
            assert str(mech_id) in prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])