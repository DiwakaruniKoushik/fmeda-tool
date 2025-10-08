"""
ISO 26262 Appendix D safety mechanism coverage tables.
Maps component types to relevant guidance tables for diagnostic coverage assessment.
"""
from domain.models.component import ComponentType

# Complete ISO 26262 Appendix D table data
ISO_26262_TABLES = {
    "D.2": {
        "name": "E/E Systems",
        "description": "Safety mechanisms for electrical/electronic systems",
        "mechanisms": [
            {"name": "Failure detection by on-line monitoring", "coverage": "Low"},
            {"name": "Comparator", "coverage": "High"},
            {"name": "Majority voter", "coverage": "High"},
            {"name": "Dynamic principles", "coverage": "Medium"},
            {"name": "Analogue monitoring of digital signals", "coverage": "Low"},
            {"name": "Self-test by software cross exchange between two independent units", "coverage": "Medium"},
        ]
    },
    
    "D.3": {
        "name": "Electrical Elements",
        "description": "Safety mechanisms for passive and active electrical components",
        "mechanisms": [
            {"name": "Failure detection by on-line monitoring", "coverage": "High"},
        ]
    },
    
    "D.4": {
        "name": "Processing Units",
        "description": "Safety mechanisms for microcontrollers and processors",
        "mechanisms": [
            {"name": "Self-test by software: limited number of patterns (one channel)", "coverage": "Medium"},
            {"name": "Self-test by software cross exchange between two independent units", "coverage": "Medium"},
            {"name": "Self-test supported by hardware", "coverage": "Medium"},
            {"name": "Software diversified redundancy (one hardware channel)", "coverage": "High"},
            {"name": "Reciprocal comparison by software", "coverage": "High"},
            {"name": "HW redundancy (e.g. dual core lockstep, asymmetric redundancy, coded processing)", "coverage": "High"},
            {"name": "Configuration register test", "coverage": "High"},
            {"name": "Stack over/under flow detection", "coverage": "Low"},
            {"name": "Integrated hardware consistency monitoring", "coverage": "High"},
        ]
    },
    
    "D.5": {
        "name": "Analogue and Digital I/O",
        "description": "Safety mechanisms for input/output interfaces",
        "mechanisms": [
            {"name": "Failure detection by on-line monitoring (Digital I/O)", "coverage": "Low"},
            {"name": "Test pattern", "coverage": "High"},
            {"name": "Code protection for digital I/O", "coverage": "Medium"},
            {"name": "Multi-channel parallel output", "coverage": "High"},
            {"name": "Monitored outputs", "coverage": "High"},
            {"name": "Input comparison/voting (1oo2, 2oo3 or better redundancy)", "coverage": "High"},
        ]
    },
    
    "D.6": {
        "name": "Communication Bus",
        "description": "Safety mechanisms for communication interfaces",
        "mechanisms": [
            {"name": "One-bit hardware redundancy", "coverage": "Low"},
            {"name": "Multi-bit hardware redundancy", "coverage": "Medium"},
            {"name": "Read back of sent message", "coverage": "Medium"},
            {"name": "Complete hardware redundancy", "coverage": "High"},
            {"name": "Inspection using test patterns", "coverage": "High"},
            {"name": "Transmission redundancy", "coverage": "Medium"},
            {"name": "Information redundancy", "coverage": "Medium"},
            {"name": "Frame counter", "coverage": "Medium"},
            {"name": "Timeout monitoring", "coverage": "Medium"},
            {"name": "Combination of information redundancy, frame counter and timeout monitoring", "coverage": "High"},
        ]
    },
    
    "D.7": {
        "name": "Power Supply",
        "description": "Safety mechanisms for power supply monitoring",
        "mechanisms": [
            {"name": "Voltage or current control (input)", "coverage": "Low"},
            {"name": "Voltage or current control (output)", "coverage": "High"},
        ]
    },
    
    "D.8": {
        "name": "Programme Sequence Monitoring/Clock",
        "description": "Safety mechanisms for program execution monitoring",
        "mechanisms": [
            {"name": "Watchdog with separate time base without time-window", "coverage": "Low"},
            {"name": "Watchdog with separate time base and time-window", "coverage": "Medium"},
            {"name": "Logical monitoring of programme sequence", "coverage": "Medium"},
            {"name": "Combination of temporal and logical monitoring of programme sequence", "coverage": "High"},
            {"name": "Combination of temporal and logical monitoring of programme sequences with time dependency", "coverage": "High"},
        ]
    },
    
    "D.9": {
        "name": "Sensors",
        "description": "Safety mechanisms for sensor monitoring",
        "mechanisms": [
            {"name": "Failure detection by on-line monitoring", "coverage": "Low"},
            {"name": "Test pattern", "coverage": "High"},
            {"name": "Input comparison/voting (1oo2, 2oo3 or better redundancy)", "coverage": "High"},
            {"name": "Sensor valid range", "coverage": "Low"},
            {"name": "Sensor correlation", "coverage": "High"},
            {"name": "Sensor rationality check", "coverage": "Medium"},
        ]
    },
    
    "D.10": {
        "name": "Actuators",
        "description": "Safety mechanisms for actuator monitoring",
        "mechanisms": [
            {"name": "Failure detection by on-line monitoring", "coverage": "Low"},
            {"name": "Test pattern", "coverage": "High"},
            {"name": "Monitoring (i.e. coherence control)", "coverage": "High"},
        ]
    },
}

