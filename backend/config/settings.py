"""
Application configuration using Pydantic settings.
Loads configuration from environment variables and .env file.
"""
from typing import List, Optional, Dict
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
import os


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
    
    # Database
    database_url: str = Field(
        default="postgresql://fmeda_user:fmeda_pass@localhost:5432/fmeda_db",
        env="DATABASE_URL"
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
    ollama_model: str = Field(default="llama3.2:3b", env="OLLAMA_MODEL")
    ollama_temperature: float = Field(default=0.1, env="OLLAMA_TEMPERATURE")
    ollama_max_tokens: int = Field(default=128000, env="OLLAMA_MAX_TOKENS")
    ollama_timeout: int = Field(default=300, env="OLLAMA_TIMEOUT")  # Seconds
    
    # OpenAI Settings (Alternative provider)
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4", env="OPENAI_MODEL")
    openai_temperature: float = Field(default=0.3, env="OPENAI_TEMPERATURE")
    openai_max_tokens: int = Field(default=2000, env="OPENAI_MAX_TOKENS")
    openai_timeout: int = Field(default=60, env="OPENAI_TIMEOUT")
    openai_organization: Optional[str] = Field(default=None, env="OPENAI_ORGANIZATION")
    
    # Anthropic Settings (Alternative provider)
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    anthropic_model: str = Field(default="claude-3-opus-20240229", env="ANTHROPIC_MODEL")
    anthropic_temperature: float = Field(default=0.3, env="ANTHROPIC_TEMPERATURE")
    anthropic_max_tokens: int = Field(default=2000, env="ANTHROPIC_MAX_TOKENS")
    anthropic_timeout: int = Field(default=60, env="ANTHROPIC_TIMEOUT")
    
    # CORS Configuration
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        env="CORS_ORIGINS"
    )
    cors_allow_credentials: bool = Field(default=True, env="CORS_ALLOW_CREDENTIALS")
    cors_allow_methods: List[str] = Field(default=["*"], env="CORS_ALLOW_METHODS")
    cors_allow_headers: List[str] = Field(default=["*"], env="CORS_ALLOW_HEADERS")
    
    # Security
    secret_key: str = Field(
        default="dev-secret-key-change-in-production",
        env="SECRET_KEY"
    )
    
    # WebSocket Configuration
    ws_heartbeat_interval: int = Field(default=30, env="WS_HEARTBEAT_INTERVAL")
    
    # Processing Configuration
    max_components_per_project: int = Field(default=500, env="MAX_COMPONENTS")
    processing_batch_size: int = Field(default=10, env="PROCESSING_BATCH_SIZE")
    
    # NEW: Product Tier Configuration
    enable_residual_analysis: bool = Field(
        default=False, 
        env="ENABLE_RESIDUAL_ANALYSIS",
        description="Enable Tier 2: Residual Analysis with safety mechanisms"
    )
    enable_latent_analysis: bool = Field(
        default=False, 
        env="ENABLE_LATENT_ANALYSIS",
        description="Enable Tier 3: Latent Analysis with multi-point fault detection"
    )
    
    # NEW: Global AI field defaults
    default_ai_enabled_fields: Dict[str, bool] = Field(
        default={
            "failure_cause": True,
            "effect_of_failure": True,
            "safety_mechanism_analysis": True,
            "latent_failure_cause": True,
            "latent_safety_mechanism_analysis": True
        },
        env="DEFAULT_AI_ENABLED_FIELDS",
        description="Global defaults for AI-enabled fields in new projects"
    )
    
    @field_validator('enable_latent_analysis')
    @classmethod
    def validate_latent_requires_residual(cls, v: bool, info) -> bool:
        """
        RULE 1: Tier dependency validation (hard failure).
        Tier 3 (Latent Analysis) requires Tier 2 (Residual Analysis).
        Cannot skip tiers.
        """
        values = info.data
        if v and not values.get('enable_residual_analysis'):
            raise ValueError(
                "ENABLE_LATENT_ANALYSIS requires ENABLE_RESIDUAL_ANALYSIS to be enabled. "
                "Cannot skip to Tier 3 without enabling Tier 2. "
                "Set ENABLE_RESIDUAL_ANALYSIS=true or disable ENABLE_LATENT_ANALYSIS."
            )
        return v
    
    def get_current_tier(self) -> str:
        """
        Determine current tier level from settings.
        Returns: "core", "residual", or "latent"
        """
        if self.enable_latent_analysis:
            return "latent"  # Tier 3
        elif self.enable_residual_analysis:
            return "residual"  # Tier 2
        else:
            return "core"  # Tier 1
    
    def get_tier_level(self) -> int:
        """
        Get numeric tier level.
        Returns: 1, 2, or 3
        """
        tier_map = {"core": 1, "residual": 2, "latent": 3}
        return tier_map[self.get_current_tier()]
    
    # MOVED: These methods should be at the Settings class level, not inside Config
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment == "development"
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment == "production"
    
    def get_llm_settings(self) -> dict:
        """Get settings for the currently selected LLM provider."""
        if self.llm_provider == "ollama":
            return {
                "host": self.ollama_host,
                "model": self.ollama_model,
                "temperature": self.ollama_temperature,
                "max_tokens": self.ollama_max_tokens,
                "timeout": self.ollama_timeout,
            }
        elif self.llm_provider == "openai":
            return {
                "api_key": self.openai_api_key,
                "model": self.openai_model,
                "temperature": self.openai_temperature,
                "max_tokens": self.openai_max_tokens,
                "timeout": self.openai_timeout,
                "organization": self.openai_organization,
            }
        elif self.llm_provider == "anthropic":
            return {
                "api_key": self.anthropic_api_key,
                "model": self.anthropic_model,
                "temperature": self.anthropic_temperature,
                "max_tokens": self.anthropic_max_tokens,
                "timeout": self.anthropic_timeout,
            }
        else:
            raise ValueError(f"Unknown LLM provider: {self.llm_provider}")
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    def __init__(self, **kwargs):
        """Initialize settings and create directories."""
        super().__init__(**kwargs)
        self._create_directories()
    
    def _create_directories(self):
        """Create necessary directories if they don't exist."""
        os.makedirs(self.upload_dir, exist_ok=True)
        os.makedirs(self.results_dir, exist_ok=True)


# Global settings instance
settings = Settings()