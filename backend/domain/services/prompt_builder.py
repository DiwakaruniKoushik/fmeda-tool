"""
Builds prompts for LLM FMEDA analysis.
Constructs comprehensive prompts with circuit context and ISO 26262 guidance.
"""
from typing import List, Dict
from uuid import UUID
import logging

from infrastructure.database.models import Component, SafetyRequirement, SafetyMechanism
from config.iso_26262_tables import get_iso_tables_for_component, format_iso_tables_for_prompt

logger = logging.getLogger(__name__)


class FMEDAPromptBuilder:
    """Builds comprehensive prompts for FMEDA analysis"""
    
    @staticmethod
    def build_circuit_context(
        component: Component,
        all_components: List[Component],
        node_dependencies: Dict[str, Dict[str, int]]
    ) -> str:
        """
        Build circuit context showing connected components.
        Provides the AI with information about the component's role in the circuit.
        
        Args:
            component: The component being analyzed
            all_components: List of all components in the project
            node_dependencies: Dict mapping nodes to connected components
            
        Returns:
            Formatted circuit context string
        """
        context_lines = [
            f"{component.name} is a {component.type.value}",
        ]
        
        # Add subtype if available
        if component.subtype:
            context_lines[0] += f" ({component.subtype})"
        
        # Add subcircuit description if applicable
        if component.subcircuit and component.subcircuit_description:
            context_lines.append(f"Subcircuit purpose: {component.subcircuit_description}")
        
        context_lines.append(f"Connected to nodes: {', '.join(component.nodes)}")
        context_lines.append("")
        
        # Build connection information for each node
        for node in component.nodes:
            if node in node_dependencies:
                connected_comps = []
                
                for comp_name in node_dependencies[node].keys():
                    if comp_name != component.name:
                        # Find the component object
                        comp = next((c for c in all_components if c.name == comp_name), None)
                        if comp:
                            if comp.subcircuit:
                                # Include subcircuit description
                                desc = comp.subcircuit_description or "no description"
                                connected_comps.append(f"{comp.name} (subcircuit: {desc})")
                            else:
                                # Regular component
                                comp_desc = f"{comp.name} ({comp.type.value}"
                                if comp.subtype:
                                    comp_desc += f", {comp.subtype}"
                                comp_desc += ")"
                                connected_comps.append(comp_desc)
                
                if connected_comps:
                    context_lines.append(f"Node {node} connects to:")
                    for conn in connected_comps:
                        context_lines.append(f"  - {conn}")
        
        return "\n".join(context_lines)
    
    @staticmethod
    def build_fmeda_prompt(
        component: Component,
        failure_mode: str,
        failure_distribution: float,
        safety_requirement: SafetyRequirement,
        safety_mechanisms: List[SafetyMechanism],
        circuit_context: str
    ) -> str:
        """
        Build complete FMEDA analysis prompt for AI reasoning.
        
        Args:
            component: Component being analyzed
            failure_mode: Specific failure mode (e.g., "Open circuit")
            failure_distribution: Percentage of this failure mode
            safety_requirement: Safety requirement to evaluate against
            safety_mechanisms: List of 1-5 safety mechanisms
            circuit_context: Pre-built circuit context string
            
        Returns:
            Complete prompt string for LLM
        """
        # Validate we have 1-5 mechanisms
        if not (1 <= len(safety_mechanisms) <= 5):
            raise ValueError(
                f"Expected 1-5 safety mechanisms, got {len(safety_mechanisms)}"
            )
        
        # Get ISO 26262 tables relevant to this component type
        iso_tables = get_iso_tables_for_component(component.type)
        iso_guidance = format_iso_tables_for_prompt(iso_tables)
        
        # Format safety mechanisms with UUIDs for AI to reference
        mechanisms_text = []
        for i, mech in enumerate(safety_mechanisms, 1):
            mechanisms_text.append(
                f"  {i}. ID: {mech.id}\n"
                f"     Name: {mech.name}\n"
                f"     Description: {mech.description}"
            )

        # Build mechanism analysis template dynamically
        mechanism_analysis_template = "[\n"
        for i, mech in enumerate(safety_mechanisms):
            mechanism_analysis_template += f'    {{"mechanism_id": "{mech.id}", "coverage": "High|Medium|Low|None"}}'
            if i < len(safety_mechanisms) - 1:
                mechanism_analysis_template += ","
            mechanism_analysis_template += "\n"
        mechanism_analysis_template += "  ]"

        # Build the complete prompt
        prompt = f"""You are an ISO 26262 functional safety expert analyzing electronic components for FMEDA (Failure Mode Effects and Diagnostic Analysis).

COMPONENT INFORMATION:
- Name: {component.name}
- Type: {component.type.value}
- Subtype: {component.subtype or 'Not specified'}
- Base Failure Rate: {component.fit_rate} FIT
- Failure Mode: {failure_mode}
- Failure Mode Distribution: {failure_distribution}%

CIRCUIT CONTEXT:
{circuit_context}

SAFETY REQUIREMENT TO EVALUATE:
{safety_requirement.name}
{safety_requirement.description}

SAFETY MECHANISMS AVAILABLE (you must evaluate all {len(safety_mechanisms)}):
{chr(10).join(mechanisms_text)}

ISO 26262 APPENDIX D COVERAGE GUIDANCE:
{iso_guidance}

TASK:
Analyze how this specific failure mode affects the circuit and evaluate which safety mechanisms can detect it.

IMPORTANT ANALYSIS GUIDELINES:
1. Be CONSERVATIVE in coverage assessments - only assign High when detection is comprehensive and certain
2. Consider the circuit context when evaluating failure effects
3. Evaluate EACH mechanism independently for both primary and latent coverage
4. Use ISO 26262 guidance to inform typical coverage levels
5. Primary coverage: Can the mechanism detect this failure directly?
6. Latent coverage: If primary mechanism fails, can this mechanism provide backup detection?

COVERAGE DEFINITIONS:
- None (0%): No detection capability
- Low (60%): Basic detection, significant gaps
- Medium (90% primary, 80% latent): Good detection with some gaps
- High (99% primary, 90% latent): Comprehensive detection, minimal gaps

OUTPUT FORMAT:
You MUST respond with ONLY valid JSON. Do not include any markdown code blocks or any text outside the JSON structure.

For each mechanism, you must choose EXACTLY ONE coverage level: "None", "Low", "Medium", or "High"
DO NOT use pipe symbols (|) or include multiple options. Pick the single most appropriate level.

{{
  "failure_cause": "Single concise sentence explaining the root cause of this failure mode",
  "effect_of_failure": "Detailed description of how this failure affects the circuit operation and why it matters for safety. Include specific electrical/functional impacts.",
  "safety_mechanism_analysis": {mechanism_analysis_template},
  "latent_failure_cause": "Explain why this could become a latent fault if the primary detection mechanism fails",
  "latent_safety_mechanism_analysis": {mechanism_analysis_template}
}}

CRITICAL: Your response must be ONLY the JSON object above. No explanations, no markdown, no code blocks.
"""

        return prompt 

