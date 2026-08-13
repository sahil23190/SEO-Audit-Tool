from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import audit, audits, gsc, health, keywords
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Sanddex SEO Auditor API",
    version="0.1.0",
    description="Backend for the Sanddex AI SEO Audit platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(audit.router)
app.include_router(audits.router)
app.include_router(gsc.router)
app.include_router(keywords.router)
