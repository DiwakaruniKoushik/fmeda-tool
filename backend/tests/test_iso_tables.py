"""
Tests for ISO 26262 tables and component mapping.
Run with: docker exec -it fmeda_backend python -m pytest tests/test_iso_tables.py -v
"""
import pytest
from domain.models.component import ComponentType
from config.iso_26262_tables import (
    get_iso_tables_for_component,
    format_iso_tables_for_prompt,
    get_all_table_names,
    get_table_by_id,
    ISO_26262_TABLES
)


class TestISOTables:
    """Test ISO 26262 table data structure"""
    
    def test_all_tables_present(self):
        """Test that all 10 ISO tables are defined"""
        expected_tables = ["D.2", "D.3", "D.4", "D.5", "D.6", "D.7", "D.8", "D.9", "D.10"]
        actual_tables = get_all_table_names()
        
        assert len(actual_tables) == 9  # D.2 through D.10 = 9 tables
        for table_id in expected_tables:
            assert table_id in actual_tables
    
    def test_table_structure(self):
        """Test that each table has required fields"""
        for table_id, table in ISO_26262_TABLES.items():
            assert "name" in table
            assert "description" in table
            assert "mechanisms" in table
            assert isinstance(table["mechanisms"], list)
            assert len(table["mechanisms"]) > 0
            
            # Check mechanism structure
            for mech in table["mechanisms"]:
                assert "name" in mech
                assert "coverage" in mech
                assert mech["coverage"] in ["Low", "Medium", "High"]
    
    def test_get_table_by_id(self):
        """Test retrieving specific tables"""
        table_d3 = get_table_by_id("D.3")
        assert table_d3["name"] == "Electrical Elements"
        
        table_d7 = get_table_by_id("D.7")
        assert table_d7["name"] == "Power Supply"
    
    def test_invalid_table_id(self):
        """Test that invalid table ID raises KeyError"""
        with pytest.raises(KeyError):
            get_table_by_id("D.99")


class TestComponentMapping:
    """Test component type to ISO table mapping"""
    
    def test_resistor_mapping(self):
        """Test resistor maps to D.3"""
        tables = get_iso_tables_for_component(ComponentType.RESISTOR)
        assert len(tables) == 1
        assert tables[0]["name"] == "Electrical Elements"
    
    def test_capacitor_mapping(self):
        """Test capacitor maps to D.3"""
        tables = get_iso_tables_for_component(ComponentType.CAPACITOR)
        assert len(tables) == 1
        assert tables[0]["name"] == "Electrical Elements"
    
    def test_transistor_mapping(self):
        """Test transistors map to D.3"""
        for transistor_type in [ComponentType.BJT, ComponentType.MOSFET, ComponentType.JFET]:
            tables = get_iso_tables_for_component(transistor_type)
            assert len(tables) == 1
            assert tables[0]["name"] == "Electrical Elements"
    
    def test_diode_mapping(self):
        """Test diode maps to D.5"""
        tables = get_iso_tables_for_component(ComponentType.JUNCTION_DIODE)
        assert len(tables) == 1
        assert tables[0]["name"] == "Analogue and Digital I/O"
    
    def test_power_source_mapping(self):
        """Test power sources map to D.7"""
        for source_type in [ComponentType.VOLTAGE_SOURCE, ComponentType.CURRENT_SOURCE]:
            tables = get_iso_tables_for_component(source_type)
            assert len(tables) == 1
            assert tables[0]["name"] == "Power Supply"
    
    def test_transmission_line_mapping(self):
        """Test transmission lines map to D.6"""
        tables = get_iso_tables_for_component(ComponentType.LOSSLESS_TRANSMISSION)
        assert len(tables) == 1
        assert tables[0]["name"] == "Communication Bus"
    
    def test_subcircuit_mapping(self):
        """Test subcircuits map to multiple tables"""
        tables = get_iso_tables_for_component(ComponentType.SUBCIRCUIT)
        assert len(tables) == 5
        table_names = [t["name"] for t in tables]
        assert "E/E Systems" in table_names
        assert "Processing Units" in table_names
    
    def test_unknown_mapping(self):
        """Test unknown components map to multiple tables"""
        tables = get_iso_tables_for_component(ComponentType.UNKNOWN)
        assert len(tables) == 5


class TestPromptFormatting:
    """Test ISO table formatting for prompts"""
    
    def test_format_single_table(self):
        """Test formatting a single table"""
        tables = get_iso_tables_for_component(ComponentType.RESISTOR)
        formatted = format_iso_tables_for_prompt(tables)
        
        assert "Electrical Elements" in formatted
        assert "Failure detection by on-line monitoring" in formatted
        assert "High coverage" in formatted
    
    def test_format_multiple_tables(self):
        """Test formatting multiple tables"""
        tables = get_iso_tables_for_component(ComponentType.SUBCIRCUIT)
        formatted = format_iso_tables_for_prompt(tables)
        
        assert "E/E Systems" in formatted
        assert "Processing Units" in formatted
        assert "Programme Sequence Monitoring" in formatted
        assert "Sensors" in formatted
        assert "Actuators" in formatted
    
    def test_formatted_output_structure(self):
        """Test that formatted output has proper structure"""
        tables = get_iso_tables_for_component(ComponentType.CAPACITOR)
        formatted = format_iso_tables_for_prompt(tables)
        
        lines = formatted.split('\n')
        assert any("**" in line for line in lines)  # Has headers
        assert any("  -" in line for line in lines)  # Has bullet points


if __name__ == "__main__":
    pytest.main([__file__, "-v"])