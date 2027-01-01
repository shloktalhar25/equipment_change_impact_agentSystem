# using this file to expose fastapi through vercel recognised entry point
from src.api.main import app

@app.get("/")
def root():
    return {
        "message": "ImpactTrace API is running",
        "status": "healthy"
    }

