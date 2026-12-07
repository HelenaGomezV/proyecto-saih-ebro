from fastapi import FastAPI

from app.data import SENALES

app = FastAPI(
    title="API SAIH Ebro",
    description="Servicio de datos de las señales hidrológicas de la cuenca del Ebro",
    version="1.0.0",
)


@app.get("/")
def inicio():
    return {
        "mensaje": "API SAIH Ebro funcionando",
        "total_senales": len(SENALES),
        "documentacion": "/docs",
    }