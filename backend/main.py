import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware
from core.auth import permiso
from core.database import engine, init_db
from routes import (tracker, vehiculo_routes as vehiculos, dispositivo_routes as dispositivos)
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Cargar variables de entorno
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(env_path)

app = FastAPI(
    title="Sistema de Seguimiento Vehicular",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir routers
app.include_router(tracker.router, prefix="/api", dependencies=[Depends(permiso)])
app.include_router(vehiculos.router, prefix="/api", dependencies=[Depends(permiso)])
app.include_router(dispositivos.router, prefix="/api", dependencies=[Depends(permiso)])

@app.on_event("startup")
async def startup_event():
    """Inicializar base de datos al arrancar"""
    try:
        await init_db()
        logger.info("Aplicación iniciada correctamente")
    except Exception as e:
        logger.error(f"Error al iniciar la aplicación: {e}")
        raise

@app.get("/health")
async def health_check():
    """Health check para el API Gateway: verifica también la base de datos."""
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unhealthy", "service": "tracking"})
    return {"status": "healthy", "service": "tracking"}
