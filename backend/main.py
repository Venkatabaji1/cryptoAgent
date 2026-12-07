import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

from database import init_db
from middleware.setup import register_middlewares
from routers.analysis_router import router as analysis_router
from routers.auth_router import router as auth_router
from routers.rag_router import router as rag_router
from routers.reports_router import router as reports_router

# Load .env from project root if present
ROOT_ENV = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ROOT_ENV)

init_db()

app = FastAPI(title="Crypto Analysis Multi-Agent & RAG API", version="1.0.0")
register_middlewares(app)


def _is_key_set(name: str) -> bool:
    val = os.getenv(name, "").strip()
    return bool(val and not val.startswith("your_"))


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "keys": {
            "groq": _is_key_set("GROQ_API_KEY"),
            "exa": _is_key_set("EXA_API_KEY"),
            "alpha_vantage": _is_key_set("ALPHA_VANTAGE_API_KEY"),
        },
        "model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
    }


app.include_router(auth_router)
app.include_router(analysis_router)
app.include_router(reports_router)
app.include_router(rag_router)
