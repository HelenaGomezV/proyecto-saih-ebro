# 1. Imagen base: Linux ligero con Python 3.12 ya instalado
FROM python:3.12-slim

# 2. Ajustes de Python recomendados para contenedores
#    - no crear archivos .pyc
#    - mostrar los logs al instante (sin buffer)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Carpeta de trabajo dentro del contenedor
WORKDIR /code

# 4. Instalar dependencias (se copia primero solo requirements.txt
#    para aprovechar la caché de Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copiar el código y los datos
COPY app/ app/
COPY data/ data/

# 6. Seguridad: no ejecutar como administrador (root)
RUN useradd --create-home appuser
USER appuser

# 7. Puerto en el que escucha la API
EXPOSE 8000

# 8. Docker comprueba cada 30 s que la API responde en /health
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

# 9. Comando que arranca la API
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]