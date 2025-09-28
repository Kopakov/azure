"""
Configuration management for the AI for Science Platform.
Uses Pydantic Settings for type-safe configuration with environment variable support.
"""

from typing import List, Optional
from pydantic import Field, validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Environment
    ENVIRONMENT: str = Field(default="development", description="Environment (development, staging, production)")
    DEBUG: bool = Field(default=False, description="Debug mode")
    
    # API Configuration
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "AI for Science Platform"
    VERSION: str = "1.0.0"
    
    # Security
    SECRET_KEY: str = Field(..., description="Secret key for JWT tokens")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, description="Access token expiration in minutes")
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, description="Refresh token expiration in days")
    
    # CORS
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:3001"],
        description="Allowed CORS origins"
    )
    ALLOWED_HOSTS: List[str] = Field(
        default=["localhost", "127.0.0.1"],
        description="Allowed hosts"
    )
    
    # Database
    DATABASE_URL: str = Field(..., description="Azure SQL Database connection string")
    DATABASE_POOL_SIZE: int = Field(default=20, description="Database connection pool size")
    DATABASE_MAX_OVERFLOW: int = Field(default=30, description="Database max overflow connections")
    DATABASE_POOL_TIMEOUT: int = Field(default=30, description="Database pool timeout in seconds")
    DATABASE_POOL_RECYCLE: int = Field(default=3600, description="Database pool recycle time in seconds")
    
    # Redis
    REDIS_URL: str = Field(..., description="Redis connection URL")
    REDIS_POOL_SIZE: int = Field(default=10, description="Redis connection pool size")
    REDIS_DB: int = Field(default=0, description="Redis database number")
    
    # Azure Configuration
    AZURE_CLIENT_ID: Optional[str] = Field(default=None, description="Azure client ID")
    AZURE_CLIENT_SECRET: Optional[str] = Field(default=None, description="Azure client secret")
    AZURE_TENANT_ID: Optional[str] = Field(default=None, description="Azure tenant ID")
    AZURE_KEY_VAULT_URL: Optional[str] = Field(default=None, description="Azure Key Vault URL")
    
    # Authentication
    CLERK_SECRET_KEY: str = Field(..., description="Clerk secret key")
    CLERK_PUBLISHABLE_KEY: str = Field(..., description="Clerk publishable key")
    
    # Payments
    STRIPE_SECRET_KEY: str = Field(..., description="Stripe secret key")
    STRIPE_PUBLISHABLE_KEY: str = Field(..., description="Stripe publishable key")
    STRIPE_WEBHOOK_SECRET: str = Field(..., description="Stripe webhook secret")
    
    # LLM APIs
    OPENAI_API_KEY: str = Field(..., description="OpenAI API key")
    ANTHROPIC_API_KEY: str = Field(..., description="Anthropic API key")
    COHERE_API_KEY: str = Field(..., description="Cohere API key")
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = Field(default=100, description="Rate limit requests per minute")
    RATE_LIMIT_WINDOW: int = Field(default=60, description="Rate limit window in seconds")
    
    # Monitoring
    SENTRY_DSN: Optional[str] = Field(default=None, description="Sentry DSN for error tracking")
    LOG_LEVEL: str = Field(default="INFO", description="Log level")
    
    # Performance
    MAX_REQUEST_SIZE: int = Field(default=10 * 1024 * 1024, description="Max request size in bytes (10MB)")
    REQUEST_TIMEOUT: int = Field(default=300, description="Request timeout in seconds")
    
    # Load Testing
    ENABLE_LOAD_TESTING: bool = Field(default=False, description="Enable load testing endpoints")
    
    @validator("CORS_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    @validator("ALLOWED_HOSTS", pre=True)
    def assemble_allowed_hosts(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    @validator("ENVIRONMENT")
    def validate_environment(cls, v):
        allowed_envs = ["development", "staging", "production"]
        if v not in allowed_envs:
            raise ValueError(f"Environment must be one of {allowed_envs}")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
