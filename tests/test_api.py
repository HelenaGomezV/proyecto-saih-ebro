import pytest
from fastapi.testclient import TestClient

from app.data import SENALES, cargar_senales
from app.main import app
from app.seguridad import API_KEY

client = TestClient(app)

# Cabecera con la API key, para los endpoints protegidos
CABECERA = {"X-API-Key": API_KEY}

# Una señal de ejemplo, válida, para las pruebas de crear/modificar/borrar
SENAL_NUEVA = {
    "id": "TEST001",
    "name": "CAUDAL RIO DE PRUEBA",
    "scope": "Río",
    "category": "Caudal río",
    "unit": "m³/s",
    "station_id": "T001",
    "station_name": "ESTACION PRUEBA",
    "hydro_zone_id": "H1",
    "hydro_zone_name": "Alto Ebro (M.I.)",
}


@pytest.fixture(autouse=True)
def datos_limpios():
    """Antes de CADA test, recarga los datos originales.
    Así un test que borra o modifica no afecta a los demás."""
    SENALES.clear()
    SENALES.update(cargar_senales())


# ---------- Sistema ----------

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "senales_cargadas": 3182}


# ---------- Listado: filtros y paginación ----------

def test_listado_por_defecto_devuelve_20():
    r = client.get("/v1/senales")
    assert r.status_code == 200
    datos = r.json()
    assert datos["total"] == 3182
    assert len(datos["items"]) == 20


def test_filtro_ambito_y_zona():
    r = client.get("/v1/senales", params={"ambito": "Embalse", "zona": "H7"})
    datos = r.json()
    assert datos["total"] == 15
    # todas las señales devueltas cumplen el filtro
    for s in datos["items"]:
        assert s["scope"] == "Embalse"
        assert s["hydro_zone_id"] == "H7"


def test_paginacion():
    pagina1 = client.get("/v1/senales", params={"skip": 0, "limit": 5}).json()["items"]
    pagina2 = client.get("/v1/senales", params={"skip": 5, "limit": 5}).json()["items"]
    assert len(pagina1) == 5
    assert len(pagina2) == 5
    # las dos páginas no comparten ninguna señal
    ids1 = {s["id"] for s in pagina1}
    ids2 = {s["id"] for s in pagina2}
    assert ids1.isdisjoint(ids2)


def test_limit_mayor_de_100_da_422():
    r = client.get("/v1/senales", params={"limit": 500})
    assert r.status_code == 422


# ---------- Detalle ----------

def test_detalle_existente():
    r = client.get("/v1/senales/A001L65QRIO1")
    assert r.status_code == 200
    assert r.json()["name"] == "CAUDAL EBRO EN MIRANDA"


def test_detalle_inexistente_da_404():
    r = client.get("/v1/senales/NOEXISTE")
    assert r.status_code == 404


def test_campos_internos_no_se_exponen():
    r = client.get("/v1/senales/A001L65QRIO1")
    assert "device_class" not in r.json()
    assert "has_forecast" not in r.json()


# ---------- Crear, actualizar, borrar ----------

def test_crear_senal():
    r = client.post("/v1/senales", json=SENAL_NUEVA, headers=CABECERA)
    assert r.status_code == 201
    assert client.get("/v1/senales/TEST001").status_code == 200


def test_crear_duplicada_da_409():
    client.post("/v1/senales", json=SENAL_NUEVA, headers=CABECERA)
    r = client.post("/v1/senales", json=SENAL_NUEVA, headers=CABECERA)
    assert r.status_code == 409


def test_crear_con_ambito_invalido_da_422():
    r = client.post("/v1/senales", json={**SENAL_NUEVA, "scope": "Mar"}, headers=CABECERA)
    assert r.status_code == 422


def test_put_incompleto_da_422():
    r = client.put("/v1/senales/A001L65QRIO1", json={"name": "SOLO NOMBRE"}, headers=CABECERA)
    assert r.status_code == 422


def test_patch_solo_cambia_lo_enviado():
    r = client.patch("/v1/senales/A001L65QRIO1", json={"unit": "l/s"}, headers=CABECERA)
    assert r.status_code == 200
    assert r.json()["unit"] == "l/s"
    assert r.json()["name"] == "CAUDAL EBRO EN MIRANDA"  # no ha cambiado


def test_borrar_senal():
    r = client.delete("/v1/senales/A001L65QRIO1", headers=CABECERA)
    assert r.status_code == 204
    assert client.get("/v1/senales/A001L65QRIO1").status_code == 404


# ---------- Seguridad: API key ----------

def test_crear_sin_api_key_da_401():
    r = client.post("/v1/senales", json=SENAL_NUEVA)
    assert r.status_code == 401


def test_borrar_con_api_key_incorrecta_da_401():
    r = client.delete("/v1/senales/A001L65QRIO1", headers={"X-API-Key": "mala"})
    assert r.status_code == 401
    # y la señal sigue existiendo
    assert client.get("/v1/senales/A001L65QRIO1").status_code == 200


def test_lectura_no_necesita_api_key():
    assert client.get("/v1/senales").status_code == 200