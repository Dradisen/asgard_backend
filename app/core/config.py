import os
from pydantic import BaseSettings


class Settings(BaseSettings):
    API_V1_STR: str = '/api/v1'
    DEBUG: str = os.environ.get('DEBUG', False)
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    API_URL = os.environ.get('API_URL', 'http://localhost:8000') 

    DATABASE_URL = os.environ.get('DATABASE_URL', "postgresql://asgard:UCCu85PM@postgres/asgard_db")
    
settings = Settings()