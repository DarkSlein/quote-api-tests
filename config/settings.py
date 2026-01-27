from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional

class Settings(BaseSettings):
    """Конфигурация приложения из .env файла"""
    
    # API настройки
    api_base_url: str = Field(default="http://localhost:8080", env="API_BASE_URL")
    api_timeout: float = Field(default=30.0, env="API_TIMEOUT")
    
    # База данных
    db_host: str = Field(default="localhost", env="DB_HOST")
    db_port: int = Field(default=5432, env="DB_PORT")
    db_name: str = Field(default="test_quotes", env="DB_NAME")
    db_user: str = Field(default="postgres", env="DB_USER")
    db_password: str = Field(default="postgres", env="DB_PASSWORD")
    db_pool_min: int = Field(default=1, env="DB_POOL_MIN")
    db_pool_max: int = Field(default=10, env="DB_POOL_MAX")
    
    # Тесты
    test_data_path: str = Field(default="./test_data", env="TEST_DATA_PATH")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# Глобальный инстанс настроек
settings = Settings()