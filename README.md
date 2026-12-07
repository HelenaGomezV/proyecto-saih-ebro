# API SAIH Ebro

API REST construida con **FastAPI** que expone el catálogo de señales hidrológicas del **SAIH Ebro** (Sistema Automático de Información Hidrológica de la Confederación Hidrográfica del Ebro): **3.182 sensores** de ríos, embalses, canales y meteorología, repartidos en **1.279 estaciones** de la cuenca del Ebro. Además, consulta **en tiempo real** la API Open Data del SAIH para obtener la última medición de cada sensor.

> Proyecto final del módulo *APIs y Servicios de Datos* — Máster en Data Engineering, MLOps & Arquitectura Cloud (pontIA).

## Funcionalidades

- Listado de señales con **filtros** (ámbito, categoría, zona, estación, texto) y **paginación**
- Detalle de una señal por ID, con **404** si no existe
- **Crear, reemplazar (PUT), modificar (PATCH) y eliminar** señales
- **Validación** de datos con Pydantic (**422** ante datos inválidos)
- Endpoints de escritura protegidos con **API key** (**401** sin clave válida)
- **Mediciones en tiempo real** desde la API del SAIH Ebro, con **503 + logging** si la fuente externa falla
- Endpoint **`/health`** para monitorización
- **23 tests** automáticos con `pytest` + `TestClient`
- **Dockerfile** propio con `HEALTHCHECK`
- Documentación interactiva en **`/docs`**

## Requisitos del proyecto

| Requisito | Cumplido |
|---|---|
| Datos de una fuente real | ✅ Catálogo de señales del SAIH Ebro + API Open Data |
| API FastAPI con listado, filtro y paginación | ✅ `GET /v1/senales` |
| Detalle por ID con 404 | ✅ `GET /v1/senales/{id}` |
| Crear, actualizar (completa y parcial) y eliminar | ✅ POST, PUT, PATCH, DELETE |
| Versionado `/v1/` y `response_model` | ✅ |
| Validación con Pydantic (422) | ✅ |
| Endpoint `/health` | ✅ |
| README con instrucciones para ejecutar en local | ✅ |
| Capturas que acreditan el funcionamiento | ✅ Ver sección Capturas |
| **Extra:** API key en endpoints | ✅ POST, PUT, PATCH, DELETE (401) |
| **Extra:** test con pytest + TestClient | ✅ 23 tests |
| **Extra:** manejo de caída de la fuente externa (503 + logging) | ✅ `GET /v1/senales/{id}/medicion` |
| **Extra:** Dockerfile propio | ✅ Con `HEALTHCHECK` y usuario sin privilegios |

## Fuente de datos

