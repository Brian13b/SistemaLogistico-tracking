import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # Configuración del servidor TCP
    TCP_HOST: str = os.getenv("TCP_HOST", "0.0.0.0")
    TCP_PORT: int = int(os.getenv("TCP_PORT", 5023))
    
    # Configuración del backend
    BACKEND_URL_TRACKING: str = os.getenv("BACKEND_URL_TRACKING", "http://localhost:8002/api/tracker/data")
    API_KEY: str = os.getenv("API_KEY", "")
    BACKEND_TIMEOUT: int = int(os.getenv("BACKEND_TIMEOUT", 5))
    
    # IMEI permitidos, separados por comas. Vacío = se aceptan todos
    ALLOWED_DEVICES: str = os.getenv("ALLOWED_DEVICES", "")

    @property
    def allowed_devices(self) -> list:
        limpio = self.ALLOWED_DEVICES.strip().strip("[]")
        return [d.strip().strip("\"'") for d in limpio.split(",") if d.strip()]

    # Configuración adicional
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    BUFFER_SIZE: int = int(os.getenv("BUFFER_SIZE", 1024))

    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
        
settings = Settings()