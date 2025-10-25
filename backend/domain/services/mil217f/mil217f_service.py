# backend/domain/services/mil217f/mil217f_service.py

"""
MIL-HDBK-217F Service (System 2 Orchestrator)

Main service that orchestrates reliability calculations for MIL-HDBK-217F.
This is the bridge between System 1 (Netlist) and System 3 (FMEDA).

Responsibilities:
1. Load component data from PostgreSQL (System 1)
2. Load MIL-217F project config from MongoDB
3. Calculate FIT using SymPyCalculator + MongoDB
4. Sync calculated FIT back to PostgreSQL
5. Handle manual FIT overrides
6. Provide calculation state for UI

Key Principle: MongoDB is the calculation workspace, PostgreSQL is the source of truth.

Updated Architecture:
- Project model is now universal (no MIL-217F specific fields)
- MIL-217F config loaded from MongoDB via ProjectConfigService
"""

from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from motor.motor_asyncio import AsyncIOMotorDatabase
from uuid import UUID
from decimal import Decimal
import logging

from infrastructure.database.models import Component, Project
from infrastructure.database.mil217f.schemas import CollectionNames
from domain.services.mil217f.sympy_calculator import SymPyCalculator, CalculationResult
from domain.services.project_config_service import ProjectConfigService

logger = logging.getLogger(__name__)


