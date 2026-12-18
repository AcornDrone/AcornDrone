from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent



class settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR/".env", extra="ignore")
    
    
    # App

    # Server
    
    
    # AI
    

    # Detection
    
    # Database
    DB_HOST: str
    DB_PORT: int = 1521
    DB_SERVICE: str = "localhost"
    DB_USER: str
    DB_PASSWORD: str
    JWT_SECRET: SecretStr
    JWT_EXPRIE_MIN: int = 60
    LOGIN_MAX_FAIL: int = 5
    
    @property
    def DB_DSN(self)-> str:
        return f"{self.DB_HOST}:{self.DB_PORT}/{self.DB_SERVICE0}"
    

settings = settings()

"""
from core.config import settings

settings.DB_HOST
settings.DB_PORT
settings.DB_USER
settings.DB_PASSWORD.get_secret_value()

"""