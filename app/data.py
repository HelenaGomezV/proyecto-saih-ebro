import json
from pathlib import Path

# Ruta al archivo de datos, calculada desde la ubicación de este archivo
DATA_FILE = Path(__file__).parent.parent / "data" / "signals.json"


def cargar_senales() -> dict[str, dict]:
    """Lee signals.json y devuelve un diccionario {id_señal: datos_señal}."""
    with open(DATA_FILE, encoding="utf-8") as f:
        lista = json.load(f)
    return {senal["id"]: senal for senal in lista}


# Se carga UNA vez, al arrancar la aplicación, y queda en memoria
SENALES: dict[str, dict] = cargar_senales()