- **Catálogo:** señales del SAIH Ebro (Confederación Hidrográfica del Ebro), obtenidas del repositorio [vmasmitja/ha-saih-ebro](https://github.com/vmasmitja/ha-saih-ebro) (`signals.json`).
- **Mediciones en tiempo real:** API Open Data del SAIH Ebro (`https://www.saihebro.com/datos/apiopendata`). Requiere una clave personal, que se solicita en [saihebro.com](https://www.saihebro.com/usuarios/registro).
- **Contenido:** cada registro es una señal (sensor) con identificador, nombre, ámbito, categoría, unidad, estación y zona hidrológica.

| Ámbito | Señales | Qué mide |
|---|---|---|
| Meteorología | 1.311 | Precipitación, temperatura, viento, insolación, nieve |
| Canal | 1.066 | Nivel y caudal de canales, nivel piezométrico |
| Río | 555 | Nivel (m) y caudal (m³/s) |
| Embalse | 250 | Nivel (msnm), volumen (hm³) y % de llenado |

**Calidad del dato:**
- El **35 %** de las señales (1.120, la mayoría históricas) no tienen zona hidrológica → esos campos son **opcionales** en el modelo.
- 25 señales tienen un nombre de estación de un solo carácter → las reglas de validación se ajustaron a los datos reales.
- Los campos `device_class`, `has_forecast` y `zone` **no se exponen**, porque no aportan información o están incompletos.

## 🔌 Endpoints

| Método | Ruta | Descripción | 🔒 | Códigos |
|---|---|---|---|---|
| GET | `/health` | Estado del servicio | | 200 |
| GET | `/v1/senales` | Listado con filtros y paginación | | 200, 422 |
| GET | `/v1/senales/{id}` | Detalle de una señal | | 200, 404 |
| GET | `/v1/senales/{id}/medicion` | Última medición en tiempo real (SAIH Ebro) | | 200, 404, 503 |
| POST | `/v1/senales` | Crear una señal | ✅ | 201, 401, 409, 422 |
| PUT | `/v1/senales/{id}` | Reemplazar una señal completa | ✅ | 200, 401, 404, 422 |
| PATCH | `/v1/senales/{id}` | Modificar algunos campos | ✅ | 200, 401, 404, 422 |
| DELETE | `/v1/senales/{id}` | Eliminar una señal | ✅ | 204, 401, 404 |

**Parámetros del listado:**

| Parámetro | Descripción | Ejemplo |
|---|---|---|
| `ambito` | Río, Embalse, Canal o Meteorología | `Embalse` |
| `categoria` | Tipo de medida | `Caudal río` |
| `zona` | Zona hidrológica (H1–H22) | `H7` |
| `estacion` | ID de estación | `A001` |
| `buscar` | Texto contenido en el nombre | `zaragoza` |
| `skip` | Resultados a saltar (≥ 0) | `0` |
| `limit` | Resultados por página (1–100, por defecto 20) | `20` |

> Los cambios (crear, modificar, borrar) se guardan **en memoria**: al reiniciar el servidor se vuelve a cargar el dataset original.

## Mediciones en tiempo real y tolerancia a fallos

`GET /v1/senales/{id}/medicion` consulta **en directo** la API Open Data del SAIH Ebro y devuelve el último valor del sensor (valor, unidad, fecha y tendencia).

Si la fuente externa falla, la API **no se rompe**: responde **503 Service Unavailable** con un mensaje claro y **registra el motivo en el log** (fecha, nivel, origen y mensaje). Se contemplan estos casos:

| Situación | Respuesta | Log |
|---|---|---|
| `SAIH_API_KEY` no configurada | 503 | ERROR |
| El SAIH no responde en 10 s (timeout) | 503 | ERROR |
| No se puede conectar con el SAIH | 503 | ERROR |
| El SAIH responde con un error HTTP | 503 | ERROR |
| El SAIH devuelve un formato no válido | 503 | ERROR |
| El SAIH no tiene datos de esa señal | 404 | WARNING |
| La señal no existe en el catálogo | 404 | — |

Ejemplo de línea de log:
```
2026-12-07 11:40:12,345 | ERROR | saih | SAIH_API_KEY no configurada: no se puede consultar el SAIH
```

## Seguridad

Los endpoints que **modifican datos** (POST, PUT, PATCH, DELETE) requieren una API key en la cabecera HTTP `X-API-Key`. Sin ella, o si es incorrecta, responden **401 Unauthorized**. Los endpoints de lectura (GET) son públicos.

Para probarlos en `/docs`: pulsa **Authorize**, introduce tu clave y pulsa **Authorize**.

## Configuración

La configuración se lee de **variables de entorno**, cargadas desde un archivo `.env` con `python-dotenv`.

| Variable | Descripción | Obligatoria |
|---|---|---|
| `API_KEY` | Clave para los endpoints de escritura | No (por defecto: `clave-desarrollo-123`, **solo para desarrollo**) |
| `SAIH_API_KEY` | Clave de la API Open Data del SAIH Ebro | No (sin ella, `/medicion` responde 503) |

- **`.env.example`** → plantilla con los nombres de las variables. **Sí** está en el repositorio.
- **`.env`** → tus valores reales. **No** se sube nunca (está en `.gitignore` y `.dockerignore`).

> Nunca subas el archivo `.env` al repositorio: contiene claves privadas.

## Cómo ejecutarlo en local

**Requisitos:** Python 3.12 y Git.

**1. Clonar el repositorio**
```bash
git clone https://github.com/HelenaGomezV/proyecto-saih-ebro.git
cd proyecto-saih-ebro
```

**2. Crear y activar el entorno virtual**
```bash
python3 -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
```

**3. Instalar dependencias**
```bash
pip install -r requirements.txt
```

**4. Configurar las variables de entorno**

Copia la plantilla para crear tu archivo `.env`:
```bash
cp .env.example .env             # En Windows: copy .env.example .env
```

Abre `.env` y define tu propia clave (cualquier texto que elijas):
```bash
API_KEY=una-clave-segura-inventada
SAIH_API_KEY=
```

> Si te saltas este paso, la API funciona igualmente con la clave de desarrollo `clave-desarrollo-123`.

**5. Arrancar el servidor**
```bash
uvicorn app.main:app --reload
```

**6. Abrir la documentación interactiva:** 👉 http://127.0.0.1:8000/docs

## 🐳 Ejecutar con Docker

**Requisito:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado y abierto.

```bash
# 1. Construir la imagen
docker build -t saih-ebro-api .

# 2. Arrancar el contenedor (las variables se leen de .env, que NO se copia a la imagen)
docker run -d --name saih-api -p 8000:8000 --env-file .env saih-ebro-api

# 3. Comprobar el estado (pasa a "healthy" tras ~30 s gracias al HEALTHCHECK sobre /health)
docker ps

# 4. Ver los logs
docker logs saih-api

# 5. Parar y eliminar
docker stop saih-api && docker rm saih-api
```

Características del `Dockerfile`:
- Imagen base ligera `python:3.12-slim`
- Instalación de dependencias en una capa separada, para aprovechar la caché
- Ejecución con un usuario sin privilegios (no root)
- `HEALTHCHECK` que vigila el endpoint `/health`
- Las claves **no** se incluyen en la imagen: se pasan al arrancar con `--env-file`

## Ejemplos de uso

```bash
# Estado del servicio
curl "http://127.0.0.1:8000/health"

# Embalses de la zona del Segre (H7)
curl "http://127.0.0.1:8000/v1/senales?ambito=Embalse&zona=H7"

# Segunda página de 10 caudales de río
curl "http://127.0.0.1:8000/v1/senales?categoria=Caudal%20río&skip=10&limit=10"

# Detalle de una señal
curl "http://127.0.0.1:8000/v1/senales/A001L65QRIO1"

# Última medición en tiempo real del caudal del Ebro en Miranda
curl "http://127.0.0.1:8000/v1/senales/A001L65QRIO1/medicion"

# Modificar la unidad de una señal (requiere API key)
curl -X PATCH "http://127.0.0.1:8000/v1/senales/A001L65QRIO1" \
  -H "X-API-Key: TU_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"unit": "l/s"}'
```

## Tests

```bash
python -m pytest -v
```

23 tests con `pytest` + `TestClient` que cubren:

- `/health`
- Filtros y paginación
- Errores **404**, **409**, **422** (en parámetros y en el cuerpo) y **401**
- Crear, reemplazar, modificar y borrar
- Que los campos internos no se exponen
- Que la lectura es pública y la escritura exige API key
- Mediciones en tiempo real: respuesta correcta, y **503** ante falta de clave, caída, timeout o error HTTP del SAIH, comprobando además que el error **queda registrado en el log**

Cada test se ejecuta sobre una copia limpia de los datos, así que los tests son independientes entre sí. Las llamadas al SAIH se **simulan** con `monkeypatch`, de modo que los tests no dependen de internet.

## Estructura del proyecto

```
proyecto-saih-ebro/
├── app/
│   ├── main.py         # Endpoints de la API
│   ├── models.py       # Modelos Pydantic (validación)
│   ├── data.py         # Carga del dataset
│   ├── seguridad.py    # Verificación de la API key
│   └── saih.py         # Cliente de la API del SAIH (503 + logging)
├── data/
│   └── signals.json    # Dataset SAIH Ebro
├── tests/
│   └── test_api.py     # Tests con pytest
├── capturas/           # Evidencias de funcionamiento
├── .env.example        # Plantilla de variables de entorno
├── .gitignore
├── .dockerignore
├── Dockerfile
├── requirements.txt
└── README.md
```

## 🛠️ Tecnologías

- **FastAPI**: framework de la API
- **Pydantic**: validación de datos
- **Uvicorn**: servidor ASGI
- **httpx**: cliente HTTP para consumir la API del SAIH
- **python-dotenv**: carga de variables de entorno
- **logging**: registro de errores de la fuente externa
- **pytest** + **TestClient**: tests
- **Docker**: contenedorización

## Capturas de funcionamiento

**Documentación `/docs`**
![docs](capturas/01-docs.png)

**Listado con filtro**
![listado](capturas/02-listado-filtro.png)

**Error 404: señal inexistente**
![404](capturas/03-error-404.png)

**Error 422: validación**
![422](capturas/04-error-422.png)

**Creación de una señal (201)**
![post](capturas/05-post-201.png)

**Health check**
![health](capturas/06-health.png)

**Tests**
![tests](capturas/07-tests.png)

**Error 401: sin API key**
![401](capturas/08-error-401.png)

**Error 503: fuente externa no disponible**
![503](capturas/09-error-503.png)

**Logging del error**
![logging](capturas/10-logging.png)

**Contenedor Docker en estado healthy**
![docker](capturas/11-docker.png)

## Autora

**Helena Gómez** — [@HelenaGomezV](https://github.com/HelenaGomezV)