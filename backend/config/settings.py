# backend/config/settings.py

"""
Application configuration using Pydantic settings.
Loads configuration from environment variables and .env file.
"""
from typing import List, Optional, Dict
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
import os

# ============================================================================
# Default Subtypes Configuration (User-Configurable)
# ============================================================================

# Default subtypes per reliability standard and component type
# Users can configure these in the UI Settings page

DEFAULT_SUBTYPES_MIL217F = {
    "resistor": "RC_RCR",          # Fixed, Composition (most common)
    "capacitor": "CC_CKR",         # Fixed, Ceramic (when implemented)
    "inductor": "IL_ILR",          # Fixed Coil (when implemented)
    "bjt": "QM_JANTXV",            # Transistor (when implemented)
    "mosfet": "QM_JANTXV",         # Transistor (when implemented)
    "jfet": "QM_JANTXV",           # Transistor (when implemented)
}

DEFAULT_SUBTYPES_IEC62380 = {
    "resistor": "fixed_low_dissipation_film",
    "capacitor": "fixed_plastic_paper",
    "inductor": "standard_inductor",
    "bjt": "low_power_transistor",
    "mosfet": "low_power_transistor",
    "jfet": "low_power_transistor",
}

# Map standards to their default subtypes
STANDARD_DEFAULT_SUBTYPES = {
    "MIL_HDBK_217F": DEFAULT_SUBTYPES_MIL217F,
    "IEC_62380": DEFAULT_SUBTYPES_IEC62380,
}


class Settings(BaseSettings):
    """
    Application settings with environment variable support.
    """
    
    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=True, env="DEBUG")
    
    # API Configuration
    api_title: str = "FMEDA Automation Tool API"
    api_version: str = "1.0.0"
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_prefix: str = "/api/v1"
    
    # PostgreSQL Database (Layer 1: Circuit Data & Layer 3: FMEDA Results)
    database_url: str = Field(
        default="postgresql://fmeda_user:fmeda_pass@localhost:5432/fmeda_db",
        env="DATABASE_URL"
    )
    
    # MongoDB Database (Layer 2: MIL-HDBK-217F Calculation Data)
    mongodb_url: str = Field(
        default="mongodb://localhost:27017",
        env="MONGODB_URL"
    )
    mongodb_database: str = Field(
        default="fmeda_mil217f",
        env="MONGODB_DATABASE"
    )
    
    # File Storage
    upload_dir: str = Field(default="./data/uploads", env="UPLOAD_DIR")
    results_dir: str = Field(default="./data/results", env="RESULTS_DIR")
    max_upload_size: int = Field(default=10_485_760, env="MAX_UPLOAD_SIZE")  # 10MB
    allowed_extensions: List[str] = Field(default=[".net"], env="ALLOWED_EXTENSIONS")
    
    # Storage Configuration
    storage_type: str = Field(default="local", env="STORAGE_TYPE")  # local or s3
    s3_bucket: Optional[str] = Field(default=None, env="S3_BUCKET")
    aws_access_key_id: Optional[str] = Field(default=None, env="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: Optional[str] = Field(default=None, env="AWS_SECRET_ACCESS_KEY")
    aws_region: Optional[str] = Field(default="us-east-1", env="AWS_REGION")
    
    # LLM Provider Selection
    llm_provider: str = Field(default="ollama", env="LLM_PROVIDER")  # ollama, openai, anthropic
    
    # Ollama Settings (Default provider)
    ollama_host: str = Field(default="http://localhost:11434", env="OLLAMA_HOST")
    ollama_model: str = Field(default="llama3.2:latest", env="OLLAMA_MODEL")
    ollama_timeout: int = Field(default=300, env="OLLAMA_TIMEOUT")
    
    # OpenAI Settings
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4", env="OPENAI_MODEL")
    openai_temperature: float = Field(default=0.3, env="OPENAI_TEMPERATURE")
    openai_max_tokens: int = Field(default=2000, env="OPENAI_MAX_TOKENS")
    
    # Anthropic Settings  
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(default="claude-3-5-sonnet-20241022", env="ANTHROPIC_MODEL")
    anthropic_temperature: float = Field(default=0.3, env="ANTHROPIC_TEMPERATURE")
    anthropic_max_tokens: int = Field(default=4096, env="ANTHROPIC_MAX_TOKENS")
    
    # WebSocket
    websocket_ping_interval: int = Field(default=30, env="WEBSOCKET_PING_INTERVAL")
    websocket_ping_timeout: int = Field(default=10, env="WEBSOCKET_PING_TIMEOUT")
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"],
        env="CORS_ORIGINS"
    )
    
    # Tier Configuration (Product Progression Model)
    enable_residual_analysis: bool = Field(default=False, env="ENABLE_RESIDUAL_ANALYSIS")
    enable_latent_analysis: bool = Field(default=False, env="ENABLE_LATENT_ANALYSIS")
    
    # Default AI-enabled fields per tier
    default_ai_enabled_fields: Dict[str, bool] = {
        # Tier 1 (Core Product) - Basic FMEDA
        "failure_cause": True,
        "effect_of_failure": True,
        # Tier 2 (Residual Analysis) - Add safety mechanism analysis
        "safety_mechanism_analysis": False,  # Enabled when tier 2 unlocked
        # Tier 3 (Latent Analysis) - Add latent fault analysis
        "latent_failure_cause": False,  # Enabled when tier 3 unlocked
        "latent_safety_mechanism_analysis": False,  # Enabled when tier 3 unlocked
    }
    
    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

        # ========================================================================
    # Default Subtype Configuration
    # ========================================================================
    
    def get_default_subtype(self, reliability_standard: str, component_type: str) -> str:
        """
        Get default subtype for a component type and reliability standard.
        
        Args:
            reliability_standard: "MIL_HDBK_217F", "IEC_62380", etc.
            component_type: "resistor", "capacitor", etc. (lowercase)
        
        Returns:
            Default subtype string, or "standard" if not configured
        
        Examples:
            >>> settings.get_default_subtype("MIL_HDBK_217F", "resistor")
            "RC_RCR"
            
            >>> settings.get_default_subtype("IEC_62380", "resistor")
            "fixed_low_dissipation_film"
        """
        # Get the defaults dict for this standard
        defaults = STANDARD_DEFAULT_SUBTYPES.get(reliability_standard, {})
        
        # Normalize component type (handle bjt/mosfet/jfet → transistor mapping if needed)
        normalized_type = component_type.lower()
        
        # Get from dict, fallback to "standard"
        return defaults.get(normalized_type, "standard")
    
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment.lower() in ["development", "dev"]
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment.lower() in ["production", "prod"]
    
    def get_current_tier(self) -> str:
        """
        Get current product tier based on enabled features.
        
        Returns:
            str: "core", "residual", or "latent"
        """
        if self.enable_latent_analysis:
            return "latent"
        elif self.enable_residual_analysis:
            return "residual"
        else:
            return "core"
    
    def get_tier_level(self) -> int:
        """
        Get numeric tier level (1, 2, or 3).
        
        Returns:
            int: Tier level
        """
        tier = self.get_current_tier()
        return {"core": 1, "residual": 2, "latent": 3}[tier]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()