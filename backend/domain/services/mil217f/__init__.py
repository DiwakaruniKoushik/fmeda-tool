# backend/domain/services/mil217f/__init__.py

"""
MIL-HDBK-217F Services Package

New architecture using MongoDB + SymPy (replacing old eval-based system).

Main Components:
- SymPyCalculator: Safe formula execution from MongoDB pipelines
- MIL217FService: System 2 orchestrator (calculation + sync)
"""

from domain.services.mil217f.sympy_calculator import SymPyCalculator, CalculationResult
from domain.services.mil217f.mil217f_service import MIL217FService

__all__ = [
    "SymPyCalculator",
    "CalculationResult",
    "MIL217FService",
]

__version__ = "2.0.0"  # New MongoDB-based architecture