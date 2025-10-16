# backend/domain/services/mil217f/lookup_service.py

"""
MIL-HDBK-217F Lookup Service

Handles all database queries for pi factor lookup tables.
Provides clean interface for retrieving environmental factors, quality factors,
resistance factors, and other pi factors from the mil217f_lookup_tables table.

This service is stateless and can be used across the application.
"""

from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from decimal import Decimal
import logging

from infrastructure.database.mil217f_models import MIL217FLookupTable

logger = logging.getLogger(__name__)


class MIL217FLookupService:
    """
    Service for querying MIL-HDBK-217F lookup tables.
    
    Provides methods to retrieve pi factors (environmental, quality, resistance, etc.)
    from the database. All lookup values are cached in-memory per session for performance.
    """
    
    def __init__(self, db: Session):
        """
        Initialize lookup service with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        self._cache: Dict[str, Dict] = {}  # In-memory cache for lookup results
    
    def get_pi_factor(
        self, 
        formula_key: str, 
        factor_name: str, 
        lookup_value: str
    ) -> Optional[Decimal]:
        """
        Get a specific pi factor value from lookup tables.
        
        Args:
            formula_key: Formula identifier (e.g., "resistor_fixed_composition")
            factor_name: Pi factor name (e.g., "pi_E", "pi_Q", "pi_R")
            lookup_value: The lookup value (e.g., "GB", "S", "< 100K")
        
        Returns:
            Decimal value of the pi factor, or None if not found
            
        Example:
            >>> service.get_pi_factor("resistor_fixed_composition", "pi_E", "GB")
            Decimal('1.0')
        """
        # Check cache first
        cache_key = f"{formula_key}:{factor_name}:{lookup_value}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Query database
        result = self.db.query(MIL217FLookupTable).filter(
            MIL217FLookupTable.formula_key == formula_key,
            MIL217FLookupTable.factor_name == factor_name,
            MIL217FLookupTable.lookup_value == lookup_value
        ).first()
        
        if result:
            factor_value = result.factor_value
            self._cache[cache_key] = factor_value
            logger.debug(
                f"Lookup: {formula_key}.{factor_name}[{lookup_value}] = {factor_value}"
            )
            return factor_value
        else:
            logger.warning(
                f"Lookup failed: {formula_key}.{factor_name}[{lookup_value}] not found"
            )
            return None
    
    def get_all_factor_options(
        self, 
        formula_key: str, 
        factor_name: str
    ) -> Dict[str, Decimal]:
        """
        Get all possible values for a pi factor (useful for dropdowns/validation).
        
        Args:
            formula_key: Formula identifier
            factor_name: Pi factor name
        
        Returns:
            Dictionary mapping lookup_value to factor_value
            
        Example:
            >>> service.get_all_factor_options("resistor_fixed_composition", "pi_Q")
            {
                "S": Decimal('0.03'),
                "R": Decimal('0.1'),
                "P": Decimal('0.3'),
                "M": Decimal('1.0'),
                "Lower": Decimal('3.0')
            }
        """
        # Check cache
        cache_key = f"all:{formula_key}:{factor_name}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        # Query all options
        results = self.db.query(MIL217FLookupTable).filter(
            MIL217FLookupTable.formula_key == formula_key,
            MIL217FLookupTable.factor_name == factor_name
        ).all()
        
        # Build options dictionary
        options = {
            result.lookup_value: result.factor_value
            for result in results
        }
        
        # Cache and return
        self._cache[cache_key] = options
        logger.debug(
            f"Loaded {len(options)} options for {formula_key}.{factor_name}"
        )
        return options
    
    def get_environmental_factors(self, formula_key: str) -> Dict[str, Decimal]:
        """
        Get all environmental factors (pi_E) for a component type.
        
        Convenience method that calls get_all_factor_options with factor_name="pi_E".
        
        Args:
            formula_key: Formula identifier
        
        Returns:
            Dictionary of environment codes to pi_E values
            
        Example:
            >>> service.get_environmental_factors("resistor_fixed_composition")
            {"GB": Decimal('1.0'), "GF": Decimal('3.0'), "GM": Decimal('8.0'), ...}
        """
        return self.get_all_factor_options(formula_key, "pi_E")
    
    def get_quality_factors(self, formula_key: str) -> Dict[str, Decimal]:
        """
        Get all quality factors (pi_Q) for a component type.
        
        Args:
            formula_key: Formula identifier
        
        Returns:
            Dictionary of quality codes to pi_Q values
        """
        return self.get_all_factor_options(formula_key, "pi_Q")
    
    def get_resistance_factors(self, formula_key: str) -> Dict[str, Decimal]:
        """
        Get all resistance factors (pi_R) for a resistor type.
        
        Args:
            formula_key: Formula identifier
        
        Returns:
            Dictionary of resistance ranges to pi_R values
        """
        return self.get_all_factor_options(formula_key, "pi_R")
    
    def determine_resistance_range(self, resistance_ohms: float) -> str:
        """
        Determine resistance range category for pi_R lookup.
        
        Args:
            resistance_ohms: Resistance value in ohms
        
        Returns:
            Range string for lookup (e.g., "< 100K", "100K - 1M", "> 1M")
        """
        if resistance_ohms < 100_000:
            return "< 100K"
        elif resistance_ohms <= 1_000_000:
            return "100K - 1M"
        else:
            return "> 1M"
    
    def batch_get_pi_factors(
        self, 
        formula_key: str, 
        factors: Dict[str, str]
    ) -> Dict[str, Optional[Decimal]]:
        """
        Retrieve multiple pi factors at once (batch operation).
        
        Args:
            formula_key: Formula identifier
            factors: Dict mapping factor_name to lookup_value
                    e.g., {"pi_E": "GB", "pi_Q": "S", "pi_R": "< 100K"}
        
        Returns:
            Dict mapping factor_name to factor_value (or None if not found)
            
        Example:
            >>> service.batch_get_pi_factors(
            ...     "resistor_fixed_composition",
            ...     {"pi_E": "GB", "pi_Q": "S", "pi_R": "< 100K"}
            ... )
            {"pi_E": Decimal('1.0'), "pi_Q": Decimal('0.03'), "pi_R": Decimal('1.0')}
        """
        results = {}
        for factor_name, lookup_value in factors.items():
            results[factor_name] = self.get_pi_factor(
                formula_key, 
                factor_name, 
                lookup_value
            )
        return results
    
    def validate_lookup_value(
        self, 
        formula_key: str, 
        factor_name: str, 
        lookup_value: str
    ) -> bool:
        """
        Check if a lookup value is valid for a given formula and factor.
        
        Args:
            formula_key: Formula identifier
            factor_name: Pi factor name
            lookup_value: Value to validate
        
        Returns:
            True if valid, False otherwise
        """
        options = self.get_all_factor_options(formula_key, factor_name)
        return lookup_value in options
    
    def get_lookup_with_notes(
        self, 
        formula_key: str, 
        factor_name: str, 
        lookup_value: str
    ) -> Optional[Dict]:
        """
        Get pi factor with additional metadata (notes, description).
        
        Args:
            formula_key: Formula identifier
            factor_name: Pi factor name
            lookup_value: Lookup value
        
        Returns:
            Dict with factor_value and notes, or None if not found
            
        Example:
            >>> service.get_lookup_with_notes("resistor_fixed_composition", "pi_E", "GB")
            {
                "factor_value": Decimal('1.0'),
                "notes": "Ground, Benign"
            }
        """
        result = self.db.query(MIL217FLookupTable).filter(
            MIL217FLookupTable.formula_key == formula_key,
            MIL217FLookupTable.factor_name == factor_name,
            MIL217FLookupTable.lookup_value == lookup_value
        ).first()
        
        if result:
            return {
                "factor_value": result.factor_value,
                "notes": result.notes
            }
        return None
    
    def clear_cache(self):
        """Clear the in-memory lookup cache."""
        self._cache.clear()
        logger.debug("Lookup cache cleared")