class MIL217FService:
    """
    Orchestrates MIL-HDBK-217F calculations (System 2).
    
    This service coordinates between:
    - PostgreSQL (component data, final FIT)
    - MongoDB (calculation pipelines, state)
    - SymPyCalculator (FIT calculation engine)
    """
    
    def __init__(self, pg_session: Session, mongo_db: AsyncIOMotorDatabase):
        """
        Initialize service with both database connections.
        
        Args:
            pg_session: PostgreSQL SQLAlchemy session
            mongo_db: MongoDB Motor database
        """
        self.pg = pg_session
        self.mongo = mongo_db
        self.config_service = ProjectConfigService(pg_session, mongo_db)
    
    async def get_available_styles(
        self, 
        component_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get available MIL-217F styles, optionally filtered by component type.
        
        Args:
            component_type: Optional filter (e.g., "resistor")
        
        Returns:
            List of style metadata (for UI dropdown)
        
        Example:
            >>> styles = await service.get_available_styles("resistor")
            [
                {
                    "style_code": "RC_RCR",
                    "description": "Fixed, Composition",
                    "specification": "MIL-R-39008",
                    ...
                },
                ...
            ]
        """
        query = {}
        if component_type:
            query['component_type'] = component_type
        
        # Project only needed fields for UI dropdown
        projection = {
            'style_code': 1,
            'component_type': 1,
            'description': 1,
            'specification': 1,
            'section': 1,
            'quality_grades': 1,
            'formula_description': 1,
            'alternate_codes': 1
        }
        
        cursor = self.mongo[CollectionNames.STYLES].find(query, projection)
        styles = await cursor.to_list(length=100)
        
        logger.info(f"Found {len(styles)} MIL-217F styles for type: {component_type or 'all'}")
        return styles
    
    async def get_style_metadata(self, style_code: str) -> Optional[Dict[str, Any]]:
        """
        Get complete style metadata for a specific style.
        
        Used for:
        - UI dynamic form generation (required_user_inputs)
        - Calculator initialization (calculation_pipeline)
        
        Args:
            style_code: Style code (e.g., "RC_RCR")
        
        Returns:
            Complete style metadata or None if not found
        """
        style = await self.mongo[CollectionNames.STYLES].find_one({
            'style_code': style_code
        })
        
        if not style:
            logger.warning(f"Style '{style_code}' not found in MongoDB")
            return None
        
        return style
    
    async def configure_component(
        self,
        component_id: UUID,
        style_code: str,
        user_inputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Configure component with MIL-217F style and calculate FIT.
        
        This is the main entry point for System 2. It:
        1. Loads component from PostgreSQL
        2. Gets project-level defaults
        3. Fetches style metadata from MongoDB
        4. Merges user inputs with defaults
        5. Resolves "MIL-SPEC" to actual MIL-* quality grade
        6. Maps API field names to formula variable names
        7. Calculates FIT using SymPyCalculator
        8. Saves to MongoDB
        9. Syncs fit_rate to PostgreSQL
        
        Args:
            component_id: Component UUID from PostgreSQL
            style_code: MIL-217F style to use
            user_inputs: User-provided parameters
        
        Returns:
            Dict with calculation result
        
        Example:
            >>> result = await service.configure_component(
            ...     component_id=uuid,
            ...     style_code="RC_RCR",
            ...     user_inputs={
            ...         "ambient_temperature": 50,
            ...         "operating_power": 0.1,
            ...         "rated_power": 0.25,
            ...         "quality": "P"  # Optional override
            ...     }
            ... )
            {
                "success": True,
                "component_id": "uuid",
                "fit_rate": 0.00036,
                "source": "calculated",
                "breakdown": {...}
            }
        """
        logger.info(f"Configuring component {component_id} with style {style_code}")
        
        # Step 1: Get component from PostgreSQL
        component = self.pg.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return {
                "success": False,
                "error": f"Component {component_id} not found"
            }
        
        # Step 2: Get project configuration from MongoDB
        project = self.pg.query(Project).filter(
            Project.id == component.project_id
        ).first()
        
        # Get MIL-217F specific config from MongoDB (not from project fields!)
        project_config_data = await self.config_service.get_project_config(component.project_id)
        
        if not project_config_data or project_config_data['standard'] != 'MIL_HDBK_217F':
            return {
                "success": False,
                "error": "Project not configured for MIL-HDBK-217F. Please configure project settings first."
            }
        
        mil217f_config = project_config_data['config']
        
        # Step 3: Get style metadata from MongoDB
        style_metadata = await self.get_style_metadata(style_code)
        if not style_metadata:
            return {
                "success": False,
                "error": f"Style '{style_code}' not found"
            }
        
        # Step 4: Merge inputs with project defaults
        complete_inputs = self._merge_inputs_with_defaults(
            user_inputs, 
            component, 
            mil217f_config
        )
        
        # Step 5: Resolve "MIL-SPEC" to actual MIL-* quality grade
        if complete_inputs.get('quality') == 'MIL-SPEC':
            resolved_quality = self._resolve_mil_spec_quality(style_metadata)
            
            if resolved_quality:
                # Successfully resolved to a specific MIL-* grade
                complete_inputs['quality'] = resolved_quality
                logger.info(f"Resolved MIL-SPEC to '{resolved_quality}' for component {component.name} (style: {style_code})")
            else:
                # This style doesn't support any MIL-* quality grades
                logger.warning(f"No MIL-* quality grade found for style {style_code} on component {component.name}")
                
                # Mark component as needs attention
                component.needs_attention = True
                component.validation_errors = [f"Style '{style_code}' does not have MIL-SPEC quality grades available"]
                self.pg.commit()
                
                return {
                    "success": False,
                    "error": f"Style '{style_code}' does not support MIL-SPEC quality grades. Available grades: {', '.join(style_metadata.get('quality_grades', []))}",
                    "component_id": str(component_id),
                    "component_name": component.name
                }
        
        # Step 6: Map API field names to formula variable names
        calculator_inputs = self._map_api_to_formula_names(complete_inputs)
        
        # Step 7: Calculate FIT using SymPyCalculator
        calculator = SymPyCalculator(style_metadata)
        calc_result = calculator.calculate_fit(calculator_inputs)
        
        if not calc_result.can_calculate:
            return {
                "success": False,
                "error": "Calculation failed",
                "validation_errors": calc_result.validation_errors
            }
        
        # Step 8: Save to MongoDB (calculation state)
        await self._save_calculation_to_mongo(
            component_id,
            style_code,
            complete_inputs,  # Save with API names (ambient_temperature)
            calc_result
        )
        
        # Step 9: Sync to PostgreSQL (single source of truth)
        component.fit_rate = calc_result.calculated_fit
        component.subtype = style_code
        component.needs_attention = False 
        component.validation_errors = []
        self.pg.commit()
        
        logger.info(f"✓ Component {component.name}: Style={style_code}, FIT={calc_result.calculated_fit:.6e}, Quality={complete_inputs.get('quality')}")
        
        return {
            "success": True,
            "component_id": str(component_id),
            "component_name": component.name,
            "style_code": style_code,
            "fit_rate": calc_result.calculated_fit,
            "source": "calculated",
            "breakdown": calc_result.breakdown,
            "warnings": calc_result.warnings,
            "is_overstressed": calc_result.is_overstressed
        }

    def _resolve_mil_spec_quality(self, style_metadata: Dict[str, Any]) -> Optional[str]:
        """
        Resolve "MIL-SPEC" placeholder to the first matching "MIL-*" quality grade.
        
        When users select "MIL-SPEC" as the default quality grade in project settings,
        this method finds the actual style-specific MIL quality grade to use.
        
        Args:
            style_metadata: Style metadata from MongoDB with quality_grades list
        
        Returns:
            First quality grade starting with "MIL-" (excluding "MIL-SPEC" itself),
            or None if no MIL-* grades are available for this style
        
        Examples:
            >>> # For resistor style RC_RCR
            >>> quality_grades = ["S", "R", "P", "M", "MIL-R-11", "MIL-R-55", "Lower"]
            >>> _resolve_mil_spec_quality(metadata)
            "MIL-R-11"  # First MIL-* grade
            
            >>> # For a style with no MIL grades
            >>> quality_grades = ["S", "R", "P", "M", "Lower"]
            >>> _resolve_mil_spec_quality(metadata)
            None
        """
        quality_grades = style_metadata.get('quality_grades', [])
        
        # Find first quality grade that starts with "MIL-" but is not exactly "MIL-SPEC"
        for grade in quality_grades:
            if isinstance(grade, str) and grade.startswith('MIL-') and grade != 'MIL-SPEC':
                logger.debug(f"Found MIL-* quality grade: {grade} from available grades: {quality_grades}")
                return grade
        
        logger.debug(f"No MIL-* quality grades found in: {quality_grades}")
        return None
    
    def _map_api_to_formula_names(self, api_inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Map API field names to formula variable names.
        
        The API uses descriptive names (ambient_temperature, operating_power)
        but MongoDB formulas use short symbols (T, P_op, P_rated, etc.)
        
        Args:
            api_inputs: Inputs with API field names
        
        Returns:
            Inputs with formula variable names
        
        Mapping:
            ambient_temperature → T (Ambient temperature in °C)
            operating_power → P_op (Operating power in W)
            rated_power → P_rated (Rated power in W)
            operating_voltage → V_op (Operating voltage in V)
            rated_voltage → V_rated (Rated voltage in V)
            junction_temp → T_j (Junction temperature for transistors)
            hotspot_temp → T_hs (Hot spot temperature for inductors)
            
        Note: Some fields like 'environment', 'quality', 'resistance_value' 
        are used as-is by the calculator.
        """
        mapped = api_inputs.copy()
        
        # Temperature mapping
        if 'ambient_temperature' in mapped:
            mapped['T'] = mapped.pop('ambient_temperature')
        
        # Power mappings
        if 'operating_power' in mapped:
            mapped['P_op'] = mapped.pop('operating_power')
        if 'rated_power' in mapped:
            mapped['P_rated'] = mapped.pop('rated_power')
        
        # Voltage mappings
        if 'operating_voltage' in mapped:
            mapped['V_op'] = mapped.pop('operating_voltage')
        if 'rated_voltage' in mapped:
            mapped['V_rated'] = mapped.pop('rated_voltage')
        
        # Transistor-specific
        if 'junction_temp' in mapped:
            mapped['T_j'] = mapped.pop('junction_temp')
        
        # Inductor-specific
        if 'hotspot_temp' in mapped:
            mapped['T_hs'] = mapped.pop('hotspot_temp')
        
        logger.debug(f"Mapped API inputs to formula names: {mapped}")
        return mapped
    
    async def set_manual_fit(
        self,
        component_id: UUID,
        manual_fit: float,
        source_description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Set manual FIT override for a component.
        
        Args:
            component_id: Component UUID
            manual_fit: User-provided FIT value
            source_description: Where manual FIT came from (e.g., "Vendor datasheet")
        
        Returns:
            Dict with result
        """
        logger.info(f"Setting manual FIT for component {component_id}: {manual_fit}")
        
        # Get component
        component = self.pg.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return {
                "success": False,
                "error": f"Component {component_id} not found"
            }
        
        # Update MongoDB
        await self.mongo[CollectionNames.COMPONENT_CALCULATIONS].update_one(
            {'component_id': str(component_id)},
            {
                '$set': {
                    'fit_results.manual_fit': manual_fit,
                    'fit_results.source': 'manual',
                    'fit_results.active_fit': manual_fit,
                    'user_inputs.manual_fit': manual_fit,
                    'user_inputs.source_description': source_description
                }
            },
            upsert=True
        )
        
        # Sync to PostgreSQL
        component.fit_rate = manual_fit
        from api.routers.projects import _validate_component_needs_attention
        component.needs_attention = _validate_component_needs_attention(component)
        component.validation_errors = []
        self.pg.commit()
        
        logger.info(f"✓ Manual FIT set: {component.name} = {manual_fit}")
        
        return {
            "success": True,
            "component_id": str(component_id),
            "fit_rate": manual_fit,
            "source": "manual"
        }
    
    async def toggle_fit_source(
        self,
        component_id: UUID,
        source: str  # "calculated" or "manual"
    ) -> Dict[str, Any]:
        """
        Toggle between calculated and manual FIT.
        
        Args:
            component_id: Component UUID
            source: Which FIT to use ("calculated" or "manual")
        
        Returns:
            Dict with result
        """
        if source not in ['calculated', 'manual']:
            return {
                "success": False,
                "error": f"Invalid source: {source}. Must be 'calculated' or 'manual'"
            }
        
        logger.info(f"Toggling FIT source for {component_id} to: {source}")
        
        # Get calculation from MongoDB
        calc = await self.mongo[CollectionNames.COMPONENT_CALCULATIONS].find_one({
            'component_id': str(component_id)
        })
        
        if not calc:
            return {
                "success": False,
                "error": "No calculation found for component"
            }
        
        # Determine active FIT based on source
        if source == 'manual':
            manual_fit = calc.get('fit_results', {}).get('manual_fit')
            if manual_fit is None:
                return {
                    "success": False,
                    "error": "No manual FIT available to use"
                }
            active_fit = manual_fit
        else:
            calculated_fit = calc.get('fit_results', {}).get('calculated_fit')
            if calculated_fit is None:
                return {
                    "success": False,
                    "error": "No calculated FIT available to use"
                }
            active_fit = calculated_fit
        
        # Update MongoDB
        await self.mongo[CollectionNames.COMPONENT_CALCULATIONS].update_one(
            {'component_id': str(component_id)},
            {
                '$set': {
                    'fit_results.source': source,
                    'fit_results.active_fit': active_fit
                }
            }
        )
        
        # Sync to PostgreSQL
        component = self.pg.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if component:
            component.fit_rate = active_fit
            from api.routers.projects import _validate_component_needs_attention
            component.needs_attention = _validate_component_needs_attention(component)
            component.validation_errors = []
            self.pg.commit()
        
        logger.info(f"✓ FIT source toggled: {source}, active FIT = {active_fit}")
        
        return {
            "success": True,
            "component_id": str(component_id),
            "source": source,
            "fit_rate": active_fit
        }
    
    async def get_component_calculation(
        self,
        component_id: UUID
    ) -> Optional[Dict[str, Any]]:
        """
        Get complete calculation state for a component.
        
        Combines:
        - PostgreSQL component data
        - MongoDB calculation state
        
        Args:
            component_id: Component UUID
        
        Returns:
            Combined component + calculation data
        """
        # Get from PostgreSQL
        component = self.pg.query(Component).filter(
            Component.id == component_id
        ).first()
        
        if not component:
            return None
        
        # Get from MongoDB
        calc = await self.mongo[CollectionNames.COMPONENT_CALCULATIONS].find_one({
            'component_id': str(component_id)
        })
        
        # ObjectID not JSON-serializable
        if calc:
            calc.pop('_id', None)
        
        # Combine
        result = {
            'component_id': str(component.id),
            'component_name': component.name,
            'component_type': component.type.value,
            'resistance_value': component.value,
            'unit': component.unit,
            'fit_rate': component.fit_rate,  # From PostgreSQL (single source of truth)
            'calculation': calc  # From MongoDB (full calculation state)
        }
        
        return result
    
    def _merge_inputs_with_defaults(
        self,
        user_inputs: Dict[str, Any],
        component: Component,
        mil217f_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Merge user inputs with project defaults and netlist data.
        
        3-tier hierarchy:
        1. User-provided values (highest priority)
        2. Project defaults (from MongoDB config)
        3. Netlist values (from component)
        
        Args:
            user_inputs: User-provided parameters
            component: Component from PostgreSQL
            mil217f_config: MIL-217F config from MongoDB
        
        Returns:
            Complete input dict with API field names (will be mapped later)
        """
        merged = {}
        
        # Tier 3: Netlist values (lowest priority)
        if component.value is not None:
            if component.type.value == 'resistor':
                merged['resistance_value'] = component.value
            elif component.type.value == 'capacitor':
                merged['capacitance_value'] = component.value
            elif component.type.value == 'inductor':
                merged['inductance_value'] = component.value
        
        # Tier 2: Project defaults (from MongoDB config)
        if mil217f_config:
            merged['environment'] = mil217f_config.get('environment', 'GB')
            merged['quality'] = mil217f_config.get('default_quality', 'Lower')
            # Use project ambient_temp as default for component ambient_temperature
            merged['ambient_temperature'] = mil217f_config.get('ambient_temp', 25)
        
        # Tier 1: User inputs (highest priority - overrides everything)
        merged.update(user_inputs)
        
        logger.debug(f"Merged inputs (API names): {merged}")
        return merged
    
    async def _save_calculation_to_mongo(
        self,
        component_id: UUID,
        style_code: str,
        user_inputs: Dict[str, Any],
        calc_result: CalculationResult
    ):
        """
        Save calculation state to MongoDB.
        
        NO timestamp saved! This is current state only.
        
        Args:
            component_id: Component UUID
            style_code: Style used
            user_inputs: Inputs provided (with API field names)
            calc_result: Calculation result from SymPyCalculator
        """
        # Check if calculation already exists
        existing = await self.mongo[CollectionNames.COMPONENT_CALCULATIONS].find_one({
            'component_id': str(component_id)
        })
        
        # Prepare calculation document
        calc_doc = {
            'component_id': str(component_id),
            'style_code': style_code,
            
            # User inputs (stored with API names like ambient_temperature)
            'user_inputs': user_inputs,
            
            # Calculated values (breakdown)
            'calculated_values': calc_result.breakdown,
            
            # FIT results
            'fit_results': {
                'calculated_fit': calc_result.calculated_fit,
                'manual_fit': existing.get('fit_results', {}).get('manual_fit') if existing else None,
                'active_fit': calc_result.calculated_fit,  # Default to calculated
                'source': existing.get('fit_results', {}).get('source', 'calculated') if existing else 'calculated'
            },
            
            # Status
            'status': {
                'can_calculate': calc_result.can_calculate,
                'is_overstressed': calc_result.is_overstressed,
                'validation_errors': calc_result.validation_errors,
                'warnings': calc_result.warnings
            }
            
            # NO timestamp! Current state only per architecture doc
        }
        
        # Upsert (insert or update)
        await self.mongo[CollectionNames.COMPONENT_CALCULATIONS].update_one(
            {'component_id': str(component_id)},
            {'$set': calc_doc},
            upsert=True
        )
        
        logger.debug(f"Saved calculation to MongoDB for component {component_id}")