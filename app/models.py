from enum import Enum

from pydantic import BaseModel, Field


class Ambito(str, Enum):
    """Los 4 ámbitos posibles. Al ser un Enum, /docs muestra un desplegable."""
    rio = "Río"
    embalse = "Embalse"
    canal = "Canal"
    meteorologia = "Meteorología"


class SenalBase(BaseModel):
    """Campos comunes de una señal (todos menos el id). Lo usa el PUT."""
    name: str = Field(min_length=3, max_length=100, examples=["CAUDAL RIO EJEMPLO"])
    scope: Ambito
    category: str = Field(min_length=3, max_length=50, examples=["Caudal río"])
    unit: str = Field(min_length=1, max_length=10, examples=["m³/s"])
    station_id: str = Field(pattern=r"^[A-Z0-9]{2,10}$", examples=["A999"])
    station_name: str = Field(min_length=1, max_length=100, examples=["ESTACION EJEMPLO"])
    hydro_zone_id: str | None = Field(None, pattern=r"^H\d{1,2}$", examples=["H1"])
    hydro_zone_name: str | None = Field(None, max_length=100, examples=["Alto Ebro (M.I.)"])


class Senal(SenalBase):
    """Una señal completa, con su id. Se usa para crear (POST) y para responder."""
    id: str = Field(pattern=r"^[A-Z0-9]{4,20}$", examples=["A999L65QRIO1"])


class SenalPatch(BaseModel):
    """Para PATCH: todos los campos opcionales, solo se cambia lo que se envía."""
    name: str | None = Field(None, min_length=3, max_length=100)
    scope: Ambito | None = None
    category: str | None = Field(None, min_length=3, max_length=50)
    unit: str | None = Field(None, min_length=1, max_length=10)
    station_id: str | None = Field(None, pattern=r"^[A-Z0-9]{2,10}$")
    station_name: str | None = Field(None, min_length=1, max_length=100)
    hydro_zone_id: str | None = Field(None, pattern=r"^H\d{1,2}$")
    hydro_zone_name: str | None = Field(None, max_length=100)


class PaginaSenales(BaseModel):
    """Respuesta del listado: los resultados de la página + info de paginación."""
    total: int          # cuántas señales cumplen el filtro (en total)
    skip: int           # cuántas nos hemos saltado
    limit: int          # cuántas como máximo por página
    items: list[Senal]  # las señales de esta página


class Medicion(BaseModel):
    """Última medición de una señal, obtenida en tiempo real del SAIH Ebro."""
    senal_id: str
    nombre: str
    valor: float | None
    unidad: str | None
    fecha: str | None
    tendencia: str | None
    fuente: str = "SAIH Ebro (Open Data)"