#     @staticmethod
#     def build_fmeda_prompt(
#         component: Component,
#         failure_mode: str,
#         failure_distribution: float,
#         safety_requirement: SafetyRequirement,
#         safety_mechanisms: List[SafetyMechanism],
#         circuit_context: str
#     ) -> str:
#         """
#         Build complete FMEDA analysis prompt for AI reasoning.
        
#         Args:
#             component: Component being analyzed
#             failure_mode: Specific failure mode (e.g., "Open circuit")
#             failure_distribution: Percentage of this failure mode
#             safety_requirement: Safety requirement to evaluate against
#             safety_mechanisms: List of 1-5 safety mechanisms
#             circuit_context: Pre-built circuit context string
            
#         Returns:
#             Complete prompt string for LLM
#         """
#         # Validate we have 1-5 mechanisms
#         if not (1 <= len(safety_mechanisms) <= 5):
#             raise ValueError(
#                 f"Expected 1-5 safety mechanisms, got {len(safety_mechanisms)}"
#             )
        
#         # Get ISO 26262 tables relevant to this component type
#         iso_tables = get_iso_tables_for_component(component.type)
#         iso_guidance = format_iso_tables_for_prompt(iso_tables)
        
#         # Format safety mechanisms with UUIDs for AI to reference
#         mechanisms_text = []
#         for i, mech in enumerate(safety_mechanisms, 1):
#             mechanisms_text.append(
#                 f"  {i}. ID: {mech.id}\n"
#                 f"     Name: {mech.name}\n"
#                 f"     Description: {mech.description}"
#             )

