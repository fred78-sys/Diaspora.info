import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.config import settings
from app.database import engine
from app.schemas import HealthResponse
from app.routes import router

logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
production = settings.app_env.lower() == "production"
app = FastAPI(title=settings.app_name, version="1.0.0",
    description="Editorially governed news and entertainment platform API.",
    docs_url=None if production else "/docs",
    redoc_url=None if production else "/redoc",
    openapi_url=None if production else "/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
    allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"])

@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    path = request.url.path
    if path.startswith((f"{settings.api_v1_prefix}/admin", f"{settings.api_v1_prefix}/auth", f"{settings.api_v1_prefix}/newsletter")):
        response.headers["Cache-Control"] = "no-store"
    elif response.status_code in {404, 410}:
        response.headers["Cache-Control"] = "no-store"
    elif path.startswith((f"{settings.api_v1_prefix}/articles", f"{settings.api_v1_prefix}/search", f"{settings.api_v1_prefix}/categories", f"{settings.api_v1_prefix}/counties", f"{settings.api_v1_prefix}/trending")):
        response.headers["Cache-Control"] = "public, max-age=30, stale-while-revalidate=60"
    if settings.app_env.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
app.include_router(router, prefix=settings.api_v1_prefix, tags=["platform"])

@app.get("/health", response_model=HealthResponse, tags=["operations"])
def health():
    return {"status": "ok", "service": "diaspora-talk-api"}

@app.get("/ready", tags=["operations"])
def readiness():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ready"}
