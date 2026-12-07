import os

from dotenv import load_dotenv
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

# Carga las variables del archivo .env (si existe) como variables de entorno
load_dotenv()

# La clave se lee de la variable de entorno API_KEY.
# Si no está definida, se usa una de desarrollo para poder probar en local.
API_KEY = os.getenv("API_KEY", "clave-desarrollo-123")

# Indica que la clave viaja en la cabecera HTTP "X-API-Key"
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def verificar_api_key(api_key: str | None = Security(api_key_header)) -> None:
    """Comprueba la API key. Si falta o es incorrecta, devuelve 401."""
    if api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key ausente o incorrecta",
        )