import os
from pydantic import BaseSettings


class Settings(BaseSettings):
    DEBUG: str = os.environ.get('DEBUG', False)
    base_dir: str = os.path.dirname(os.path.dirname(__file__))
    API_URL =  os.environ.get('API_URL', 'http://localhost:8000') 

settings = Settings()