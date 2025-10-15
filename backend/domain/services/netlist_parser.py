# backend/domain/services/netlist_parser.py

import re
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import logging
from dataclasses import dataclass, field
import tempfile
import spicelib as sl

from domain.models.component import ComponentType, DEFAULT_SUBTYPES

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
    model: Optional[str] = None  # NEW: For subcircuits
    is_subcircuit: bool = False
    is_unknown: bool = False
    needs_attention: bool = False
    needs_attention_reasons: List[str] = field(default_factory=list)
    subtype: Optional[str] = None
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
    Parser for LTSpice .net files using Spicelib
    Extracts components, their types, values, and node connections
    """
    
    # SPICE component type mapping based on first character
    SPICE_ELEMENT_TYPES = {
        "R": "resistor",
        "C": "capacitor",
        "L": "inductor",
        "K": "coupled_inductor",
        "S": "switch",
        "W": "switch",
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
        "X": "subcircuit"
    }
    
    # Map to our domain ComponentType enum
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
        "subcircuit": ComponentType.SUBCIRCUIT
    }
    
    # Unit mapping based on component type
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
                    subtype=None,
                    description=None
                )
                
                # Map to our domain ComponentType if possible
                if spice_type in self.COMPONENT_TYPE_MAPPING:
                    parsed_comp.component_type = self.COMPONENT_TYPE_MAPPING[spice_type]
                    
                    # Apply default subtype if available
                    if parsed_comp.component_type in DEFAULT_SUBTYPES:
                        default_subtype = DEFAULT_SUBTYPES[parsed_comp.component_type]
                        # Store the string value of the subtype
                        parsed_comp.subtype = default_subtype.value
                    else:
                        parsed_comp.subtype = "standard"
                    logger.debug(f"Applied default subtype '{parsed_comp.subtype}' to {comp_name}")
                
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
                multiplier = int(match.group(1))
                # Remove the x<n> from the line
                base_line = re.sub(r'\s+x\d+(?=\s|$)', '', line, flags=re.IGNORECASE)
                
                # Extract component name (first non-whitespace token)
                tokens = base_line.split()
                if tokens:
                    component_name = tokens[0]
                    rest_of_line = ' '.join(tokens[1:])
                    
                    # Create individual instances
                    for i in range(1, multiplier + 1):
                        new_component_name = f"{component_name}_{i}"
                        new_line = f"{new_component_name} {rest_of_line}"
                        expanded_lines.append(new_line)
                        
                    logger.debug(f"Expanded {component_name} x{multiplier} into {multiplier} components")
            else:
                expanded_lines.append(line)
        
        return '\n'.join(expanded_lines)
    
    def _build_node_dependencies_spicelib(self, netlist: sl.SpiceEditor) -> Dict[str, Dict[str, int]]:
        """
        Build node-to-component dependency dictionary using Spicelib
        Shows which components connect to each node and how many connections
        
        Args:
            netlist: Spicelib SpiceEditor object
            
        Returns:
            Dictionary of node → {component_name → connection_count}
        """
        # Initialize the node-component dependency dictionary
        node_dependencies = {}
        
        # Get all nodes using Spicelib
        try:
            all_nodes = netlist.get_all_nodes()
            
            for node in all_nodes:
                # Get components connected to this node
                connected_components = netlist.get_components_at_node(node)
                
                if connected_components:
                    node_dependencies[node] = {}
                    
                    for comp in connected_components:
                        # Count how many times this component connects to this node
                        comp_nodes = netlist.get_component_nodes(comp)
                        count = list(comp_nodes).count(node) if isinstance(comp_nodes, (list, tuple, set)) else 0
                        node_dependencies[node][comp] = count if count > 0 else 1
                        
        except Exception as e:
            logger.warning(f"Could not build complete node dependencies: {e}")
            
        return node_dependencies
    
    def _validate_components(self, components: Dict[str, ParsedComponent]) -> None:
        """
        Validate all components and mark those needing attention
        Updates the needs_attention and needs_attention_reasons fields in place
        
        Args:
            components: Dictionary of component name → ParsedComponent
        """
        for comp_name, comp in components.items():
            reasons = []
            
            # Subcircuits need descriptions
            if comp.is_subcircuit and not comp.description:
                reasons.append("Subcircuit needs description")
            
            # Unknown types need classification
            if comp.is_unknown:
                reasons.append("Unknown component type needs classification")
            
            # Components with no nodes are suspicious
            if not comp.nodes:
                reasons.append("No nodes detected")
            
            # Update component
            comp.needs_attention = len(reasons) > 0
            comp.needs_attention_reasons = reasons
    
    def _generate_warnings(self, components: Dict[str, ParsedComponent]) -> List[str]:
        """
        Generate parsing warnings based on component analysis
        
        Args:
            components: Dictionary of component name → ParsedComponent
            
        Returns:
            List of warning messages
        """
        warnings = []
        
        # Check for unknown types
        unknown_count = sum(1 for c in components.values() if c.is_unknown)
        if unknown_count > 0:
            warnings.append(f"Found {unknown_count} components with unknown types that require classification")
        
        # Check for subcircuits
        subcircuit_count = sum(1 for c in components.values() if c.is_subcircuit)
        if subcircuit_count > 0:
            warnings.append(f"Found {subcircuit_count} subcircuits that require descriptions")
        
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
            logger.info(f"Automatically assigned default subtypes to {auto_subtype_count} components")
        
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