#         # Build mechanism analysis template dynamically
#         mechanism_analysis_template = "[\n"
#         for i, mech in enumerate(safety_mechanisms):
#             mechanism_analysis_template += f'    {{"mechanism_id": "{mech.id}", "coverage": "High|Medium|Low|None"}}'
#             if i < len(safety_mechanisms) - 1:
#                 mechanism_analysis_template += ","
#             mechanism_analysis_template += "\n"
#         mechanism_analysis_template += "  ]"

#         # Build the complete prompt
#         prompt = f"""You are an ISO 26262 functional safety expert analyzing electronic components for FMEDA (Failure Mode Effects and Diagnostic Analysis).

# COMPONENT INFORMATION:
# - Name: {component.name}
# - Type: {component.type.value}
# - Subtype: {component.subtype or 'Not specified'}
# - Base Failure Rate: {component.fit_rate} FIT
# - Failure Mode: {failure_mode}
# - Failure Mode Distribution: {failure_distribution}%

# CIRCUIT CONTEXT:
# {circuit_context}

# SAFETY REQUIREMENT TO EVALUATE:
# {safety_requirement.name}
# {safety_requirement.description}

# SAFETY MECHANISMS AVAILABLE (you must evaluate all {len(safety_mechanisms)}):
# {chr(10).join(mechanisms_text)}

# ISO 26262 APPENDIX D COVERAGE GUIDANCE:
# {iso_guidance}

# TASK:
# Analyze how this specific failure mode affects the circuit and evaluate which safety mechanisms can detect it.

# IMPORTANT ANALYSIS GUIDELINES:
# 1. Be CONSERVATIVE in coverage assessments - only assign High when detection is comprehensive and certain
# 2. Consider the circuit context when evaluating failure effects
# 3. Evaluate EACH mechanism independently for both primary and latent coverage
# 4. Use ISO 26262 guidance to inform typical coverage levels
# 5. Primary coverage: Can the mechanism detect this failure directly?
# 6. Latent coverage: If primary mechanism fails, can this mechanism provide backup detection?

# COVERAGE DEFINITIONS:
# - None (0%): No detection capability
# - Low (60%): Basic detection, significant gaps
# - Medium (90% primary, 80% latent): Good detection with some gaps
# - High (99% primary, 90% latent): Comprehensive detection, minimal gaps

# OUTPUT FORMAT:
# You MUST respond with ONLY valid JSON. Do not include any markdown code blocks or any text outside the JSON structure.

# For each mechanism, you must choose EXACTLY ONE coverage level: "None", "Low", "Medium", or "High"
# DO NOT use pipe symbols (|) or include multiple options. Pick the single most appropriate level.

# {{
#   "failure_cause": "Single concise sentence explaining the root cause of this failure mode",
#   "effect_of_failure": "Detailed description of how this failure affects the circuit operation and why it matters for safety. Include specific electrical/functional impacts.",
#   "violates_safety_goal": true,
#   "safety_mechanism_analysis": {mechanism_analysis_template},
#   "latent_fault_possible": true,
#   "latent_failure_cause": "Explain why this could become a latent fault if the primary detection mechanism fails",
#   "latent_safety_mechanism_analysis": {mechanism_analysis_template}
# }}

# CRITICAL: Your response must be ONLY the JSON object above. No explanations, no markdown, no code blocks.
# """

#         return prompt 