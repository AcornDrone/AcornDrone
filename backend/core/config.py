from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class settings(BaseSettings):
    # App

    # Server
    HOST: str
    PORT: int
    RELOAD: bool

    # Database
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD: SecretStr
    
    
    pass

settings = settings()

"""
from core.config import settings

settings.DB_HOST
settings.DB_PORT
settings.DB_USER
settings.DB_PASSWORD.get_secret_value()

"""