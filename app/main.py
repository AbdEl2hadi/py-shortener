from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.internal.core.config import settings
from app.internal.core.db import engine
from app.internal.core.exceptions import register_exception_handlers
from app.internal.core.middleware import RequestContextMiddleware
from app.internal.modules.analytics.v1.router import router as analytics_router
from app.internal.modules.auth.v1.router import router as auth_router
from app.internal.modules.links.v1.public_router import router as public_links_router
from app.internal.modules.links.v1.router import router as links_router
from app.shared.deps import DB


# disposing the pool on shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: DB pool is created lazily on first connection
    yield
    # Shutdown: close all pooled asyncpg connections
    await engine.dispose()

app = FastAPI(lifespan=lifespan)

register_exception_handlers(app)

# middlewares
app.add_middleware(RequestContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Process-Time-Ms"],
)

#Routers :
app.include_router(auth_router)
app.include_router(links_router)
app.include_router(analytics_router)



@app.get("/")
def home():
    return {
        "message" : "hello , world!"
    }

@app.get("/health")
def health():
    return {
        "status" : "ok"
    }



@app.get("/health/db")
async def db_health(db : DB):
    return {
        "db_status" : "ok" if await db.scalar(text("SELECT 1")) == 1 else "error"
    }


app.include_router(public_links_router)

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.ENV == "DEV",
    )
