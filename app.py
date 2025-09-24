#!/usr/bin/env python3
"""
SDB Financial Advisor API
FastAPI application with ChatGPT-like interface
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Suppress Google API warnings
os.environ['GLOG_minloglevel'] = '2'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import our SDB advisor
#from sdb_advisor import SDBFinancialAdvisor
# Import our SDB advisor - FREE VERSION
from sdb_advisor_free import SDBFinancialAdvisor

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

# Note: No static files needed - templates have inline CSS/JS

# Setup templates
templates = Jinja2Templates(directory="templates")

# Pydantic models
class ChatMessage(BaseModel):
    message: str = Field(..., description="User message", min_length=1, max_length=1000)
    session_id: Optional[str] = Field(None, description="Session ID for conversation tracking")

class ChatResponse(BaseModel):
    response: str = Field(..., description="AI advisor response")
    session_id: str = Field(..., description="Session ID")
    timestamp: datetime = Field(default_factory=datetime.now)
    products_mentioned: List[Dict[str, Any]] = Field(default_factory=list)
    faq_items: List[Dict[str, Any]] = Field(default_factory=list)

class ProductSearchRequest(BaseModel):
    query: str = Field(..., description="Search query", min_length=1, max_length=500)
    category: Optional[str] = Field(None, description="Product category filter")
    limit: int = Field(5, description="Maximum number of results", ge=1, le=20)

class ProductSearchResponse(BaseModel):
    products: List[Dict[str, Any]] = Field(..., description="Found products")
    total_count: int = Field(..., description="Total number of products found")
    query: str = Field(..., description="Original search query")

class FAQSearchRequest(BaseModel):
    query: str = Field(..., description="FAQ search query", min_length=1, max_length=500)
    category: Optional[str] = Field(None, description="FAQ category filter")
    limit: int = Field(5, description="Maximum number of results", ge=1, le=10)

class FAQSearchResponse(BaseModel):
    faq_items: List[Dict[str, Any]] = Field(..., description="Found FAQ items")
    total_count: int = Field(..., description="Total number of FAQ items found")
    query: str = Field(..., description="Original search query")

class HealthResponse(BaseModel):
    status: str = Field(..., description="API status")
    advisor_status: str = Field(..., description="Advisor status")
    timestamp: datetime = Field(default_factory=datetime.now)
    database_status: str = Field(..., description="Database status")

# Dependency to get advisor instance
def get_advisor() -> SDBFinancialAdvisor:
    if advisor_instance is None:
        raise HTTPException(status_code=503, detail="Advisor not initialized")
    return advisor_instance

# API Endpoints

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root endpoint - redirect to chat interface"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/chat", response_class=HTMLResponse)
async def chat_interface(request: Request):
    """Chat interface endpoint"""
    return templates.TemplateResponse("chat.html", {"request": request})

@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    try:
        advisor = get_advisor()
        db_status = "connected" if advisor.db else "disconnected"
        advisor_status = "ready" if advisor.model else "not_ready"
        
        return HealthResponse(
            status="healthy",
            advisor_status=advisor_status,
            database_status=db_status
        )
    except Exception as e:
        return HealthResponse(
            status="unhealthy",
            advisor_status="error",
            database_status="error"
        )

@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_advisor(
    message: ChatMessage,
    advisor: SDBFinancialAdvisor = Depends(get_advisor)
):
    """Chat with the SDB financial advisor"""
    try:
        # Generate response
        response = advisor.chat(message.message)
        
        # Extract mentioned products and FAQ items
        products_mentioned = []
        faq_items = []
        
        # Search for relevant products mentioned in the conversation
        try:
            relevant_products = advisor.db.search_products(message.message, limit=3)
            products_mentioned = [
                {
                    "id": p.get("product_id"),
                    "name": p.get("name_en", p.get("name_ar")),
                    "category": p.get("category"),
                    "description": p.get("description_en", p.get("description_ar"))[:200] + "..." if len(p.get("description_en", p.get("description_ar", ""))) > 200 else p.get("description_en", p.get("description_ar", "")),
                    "application_url": p.get("application_url", ""),
                    "eligibility": p.get("eligibility", {}),
                    "financial_terms": p.get("financial_terms", {})
                }
                for p in relevant_products
            ]
        except Exception as e:
            print(f"Error extracting products: {e}")
        
        # Search for relevant FAQ items
        try:
            relevant_faq = advisor.db.search_faq(message.message, limit=2)
            faq_items = [
                {
                    "question": f.get("question_en", f.get("question_ar")),
                    "answer": f.get("answer_en", f.get("answer_ar"))[:150] + "..." if len(f.get("answer_en", f.get("answer_ar", ""))) > 150 else f.get("answer_en", f.get("answer_ar", "")),
                    "category": f.get("category")
                }
                for f in relevant_faq
            ]
        except Exception as e:
            print(f"Error extracting FAQ: {e}")
        
        # Generate session ID if not provided
        session_id = message.session_id or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return ChatResponse(
            response=response,
            session_id=session_id,
            products_mentioned=products_mentioned,
            faq_items=faq_items
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@app.post("/api/products/search", response_model=ProductSearchResponse)
async def search_products(
    search_request: ProductSearchRequest,
    advisor: SDBFinancialAdvisor = Depends(get_advisor)
):
    """Search for SDB products"""
    try:
        products = advisor.db.search_products(
            search_request.query, 
            limit=search_request.limit
        )
        
        # Filter by category if specified
        if search_request.category:
            products = [p for p in products if p.get("category") == search_request.category]
        
        # Format products for response
        formatted_products = []
        for product in products:
            formatted_products.append({
                "id": product.get("product_id"),
                "name_ar": product.get("name_ar"),
                "name_en": product.get("name_en"),
                "category": product.get("category"),
                "subcategory": product.get("subcategory"),
                "description_ar": product.get("description_ar"),
                "description_en": product.get("description_en"),
                "target_audience": product.get("target_audience"),
                "application_url": product.get("application_url"),
                "eligibility": product.get("eligibility", {}),
                "financial_terms": product.get("financial_terms", {})
            })
        
        return ProductSearchResponse(
            products=formatted_products,
            total_count=len(formatted_products),
            query=search_request.query
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching products: {str(e)}")

@app.get("/api/products/categories")
async def get_product_categories(advisor: SDBFinancialAdvisor = Depends(get_advisor)):
    """Get all available product categories"""
    try:
        categories = advisor.db.get_categories()
        return {"categories": categories}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting categories: {str(e)}")

@app.get("/api/products/{product_id}")
async def get_product_by_id(
    product_id: str,
    advisor: SDBFinancialAdvisor = Depends(get_advisor)
):
    """Get detailed information about a specific product"""
    try:
        product = advisor.db.get_product_by_id(product_id)
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")
        
        return {
            "id": product.get("product_id"),
            "name_ar": product.get("name_ar"),
            "name_en": product.get("name_en"),
            "category": product.get("category"),
            "subcategory": product.get("subcategory"),
            "description_ar": product.get("description_ar"),
            "description_en": product.get("description_en"),
            "target_audience": product.get("target_audience"),
            "application_url": product.get("application_url"),
            "eligibility": product.get("eligibility", {}),
            "financial_terms": product.get("financial_terms", {})
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting product: {str(e)}")

@app.post("/api/faq/search", response_model=FAQSearchResponse)
async def search_faq(
    search_request: FAQSearchRequest,
    advisor: SDBFinancialAdvisor = Depends(get_advisor)
):
    """Search FAQ items"""
    try:
        faq_items = advisor.db.search_faq(
            search_request.query,
            limit=search_request.limit
        )
        
        # Filter by category if specified
        if search_request.category:
            faq_items = [f for f in faq_items if f.get("category") == search_request.category]
        
        return FAQSearchResponse(
            faq_items=faq_items,
            total_count=len(faq_items),
            query=search_request.query
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching FAQ: {str(e)}")

@app.get("/api/stats")
async def get_api_stats(advisor: SDBFinancialAdvisor = Depends(get_advisor)):
    """Get API and database statistics"""
    try:
        categories = advisor.db.get_categories()
        total_products = sum(cat.get("product_count", 0) for cat in categories)
        
        return {
            "total_products": total_products,
            "categories": len(categories),
            "advisor_status": "ready" if advisor.model else "not_ready",
            "database_status": "connected" if advisor.db else "disconnected"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting stats: {str(e)}")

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
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
