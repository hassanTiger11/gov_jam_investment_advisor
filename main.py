#!/usr/bin/env python3
"""
Main entry point for SDB Financial Advisor
This file imports and runs the FastAPI app from app.py
"""

from app import app

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