# Component type to ISO table mapping
# Simplified mapping for MVP - one table per component type
ISO_26262_TABLE_MAPPING = {
    # Passive components → D.3 (Electrical Elements)
    ComponentType.RESISTOR: ["D.3"],
    ComponentType.CAPACITOR: ["D.3"],
    ComponentType.INDUCTOR: ["D.3"],
    ComponentType.COUPLED_INDUCTOR: ["D.3"],
    ComponentType.SWITCH: ["D.3"],
    
    # Transistors → D.3 (Electrical Elements)
    ComponentType.BJT: ["D.3"],
    ComponentType.JFET: ["D.3"],
    ComponentType.MOSFET: ["D.3"],
    ComponentType.MESFET: ["D.3"],
    
    # Diodes → D.5 (Analog and Digital I/O)
    ComponentType.JUNCTION_DIODE: ["D.5"],
    
    # Sources → D.7 (Power Supply)
    ComponentType.VOLTAGE_SOURCE: ["D.7"],
    ComponentType.CURRENT_SOURCE: ["D.7"],
    ComponentType.LINEAR_VCCS: ["D.7"],
    ComponentType.LINEAR_VCVS: ["D.7"],
    ComponentType.LINEAR_CCCS: ["D.7"],
    ComponentType.LINEAR_CCVS: ["D.7"],
    ComponentType.NON_LINEAR_DEPENDENT: ["D.7"],
    
    # Transmission lines → D.6 (Communication Bus)
    ComponentType.LOSSLESS_TRANSMISSION: ["D.6"],
    ComponentType.LOSSY_TRANSMISSION: ["D.6"],
    ComponentType.UNIFORM_RC_LINE: ["D.6"],
    
    # Subcircuits and Unknown → Multiple tables for comprehensive coverage
    ComponentType.SUBCIRCUIT: ["D.2", "D.4", "D.8", "D.9", "D.10"],
    ComponentType.UNKNOWN: ["D.2", "D.4", "D.8", "D.9", "D.10"],
}


def get_iso_tables_for_component(component_type: ComponentType) -> list:
    """
    Get relevant ISO 26262 tables for a component type.
    
    Args:
        component_type: The ComponentType enum value
        
    Returns:
        List of table dictionaries with mechanism guidance
    """
    table_ids = ISO_26262_TABLE_MAPPING.get(component_type, ["D.2"])
    return [ISO_26262_TABLES[tid] for tid in table_ids]


def format_iso_tables_for_prompt(tables: list) -> str:
    """
    Format ISO 26262 tables for inclusion in LLM prompt.
    Creates a readable text format suitable for AI reasoning.
    
    Args:
        tables: List of table dictionaries from ISO_26262_TABLES
        
    Returns:
        Formatted string with table information
    """
    formatted = []
    
    for table in tables:
        formatted.append(f"\n**{table['name']}** - {table['description']}")
        formatted.append("Safety mechanisms and typical coverage:")
        
        for mech in table['mechanisms']:
            formatted.append(f"  - {mech['name']}: {mech['coverage']} coverage")
    
    return "\n".join(formatted)


def get_all_table_names() -> list:
    """Get list of all ISO table IDs."""
    return list(ISO_26262_TABLES.keys())


def get_table_by_id(table_id: str) -> dict:
    """
    Get a specific ISO table by ID.
    
    Args:
        table_id: Table identifier (e.g., "D.3")
        
    Returns:
        Table dictionary
        
    Raises:
        KeyError: If table_id doesn't exist
    """
    return ISO_26262_TABLES[table_id]