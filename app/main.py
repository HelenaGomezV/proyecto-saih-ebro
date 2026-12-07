from fastapi import Depends, FastAPI, HTTPException, Query, status

from app.data import SENALES
from app.models import Ambito, PaginaSenales, Senal, SenalBase, SenalPatch
from app.seguridad import verificar_api_key

app = FastAPI(
    title="API SAIH Ebro",
    description="Servicio de datos de las señales hidrológicas de la cuenca del Ebro",
    version="1.0.0",
)

RESPUESTA_404 = {404: {"description": "Señal no encontrada"}}
RESPUESTA_401 = {401: {"description": "API key ausente o incorrecta"}}
PROTEGIDO = [Depends(verificar_api_key)]


def buscar_o_404(senal_id: str) -> dict:
    """Devuelve la señal si existe; si no, lanza un 404. La usan varios endpoints."""
    senal = SENALES.get(senal_id.upper())
    if senal is None:
        raise HTTPException(status_code=404, detail=f"Señal '{senal_id}' no encontrada")
    return senal


@app.get("/")
def inicio():
    return {
        "mensaje": "API SAIH Ebro funcionando",
        "total_senales": len(SENALES),
        "documentacion": "/docs",
    }


@app.get("/health", tags=["Sistema"])
def health():
    """Comprueba que el servicio está vivo y con datos cargados."""
    return {"status": "ok", "senales_cargadas": len(SENALES)}


# ---------- LEER ----------

@app.get("/v1/senales", response_model=PaginaSenales, tags=["Señales"])
def listar_senales(
    ambito: Ambito | None = None,
    categoria: str | None = None,
    zona: str | None = Query(None, description="ID de zona hidrológica, ej. H1"),
    estacion: str | None = Query(None, description="ID de estación, ej. A001"),
    buscar: str | None = Query(None, description="Texto a buscar en el nombre"),
    skip: int = Query(0, ge=0, description="Cuántos resultados saltarse"),
    limit: int = Query(20, ge=1, le=100, description="Máximo por página (1-100)"),
):
    """Lista señales con filtros opcionales y paginación."""
    resultados = list(SENALES.values())

    if ambito:
        resultados = [s for s in resultados if s["scope"] == ambito.value]
    if categoria:
        resultados = [s for s in resultados if s["category"].lower() == categoria.lower()]
    if zona:
        resultados = [s for s in resultados if s.get("hydro_zone_id") == zona.upper()]
    if estacion:
        resultados = [s for s in resultados if s["station_id"] == estacion.upper()]
    if buscar:
        resultados = [s for s in resultados if buscar.lower() in s["name"].lower()]

    total = len(resultados)
    pagina = resultados[skip : skip + limit]
    return {"total": total, "skip": skip, "limit": limit, "items": pagina}


@app.get("/v1/senales/{senal_id}", response_model=Senal, tags=["Señales"], responses=RESPUESTA_404)
def obtener_senal(senal_id: str):
    """Devuelve una señal por su ID, o 404 si no existe."""
    return buscar_o_404(senal_id)


# ---------- CREAR ----------

@app.post(
    "/v1/senales",
    response_model=Senal,
    status_code=status.HTTP_201_CREATED,
    tags=["Señales"],
    responses={409: {"description": "Ya existe una señal con ese ID"}, **RESPUESTA_401},
    dependencies=PROTEGIDO,
)
def crear_senal(senal: Senal):
    """Crea una señal nueva. Devuelve 409 si el ID ya existe."""
    if senal.id in SENALES:
        raise HTTPException(status_code=409, detail=f"Ya existe la señal '{senal.id}'")
    SENALES[senal.id] = senal.model_dump()
    return SENALES[senal.id]


# ---------- ACTUALIZAR (completa) ----------

@app.put(
    "/v1/senales/{senal_id}",
    response_model=Senal,
    tags=["Señales"],
    responses={**RESPUESTA_404, **RESPUESTA_401},
    dependencies=PROTEGIDO,
)
def reemplazar_senal(senal_id: str, datos: SenalBase):
    """Reemplaza TODOS los campos de una señal existente."""
    senal_id = senal_id.upper()
    buscar_o_404(senal_id)
    SENALES[senal_id] = {"id": senal_id, **datos.model_dump()}
    return SENALES[senal_id]


# ---------- ACTUALIZAR (parcial) ----------

@app.patch(
    "/v1/senales/{senal_id}",
    response_model=Senal,
    tags=["Señales"],
    responses={**RESPUESTA_404, **RESPUESTA_401},
    dependencies=PROTEGIDO,
)
def modificar_senal(senal_id: str, cambios: SenalPatch):
    """Modifica SOLO los campos que se envían."""
    senal = buscar_o_404(senal_id)
    senal.update(cambios.model_dump(exclude_none=True))
    return senal


# ---------- BORRAR ----------

@app.delete(
    "/v1/senales/{senal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Señales"],
    responses={**RESPUESTA_404, **RESPUESTA_401},
    dependencies=PROTEGIDO,
)
def borrar_senal(senal_id: str):
    """Elimina una señal. Devuelve 204 (sin contenido) si va bien."""
    buscar_o_404(senal_id)
    del SENALES[senal_id.upper()]