# backend/domain/services/mil217f/__init__.py

"""
MIL-HDBK-217F Services Package

Provides complete FIT rate calculation services for MIL-HDBK-217F standard.

Main Components:
- MIL217FCalculationEngine: Main orchestrator for FIT calculations
- MIL217FLookupService: Database queries for pi factors
- MIL217FParameterResolver: 3-tier parameter hierarchy resolution
- MIL217FFormulaEvaluator: Mathematical formula parser and evaluator

Usage:
    from domain.services.mil217f import MIL217FCalculationEngine
    
    engine = MIL217FCalculationEngine(db_session)
    result = engine.calculate_fit(component_id)
"""

from domain.services.mil217f.calculation_engine import MIL217FCalculationEngine
from domain.services.mil217f.lookup_service import MIL217FLookupService
from domain.services.mil217f.parameter_resolver import MIL217FParameterResolver
from domain.services.mil217f.formula_evaluator import MIL217FFormulaEvaluator

__all__ = [
    "MIL217FCalculationEngine",
    "MIL217FLookupService",
    "MIL217FParameterResolver",
    "MIL217FFormulaEvaluator",
]

__version__ = "1.0.0"