import os
from typing import Optional, List, Dict, Any
from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path

class RAGSettings(BaseSettings):
    """
    Configuration settings for the RAG system
    """
    
    # Application Settings
    app_name: str = Field(default="RAG System", env="APP_NAME")
    app_version: str = Field(default="1.0.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # API Settings
    host: str = Field(default="0.0.0.0", env="HOST")
    port: int = Field(default=8000, env="PORT")
    
    # Database Settings
    database_url: str = Field(default="sqlite:///./rag_system.db", env="DATABASE_URL")
    database_pool_size: int = Field(default=5, env="DATABASE_POOL_SIZE")
    database_pool_recycle: int = Field(default=3600, env="DATABASE_POOL_RECYCLE")
    
    # Redis Cache Settings
    redis_host: str = Field(default="localhost", env="REDIS_HOST")
    redis_port: int = Field(default=6379, env="REDIS_PORT")
    redis_db: int = Field(default=0, env="REDIS_DB")
    redis_password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    cache_timeout: int = Field(default=3600, env="CACHE_TIMEOUT")
    cache_max_size: int = Field(default=1000, env="CACHE_MAX_SIZE")
    cache_eviction_strategy: str = Field(default="LRU", env="CACHE_EVICTION_STRATEGY")
    
    # Vector Store Settings (Qdrant)
    qdrant_host: str = Field(default="localhost", env="QDRANT_HOST")
    qdrant_port: int = Field(default=6333, env="QDRANT_PORT")
    qdrant_collection_name: str = Field(default="documents", env="QDRANT_COLLECTION_NAME")
    vector_dimension: int = Field(default=384, env="VECTOR_DIMENSION")
    
    # Embedding Model Settings
    embedding_model_name: str = Field(default="all-MiniLM-L6-v2", env="EMBEDDING_MODEL_NAME")
    embedding_device: str = Field(default="cpu", env="EMBEDDING_DEVICE")
    embedding_batch_size: int = Field(default=32, env="EMBEDDING_BATCH_SIZE")
    
    # LLM Settings
    gemini_api_key: Optional[str] = Field(default=None, env="GEMINI_API_KEY")
    llm_model: str = Field(default="gemini-1.5-flash", env="LLM_MODEL")
    llm_max_tokens: int = Field(default=1500, env="LLM_MAX_TOKENS")
    llm_temperature: float = Field(default=0.7, env="LLM_TEMPERATURE")
    llm_timeout: int = Field(default=30, env="LLM_TIMEOUT")
    llm_provider: str = Field(default="gemini", env="LLM_PROVIDER")
    
    # Document Processing Settings
    documents_path: str = Field(default="data/documents", env="DOCUMENTS_PATH")
    max_file_size_mb: int = Field(default=100, env="MAX_FILE_SIZE_MB")
    supported_file_types: List[str] = Field(default=[".pdf", ".txt", ".docx"], env="SUPPORTED_FILE_TYPES")
    
    # Text Chunking Settings
    chunk_size: int = Field(default=1000, env="CHUNK_SIZE")
    chunk_overlap: int = Field(default=200, env="CHUNK_OVERLAP")
    min_chunk_size: int = Field(default=100, env="MIN_CHUNK_SIZE")
    chunking_method: str = Field(default="semantic", env="CHUNKING_METHOD")
    
    # Query Pipeline Settings
    max_retrieved_docs: int = Field(default=10, env="MAX_RETRIEVED_DOCS")
    similarity_threshold: float = Field(default=0.5, env="SIMILARITY_THRESHOLD")
    max_context_length: int = Field(default=4000, env="MAX_CONTEXT_LENGTH")
    
    # Security Settings
    api_key_header: str = Field(default="X-API-Key", env="API_KEY_HEADER")
    allowed_origins: List[str] = Field(default=["*"], env="ALLOWED_ORIGINS")
    rate_limit_requests: int = Field(default=100, env="RATE_LIMIT_REQUESTS")
    rate_limit_period: int = Field(default=3600, env="RATE_LIMIT_PERIOD")
    
    # Monitoring Settings
    enable_metrics: bool = Field(default=True, env="ENABLE_METRICS")
    metrics_port: int = Field(default=8001, env="METRICS_PORT")
    health_check_interval: int = Field(default=30, env="HEALTH_CHECK_INTERVAL")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    def get_database_url(self) -> str:
        """Get the complete database URL"""
        return self.database_url
    
    def get_redis_url(self) -> str:
        """Get the complete Redis URL"""
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"
    
    def get_qdrant_config(self) -> Dict[str, Any]:
        """Get Qdrant configuration"""
        return {
            "host": self.qdrant_host,
            "port": self.qdrant_port,
            "collection_name": self.qdrant_collection_name
        }
    
    def get_embedding_config(self) -> Dict[str, Any]:
        """Get embedding model configuration"""
        return {
            "model_name": self.embedding_model_name,
            "device": self.embedding_device,
            "batch_size": self.embedding_batch_size
        }
    
    def get_llm_config(self) -> Dict[str, Any]:
        """Get LLM configuration"""
        return {
            "model": self.llm_model,
            "api_key": self.gemini_api_key,
            "max_tokens": self.llm_max_tokens,
            "temperature": self.llm_temperature,
            "timeout": self.llm_timeout,
            "provider": self.llm_provider
        }
    
    def get_chunking_config(self) -> Dict[str, Any]:
        """Get text chunking configuration"""
        return {
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "min_chunk_size": self.min_chunk_size,
            "method": self.chunking_method
        }
    
    def get_cache_config(self) -> Dict[str, Any]:
        """Get cache configuration"""
        return {
            "redis_host": self.redis_host,
            "redis_port": self.redis_port,
            "redis_db": self.redis_db,
            "timeout": self.cache_timeout,
            "max_size": self.cache_max_size,
            "eviction_strategy": self.cache_eviction_strategy
        }
    
    def validate_settings(self) -> List[str]:
        """Validate all settings and return any errors"""
        errors = []
        
        # Validate paths
        documents_path = Path(self.documents_path)
        if not documents_path.exists():
            try:
                documents_path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                errors.append(f"Cannot create documents directory: {e}")
        
        # Validate file types
        valid_extensions = {'.pdf', '.txt', '.docx', '.doc', '.html', '.md'}
        for ext in self.supported_file_types:
            if ext not in valid_extensions:
                errors.append(f"Unsupported file type: {ext}")
        
        # Validate numeric ranges
        if self.chunk_size < self.min_chunk_size:
            errors.append("chunk_size must be greater than min_chunk_size")
        
        if self.chunk_overlap >= self.chunk_size:
            errors.append("chunk_overlap must be less than chunk_size")
        
        if self.similarity_threshold < 0 or self.similarity_threshold > 1:
            errors.append("similarity_threshold must be between 0 and 1")
        
        if self.llm_temperature < 0 or self.llm_temperature > 2:
            errors.append("llm_temperature must be between 0 and 2")
        
        # Validate required fields for production
        if not self.debug:
            if not self.gemini_api_key:
                errors.append("gemini_api_key is required in production mode")
        
        return errors

# Global settings instance
settings = RAGSettings()

# Legacy compatibility - remove these after migration
DATABASE_URL = settings.database_url
API_KEY = settings.gemini_api_key
CACHE_TIMEOUT = settings.cache_timeout
EMBEDDING_MODEL_PATH = settings.embedding_model_name
DOCUMENTS_PATH = settings.documents_path
LOG_LEVEL = settings.log_level

# Environment-specific configurations
def get_development_config() -> RAGSettings:
    """Get development configuration"""
    dev_settings = RAGSettings()
    dev_settings.debug = True
    dev_settings.log_level = "DEBUG"
    dev_settings.database_url = "sqlite:///./rag_dev.db"
    return dev_settings

def get_production_config() -> RAGSettings:
    """Get production configuration"""
    prod_settings = RAGSettings()
    prod_settings.debug = False
    prod_settings.log_level = "INFO"
    # Production settings should come from environment variables
    return prod_settings

def get_test_config() -> RAGSettings:
    """Get test configuration"""
    test_settings = RAGSettings()
    test_settings.debug = True
    test_settings.log_level = "DEBUG"
    test_settings.database_url = "sqlite:///:memory:"
    test_settings.cache_timeout = 60  # Shorter cache for testing
    return test_settings

# Configuration factory
def get_config(env: str = None) -> RAGSettings:
    """
    Get configuration based on environment
    
    Args:
        env: Environment name ('development', 'production', 'test')
        
    Returns:
        Configuration instance
    """
    if env is None:
        env = os.getenv("ENVIRONMENT", "development")
    
    config_map = {
        "development": get_development_config,
        "production": get_production_config,
        "test": get_test_config
    }
    
    config_func = config_map.get(env.lower(), get_development_config)
    return config_func()
