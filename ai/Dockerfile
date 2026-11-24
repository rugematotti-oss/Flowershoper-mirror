# Image de l'API de recommandation (FastAPI)
FROM python:3.12-slim

WORKDIR /app

# Dépendances d'abord, pour profiter du cache Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code du package et scripts
COPY flowshopper_ai ./flowshopper_ai
COPY scripts ./scripts

# Les données et les modèles sont montés en volume par docker-compose
ENV AI_DATA_DIR=/data/raw \
    AI_MODELS_DIR=/app/models \
    AI_PORT=8000

EXPOSE 8000
CMD ["sh", "-c", "uvicorn flowshopper_ai.api.main:app --host 0.0.0.0 --port ${AI_PORT}"]
