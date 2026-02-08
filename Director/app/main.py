"""
VibeScript Director - FastAPI Main Application
Entry point for the Director backend service.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import cast, ingest, page, stream
from app.api.schemas import HealthResponse, ModelStatus
from app.config import get_settings
from app.core.database import close_db, init_db
from app.engines.model_manager import model_manager
from app.services.character import character_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting VibeScript Director...")
    
    # Ensure directories exist
    settings.ensure_directories()
    
    # Initialize database
    await init_db()
    logger.info("Database initialized")
    
    # Initialize characters in database
    await character_service.initialize_database()
    logger.info("Characters initialized")
    
    # Initialize orchestrator
    from app.graph.orchestrator import orchestrator
    orchestrator.initialize()
    logger.info("Orchestrator initialized")
    
    # Preload models in background to be ready for first request
    import asyncio
    from app.engines.model_manager import model_manager
    asyncio.create_task(model_manager.preload_all())
    
    logger.info(f"Server ready on http://{settings.host}:{settings.port}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down VibeScript Director...")
    
    # Unload all models
    model_manager.unload_all()
    
    # Close database
    await close_db()
    
    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="VibeScript Director",
    description="""
# VibeScript Director API

The mission-critical orchestrator that transforms PDFs into 
multisensory, cinematic experiences.

## Features

- **Smart Librarian**: Intelligent PDF parsing with noise filtering
- **Vibe-Check**: Automatic genre and mood detection
- **Auto-Casting**: Selects the perfect narrator from 12 premium characters
- **Multi-Modal Generation**: Parallel image and audio generation
- **Streaming Audio**: Real-time audio with word-level timestamps
- **Prefetch Buffer**: Zero-latency page transitions

## Quick Start

1. Upload a PDF using `POST /v1/ingest`
2. Get page content using `GET /v1/page/{book_id}/{page_num}`
3. Stream audio with `GET /v1/stream/{book_id}/{page_num}`
""",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handler for unhandled errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unhandled exceptions."""
    logger.exception(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.debug else "An error occurred",
            "code": "INTERNAL_ERROR"
        }
    )


# Include routers
app.include_router(ingest.router)
app.include_router(page.router)
app.include_router(cast.router)
app.include_router(stream.router)


# Mount static files for cache (images/audio)
cache_path = Path(settings.cache_dir)
if cache_path.exists():
    app.mount(
        "/cache",
        StaticFiles(directory=str(cache_path)),
        name="cache"
    )


# Health check endpoint
@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Health check",
    description="Check API health and model status."
)
async def health_check():
    """Check API health and model status."""
    
    model_status = model_manager.get_status()
    
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        models=[
            ModelStatus(
                name=m["name"],
                loaded=m["loaded"],
                device=m["device"],
                memory_mb=m.get("memory_mb")
            )
            for m in model_status
        ],
        gpu_available=model_manager.gpu_available,
        gpu_memory_free_mb=model_manager.get_gpu_memory_free() if model_manager.gpu_available else None
    )


@app.get(
    "/",
    tags=["System"],
    summary="API Info"
)
async def root():
    """Get API information."""
    return {
        "name": "VibeScript Director",
        "version": "1.0.0",
        "description": "Transform PDFs into cinematic experiences",
        "docs": "/docs",
        "health": "/health"
    }


# Entry point for running directly
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
