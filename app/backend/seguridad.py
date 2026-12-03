"""Autenticación con JWT y control de acceso por roles (RF-01, RNF-03)."""
import datetime as dt

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.backend import config
from app.backend.esquemas import Rol

_esquema_bearer = HTTPBearer(auto_error=False, description="Token devuelto por POST /api/auth/login")

# Quién puede usar cada ruta (columna «Rol» de la Tabla 5 del informe).
# El Analista hereda lo del usuario de consulta, así que está en las dos listas.
# El Administrador gestiona usuarios y respaldos (CU-02); aquí solo accede a las rutas «Todos».
TODOS = (Rol.admin, Rol.analista, Rol.consulta)
SOLO_ANALISTA = (Rol.analista,)


def verificar_clave(clave: str, hash_clave: str) -> bool:
    try:
        return bcrypt.checkpw(clave.encode("utf-8"), hash_clave.encode("utf-8"))
    except ValueError:  # bcrypt rechaza contraseñas de más de 72 bytes
        return False


def crear_token(correo: str, nombre: str, rol: Rol) -> str:
    ahora = dt.datetime.now(dt.timezone.utc)
    carga = {
        "sub": correo,
        "nombre": nombre,
        "rol": rol.value,
        "iat": ahora,
        "exp": ahora + dt.timedelta(minutes=config.MINUTOS_TOKEN),
    }
    return jwt.encode(carga, config.SECRET_KEY, algorithm=config.ALGORITMO_JWT)


def usuario_actual(credenciales: HTTPAuthorizationCredentials | None = Depends(_esquema_bearer)) -> dict:
    """Devuelve {'correo', 'nombre', 'rol'} del token, o responde 401."""
    cabecera = {"WWW-Authenticate": "Bearer"}
    if credenciales is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token de acceso", headers=cabecera)
    try:
        carga = jwt.decode(credenciales.credentials, config.SECRET_KEY, algorithms=[config.ALGORITMO_JWT])
        return {"correo": carga["sub"], "nombre": carga["nombre"], "rol": Rol(carga["rol"])}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "El token expiró; inicie sesión de nuevo", headers=cabecera)
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido", headers=cabecera)


def requiere_rol(*roles: Rol):
    """Dependencia de FastAPI: exige token válido y que el rol esté entre los permitidos."""

    def comprobar(usuario: dict = Depends(usuario_actual)) -> dict:
        if usuario["rol"] not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Su rol no tiene permiso para esta operación")
        return usuario

    return comprobar
