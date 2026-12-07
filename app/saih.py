"""Cliente de la API Open Data del SAIH Ebro (fuente externa de mediciones)."""
import logging
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("saih")

SAIH_URL = "https://www.saihebro.com/datos/apiopendata"
TIMEOUT_SEGUNDOS = 10


class FuenteNoDisponible(Exception):
    """Se lanza cuando no se puede obtener el dato del SAIH, sea por lo que sea."""


def _a_numero(valor) -> float | None:
    """Convierte el valor recibido a número. Acepta '12,5' o '12.5'. Si no puede, None."""
    if valor is None:
        return None
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        return None


def obtener_medicion(senal_id: str) -> dict | None:
    """Pide al SAIH la última medición de una señal.

    Devuelve un diccionario con los datos, o None si el SAIH no tiene dato
    para esa señal. Lanza FuenteNoDisponible si el SAIH no responde bien.
    """
    api_key = os.getenv("SAIH_API_KEY")
    if not api_key:
        logger.error("SAIH_API_KEY no configurada: no se puede consultar el SAIH")
        raise FuenteNoDisponible("La clave de la API del SAIH no está configurada")

    params = {"senal": senal_id, "inicio": "", "apikey": api_key}

    try:
        respuesta = httpx.get(SAIH_URL, params=params, timeout=TIMEOUT_SEGUNDOS)
    except httpx.TimeoutException:
        logger.error("Timeout: el SAIH no respondió en %s s (señal %s)", TIMEOUT_SEGUNDOS, senal_id)
        raise FuenteNoDisponible("El SAIH Ebro no respondió a tiempo")
    except httpx.HTTPError as error:
        logger.error("Error de conexión con el SAIH (señal %s): %s", senal_id, error)
        raise FuenteNoDisponible("No se pudo conectar con el SAIH Ebro")

    if respuesta.status_code != 200:
        logger.error("El SAIH respondió HTTP %s (señal %s)", respuesta.status_code, senal_id)
        raise FuenteNoDisponible(f"El SAIH Ebro respondió con error {respuesta.status_code}")

    try:
        datos = respuesta.json()
    except ValueError:
        logger.error("El SAIH devolvió una respuesta que no es JSON (señal %s)", senal_id)
        raise FuenteNoDisponible("El SAIH Ebro devolvió una respuesta no válida")

    if not isinstance(datos, list):
        logger.error("Formato inesperado del SAIH (señal %s): %r", senal_id, datos)
        raise FuenteNoDisponible("El SAIH Ebro devolvió un formato inesperado")

    for item in datos:
        if item.get("senal") == senal_id:
            logger.info("Medición obtenida del SAIH para %s", senal_id)
            return {
                "valor": _a_numero(item.get("valor")),
                "unidad": item.get("unidades"),
                "fecha": item.get("fecha"),
                "tendencia": item.get("tendencia"),
            }

    logger.warning("El SAIH no devolvió datos para la señal %s", senal_id)
    return None