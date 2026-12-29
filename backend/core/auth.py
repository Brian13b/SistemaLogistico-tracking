"""Autenticación: JWT de usuarios para la API y clave propia para el servidor TCP."""
import os
import secrets

import jwt
from fastapi import HTTPException, Request
from fastapi.security.utils import get_authorization_scheme_param


def _bearer(request: Request) -> str:
    esquema, token = get_authorization_scheme_param(request.headers.get("authorization"))
    if esquema.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="No autenticado")
    return token


def permiso(request: Request):
    """/tracker/data: solo el servidor TCP. Resto: leer cualquier usuario, modificar solo administrador."""
    ingesta = request.url.path.rstrip("/").endswith("/tracker/data")
    secreto = os.getenv("TRACKER_API_KEY" if ingesta else "JWT_SECRET_KEY")
    if not secreto:
        raise HTTPException(status_code=503, detail="Autenticación del servicio sin configurar")
    token = _bearer(request)

    if ingesta:
        if not secrets.compare_digest(token.encode(), secreto.encode()):
            raise HTTPException(status_code=401, detail="Clave de dispositivo inválida")
        return

    try:
        datos = jwt.decode(token, secreto, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token inválido o vencido")
    if request.method not in ("GET", "HEAD") and datos.get("role") != "ADMINISTRADOR":
        raise HTTPException(status_code=403, detail="No tienes permiso para realizar esta acción")
