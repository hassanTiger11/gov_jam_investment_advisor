"""
SDB Financial Advisor - Main FastAPI Application
Clean, organized FastAPI application
"""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from api.routes import router
from services.advisor import SDBFinancialAdvisor


# Global advisor instance
advisor_instance = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global advisor_instance
    try:
        # Initialize the advisor on startup
        print("🚀 Initializing SDB Financial Advisor...")
        advisor_instance = SDBFinancialAdvisor()
        print("✅ Advisor initialized successfully")
        yield
    except Exception as e:
        print(f"❌ Failed to initialize advisor: {str(e)}")
        raise
    finally:
        print("🔄 Shutting down advisor...")


# Create FastAPI app
app = FastAPI(
    title="SDB Financial Advisor API",
    description="AI-powered financial advisor for Saudi Development Bank products and services",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "Endpoint not found"}
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
