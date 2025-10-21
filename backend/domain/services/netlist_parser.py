# backend/domain/services/netlist_parser.py

"""
Netlist Parser Service

Parses LTSpice .net files to extract components and circuit topology.
Uses Spicelib library for SPICE parsing.

UPDATED: No longer uses DEFAULT_SUBTYPES (removed in refactoring).
Sets simple default subtype "standard" - proper subtype assigned during configuration.
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import logging
from dataclasses import dataclass, field
import tempfile
import spicelib as sl

from domain.models.component import ComponentType  # Only ComponentType, no DEFAULT_SUBTYPES!

logger = logging.getLogger(__name__)


@dataclass
class ParsedComponent:
    """Represents a component parsed from the netlist"""
    name: str
    type: str  # Raw type from netlist (resistor, capacitor, etc.)
    component_type: Optional[ComponentType] = None
    nodes: List[str] = field(default_factory=list)
    value: Optional[float] = None  # Component value (resistance, capacitance, etc.)
    unit: Optional[str] = None  # Unit (Ohms, Farads, etc.)
    model: Optional[str] = None  # For subcircuits
    is_subcircuit: bool = False
    is_unknown: bool = False
    needs_attention: bool = False
    needs_attention_reasons: List[str] = field(default_factory=list)
    subtype: Optional[str] = None  # Simple string, no enum
    description: Optional[str] = None


@dataclass
class ParsedNetlist:
    """Complete parsed netlist data"""
    components: Dict[str, ParsedComponent]
    node_component_dependency: Dict[str, Dict[str, int]]
    parse_warnings: List[str]
    total_components: int
    components_needing_attention: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "components": {
                name: {
                    "name": comp.name,
                    "type": comp.type,
                    "nodes": comp.nodes,
                    "value": comp.value,
                    "unit": comp.unit,
                    "model": comp.model,
                    "is_subcircuit": comp.is_subcircuit,
                    "is_unknown": comp.is_unknown,
                    "needs_attention": comp.needs_attention,
                    "needs_attention_reasons": comp.needs_attention_reasons,
                    "subtype": comp.subtype,
                    "description": comp.description
                }
                for name, comp in self.components.items()
            },
            "node_component_dependency": self.node_component_dependency,
            "statistics": {
                "total_components": self.total_components,
                "components_needing_attention": self.components_needing_attention,
                "subcircuits": sum(1 for c in self.components.values() if c.is_subcircuit),
                "unknown_types": sum(1 for c in self.components.values() if c.is_unknown),
            },
            "parse_warnings": self.parse_warnings
        }


class NetlistParser:
    """
    Parser for LTSpice .net files using Spicelib.
    Extracts components, their types, values, and node connections.
    """
    
    # SPICE component type mapping based on first character
    SPICE_ELEMENT_TYPES = {
        "R": "resistor",
        "C": "capacitor",
        "L": "inductor",
        "K": "coupled_inductor",
        "S": "switch",
        "V": "voltage_source",
        "I": "current_source",
        "G": "linear_voltage_controlled_current_source",
        "E": "linear_voltage_controlled_voltage_source",
        "F": "linear_current_controlled_current_source",
        "H": "linear_current_controlled_voltage_source",
        "B": "non_linear_dependent_source",
        "T": "lossless_transmission_line",
        "O": "lossy_transmission_line",
        "U": "uniform_distributed_rc_line_lossy",
        "D": "junction_diode",
        "Q": "bipolar_junction_transistor",
        "J": "junction_field_effect_transistor",
        "M": "mosfet",
        "Z": "mesfet",
        "X": "subcircuit",
    }
    
    # Mapping of SPICE types to our ComponentType enum
    COMPONENT_TYPE_MAPPING = {
        "resistor": ComponentType.RESISTOR,
        "capacitor": ComponentType.CAPACITOR,
        "inductor": ComponentType.INDUCTOR,
        "coupled_inductor": ComponentType.COUPLED_INDUCTOR,
        "switch": ComponentType.SWITCH,
        "voltage_source": ComponentType.VOLTAGE_SOURCE,
        "current_source": ComponentType.CURRENT_SOURCE,
        "linear_voltage_controlled_current_source": ComponentType.LINEAR_VCCS,
        "linear_voltage_controlled_voltage_source": ComponentType.LINEAR_VCVS,
        "linear_current_controlled_current_source": ComponentType.LINEAR_CCCS,
        "linear_current_controlled_voltage_source": ComponentType.LINEAR_CCVS,
        "non_linear_dependent_source": ComponentType.NON_LINEAR_DEPENDENT,
        "lossless_transmission_line": ComponentType.LOSSLESS_TRANSMISSION,
        "lossy_transmission_line": ComponentType.LOSSY_TRANSMISSION,
        "uniform_distributed_rc_line_lossy": ComponentType.UNIFORM_RC_LINE,
        "junction_diode": ComponentType.JUNCTION_DIODE,
        "bipolar_junction_transistor": ComponentType.BJT,
        "junction_field_effect_transistor": ComponentType.JFET,
        "mosfet": ComponentType.MOSFET,
        "mesfet": ComponentType.MESFET,
        "subcircuit": ComponentType.SUBCIRCUIT,
    }
    
    # Unit mapping for common component types
    UNIT_MAPPING = {
        "resistor": "Ω",
        "capacitor": "F",
        "inductor": "H",
        "voltage_source": "V",
        "current_source": "A",
    }
    
    def parse_file(self, file_content: str, filename: str = "netlist.net") -> ParsedNetlist:
        """
        Parse a netlist file content using Spicelib
        
        Args:
            file_content: The content of the .net file
            filename: Original filename for logging
            
        Returns:
            ParsedNetlist object with all extracted information
        """
        logger.info(f"Starting to parse netlist: {filename}")
        
        # Expand component arrays first
        expanded_content = self._expand_component_arrays(file_content)
        
        # Write to temporary file for Spicelib to read
        with tempfile.NamedTemporaryFile(mode='w', suffix='.net', delete=False) as temp_file:
            temp_file.write(expanded_content)
            temp_path = temp_file.name
        
        try:
            # Parse with Spicelib
            netlist = sl.SpiceEditor(temp_path)
            
            # Get all components using Spicelib
            component_names = netlist.get_components()
            
            # Build component dictionary
            components = {}
            for comp_name in component_names:
                # Get component type from first character
                first_char = comp_name[0].upper()
                spice_type = self.SPICE_ELEMENT_TYPES.get(first_char, "unknown")
                
                # Get nodes for this component
                component_nodes = netlist.get_component_nodes(comp_name)
                # Convert to list if it's a set or tuple
                nodes_list = list(component_nodes) if isinstance(component_nodes, (set, tuple)) else component_nodes
                
                is_subcircuit = (first_char == 'X')
                
                # Extract component value using Spicelib
                value, unit, model = self._extract_component_value(
                    netlist, comp_name, spice_type, is_subcircuit
                )
                
                # Create ParsedComponent with name, type, nodes, and value
                parsed_comp = ParsedComponent(
                    name=comp_name,
                    type=spice_type,
                    nodes=nodes_list,
                    value=value,
                    unit=unit,
                    model=model,
                    is_subcircuit=(first_char == 'X'),
                    is_unknown=(spice_type == "unknown"),
                    subtype=None,  # Will be set below
                    description=None
                )
                
                # Map to our domain ComponentType if possible
                if spice_type in self.COMPONENT_TYPE_MAPPING:
                    parsed_comp.component_type = self.COMPONENT_TYPE_MAPPING[spice_type]
                    
                    # ================================================================
                    # UPDATED: Do NOT set subtype here!
                    # ================================================================
                    # Subtype will be assigned during bulk_create based on:
                    # - Project's reliability standard
                    # - Settings default subtypes (user-configurable)
                    # 
                    # Netlist parser should NOT make assumptions about subtypes!
                    
                    # Leave subtype as None - will be set by bulk_create
                    parsed_comp.subtype = None
                    logger.debug(f"Component {comp_name} subtype will be set during bulk_create")
                
                components[comp_name] = parsed_comp
                
                logger.debug(f"Extracted component {comp_name}: type={spice_type}, "
                           f"value={value} {unit}, subtype={parsed_comp.subtype}, nodes={nodes_list}")
            
            # Build node-component dependency dictionary
            node_dependencies = self._build_node_dependencies_spicelib(netlist)
            
            # Validate components and mark those needing attention
            self._validate_components(components)
            
            # Calculate statistics
            total_components = len(components)
            components_needing_attention = sum(
                1 for c in components.values() if c.needs_attention
            )
            
            # Generate any warnings
            warnings = self._generate_warnings(components)
            
            logger.info(f"Parsing complete. Found {total_components} components, "
                       f"{components_needing_attention} need attention")
            
            return ParsedNetlist(
                components=components,
                node_component_dependency=node_dependencies,
                parse_warnings=warnings,
                total_components=total_components,
                components_needing_attention=components_needing_attention
            )
            
        finally:
            # Clean up temporary file
            Path(temp_path).unlink(missing_ok=True)
    
    def _extract_component_value(
        self, 
        netlist: sl.SpiceEditor, 
        component_name: str, 
        spice_type: str, 
        is_subcircuit: bool = False) -> Tuple[Optional[float], Optional[str], Optional[str]]:
        """
        Extract component value or model name.
        For subcircuits: get model name as string
        For regular components: get numerical value + unit
        """
        try:
            if is_subcircuit:
                # For subcircuits, get model name
                model = netlist.get_component_value(component_name)
                if model and isinstance(model, str):
                    logger.debug(f"Extracted model for {component_name}: {model}")
                    return None, None, model
                else:
                    return None, None, None
            else:
                # For regular components, get numerical value
                value = netlist.get_component_floatvalue(component_name)
                if value is not None and value > 0:
                    unit = self.UNIT_MAPPING.get(spice_type, "")
                    logger.debug(f"Extracted value for {component_name}: {value} {unit}")
                    return value, unit, None
                else:
                    return None, None, None
        except Exception as e:
            logger.warning(f"Could not extract value/model for {component_name}: {e}")
            return None, None, None
    
    def _expand_component_arrays(self, content: str) -> str:
        """
        Pre-process netlist to expand component arrays (x<n> notation).
        Example: C1 node1 node2 10u x4 → C1_1, C1_2, C1_3, C1_4
        
        Args:
            content: Raw netlist content
            
        Returns:
            Expanded netlist content as string
        """
        lines = content.split('\n')
        expanded_lines = []
        
        for line in lines:
            # Skip comments and directives
            if line.strip().startswith('*') or line.strip().startswith('.'):
                expanded_lines.append(line)
                continue
            
            # Check for component array notation: x<number>
            match = re.search(r'\s+x(\d+)(?:\s|$)', line, re.IGNORECASE)
            
            if match:
                count = int(match.group(1))
                base_line = line[:match.start()].strip()
                
                # Extract component name from line
                parts = base_line.split()
                if len(parts) < 1:
                    expanded_lines.append(line)
                    continue
                
                component_name = parts[0]
                
                # Generate expanded components
                for i in range(1, count + 1):
                    new_name = f"{component_name}_{i}"
                    expanded_line = base_line.replace(component_name, new_name, 1)
                    expanded_lines.append(expanded_line)
                    
                logger.info(f"Expanded {component_name} x{count} → {component_name}_1 through {component_name}_{count}")
            else:
                expanded_lines.append(line)
        
        return '\n'.join(expanded_lines)
    
    def _build_node_dependencies_spicelib(
        self,
        netlist: sl.SpiceEditor
    ) -> Dict[str, Dict[str, int]]:
        """
        Build node-component dependency mapping using Spicelib data
        
        Returns:
            Dict mapping node names to components connected to them
            Example: {"node1": {"R1": 2, "C1": 1}, ...}
        """
        node_dependencies = {}
        
        # Get all components
        component_names = netlist.get_components()
        
        for comp_name in component_names:
            # Get nodes for this component
            comp_nodes = netlist.get_component_nodes(comp_name)
            
            # Convert to list if needed
            if isinstance(comp_nodes, (set, tuple)):
                comp_nodes = list(comp_nodes)
            
            # Add this component to each node's dependency list
            for node in comp_nodes:
                if node not in node_dependencies:
                    node_dependencies[node] = {}
                
                if comp_name not in node_dependencies[node]:
                    node_dependencies[node][comp_name] = 0
                
                node_dependencies[node][comp_name] += 1
        
        return node_dependencies
    
    def _validate_components(self, components: Dict[str, ParsedComponent]) -> None:
        """
        Mark components that need attention.
        
        Updates components in-place with needs_attention flag and reasons.
        """
        for comp in components.values():
            reasons = []
            
            # Subcircuits need descriptions
            if comp.is_subcircuit:
                if not comp.description:
                    reasons.append("Subcircuit needs description of its function")
                if not comp.model:
                    reasons.append("Subcircuit model name not detected")
            
            # Unknown components need attention
            if comp.is_unknown:
                reasons.append("Component type not recognized")
            
            # Components without values (except subcircuits and sources)
            if (not comp.is_subcircuit and 
                not comp.is_unknown and 
                comp.value is None and
                comp.type not in ['voltage_source', 'current_source']):
                reasons.append("Component value not specified in netlist")
            
            # Update component
            if reasons:
                comp.needs_attention = True
                comp.needs_attention_reasons = reasons
    
    def _generate_warnings(self, components: Dict[str, ParsedComponent]) -> List[str]:
        """Generate parsing warnings for user feedback"""
        warnings = []
        
        # Count unknown components
        unknown_count = sum(1 for c in components.values() if c.is_unknown)
        if unknown_count > 0:
            warnings.append(f"{unknown_count} components have unknown types")
        
        # Check for subcircuits needing descriptions
        subcircuits_no_desc = [c.name for c in components.values() 
                              if c.is_subcircuit and not c.description]
        if subcircuits_no_desc:
            warnings.append(f"{len(subcircuits_no_desc)} subcircuits require descriptions")
        
        # Check for components with no nodes
        no_node_components = [c.name for c in components.values() if not c.nodes]
        if no_node_components:
            warnings.append(f"Components with no detected nodes: {', '.join(no_node_components[:5])}")
        
        # Check for components with no value
        no_value_count = sum(1 for c in components.values() 
                            if not c.is_subcircuit and not c.is_unknown and c.value is None)
        if no_value_count > 0:
            warnings.append(f"{no_value_count} components have no value specified in netlist")
        
        # Count components with auto-assigned subtypes
        auto_subtype_count = sum(1 for c in components.values() 
                                if c.subtype and not c.is_subcircuit and not c.is_unknown)
        if auto_subtype_count > 0:
            logger.info(f"Automatically assigned default subtype 'standard' to {auto_subtype_count} components")
        
        return warnings


# Convenience function for use in API
def parse_netlist_content(content: str, filename: str = "netlist.net") -> Dict[str, Any]:
    """
    Parse netlist content and return JSON-serializable dictionary
    
    Args:
        content: Netlist file content
        filename: Original filename
        
    Returns:
        Dictionary with parsed components and node dependencies
    """
    parser = NetlistParser()
    result = parser.parse_file(content, filename)
    return result.to_dict()