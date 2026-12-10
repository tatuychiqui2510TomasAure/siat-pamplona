"""POST /api/auth/login"""
from fastapi import APIRouter, HTTPException, status

from app.backend.servicios import demo
from app.backend import seguridad
from app.backend.config import MINUTOS_TOKEN
from app.backend.esquemas import LoginIn, Rol, TokenOut

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post("/login", response_model=TokenOut, summary="Iniciar sesión")
def login(datos: LoginIn):
    """Recibe correo y contraseña y devuelve el token JWT y el rol.

    El token se envía en las demás peticiones: `Authorization: Bearer <token>`.
    """
    # En modo real con base de datos, demo.USUARIOS son los usuarios activos de la tabla usuario.
    usuario = demo.USUARIOS.get(datos.correo.strip().lower())
    if usuario is None or not seguridad.verificar_clave(datos.clave, usuario["hash_clave"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Correo o contraseña incorrectos")
    rol = Rol(usuario["rol"])
    return TokenOut(
        access_token=seguridad.crear_token(usuario["correo"], usuario["nombre"], rol),
        rol=rol,
        nombre=usuario["nombre"],
        expira_en_min=MINUTOS_TOKEN,
    )
