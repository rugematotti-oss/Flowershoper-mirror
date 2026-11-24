# Point d'entrée de l'API de recommandation : uvicorn flowshopper_ai.api.main:app

from fastapi import FastAPI

from flowshopper_ai import __version__
from flowshopper_ai.api.routes import router

app = FastAPI(title="Flowshopper AI API", version=__version__)

# Routes de recommandation (pas encore implémentées)
app.include_router(router)


# Vérification que le service répond
@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "ai", "version": __version__}
