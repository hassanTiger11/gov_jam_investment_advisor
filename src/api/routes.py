"""
FastAPI routes for SDB Financial Advisor
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from typing import List, Dict, Any

from models.schemas import (
    ChatMessage, ChatResponse, ProductSearchRequest, ProductSearchResponse,
    FAQSearchRequest, FAQSearchResponse, HealthResponse
)
from services.advisor import SDBFinancialAdvisor
from services.database import SDBDatabase

# Create router
router = APIRouter()

# Setup templates
import os
# Get the project root directory (two levels up from this file)
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
templates_dir = os.path.join(project_root, "templates")
templates = Jinja2Templates(directory=templates_dir)

# Global instances
advisor_instances = {}  # session_id -> advisor_instance
db_instance = None


def get_advisor(session_id: str = None) -> SDBFinancialAdvisor:
    """Get advisor instance for specific session"""
    global advisor_instances
    
    # Use default session if none provided
    if not session_id:
        session_id = "default"
    
    # Create new advisor instance for new sessions
    if session_id not in advisor_instances:
        advisor_instances[session_id] = SDBFinancialAdvisor()
        print(f"🆕 Created new advisor instance for session: {session_id}")
    
    return advisor_instances[session_id]


def get_database() -> SDBDatabase:
    """Get database instance"""
    global db_instance
    if db_instance is None:
        db_instance = SDBDatabase()
    return db_instance


@router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root endpoint - redirect to chat interface"""
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/chat", response_class=HTMLResponse)
async def chat_interface(request: Request):
    """Chat interface endpoint"""
    return templates.TemplateResponse("chat.html", {"request": request})


@router.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    try:
        advisor = get_advisor()
        db = get_database()
        
        return HealthResponse(
            status="healthy",
            advisor_status="ready" if advisor.chat_model else "rule_based",
            database_status="connected"
        )
    except Exception as e:
        return HealthResponse(
            status="unhealthy",
            advisor_status="error",
            database_status="error"
        )


@router.post("/api/chat", response_model=ChatResponse)
async def chat_with_advisor(
    message: ChatMessage
):
    """Chat with the SDB financial advisor"""
    try:
        # Get advisor instance for this session
        advisor = get_advisor(message.session_id)
        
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
        from datetime import datetime
        session_id = message.session_id or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        return ChatResponse(
            response=response,
            session_id=session_id,
            products_mentioned=products_mentioned,
            faq_items=faq_items
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")


@router.post("/api/products/search", response_model=ProductSearchResponse)
async def search_products(
    search_request: ProductSearchRequest,
    db: SDBDatabase = Depends(get_database)
):
    """Search for SDB products"""
    try:
        products = db.search_products(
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


@router.get("/api/products/categories")
async def get_product_categories(db: SDBDatabase = Depends(get_database)):
    """Get all available product categories"""
    try:
        categories = db.get_categories()
        return {"categories": categories}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting categories: {str(e)}")


@router.get("/api/products/{product_id}")
async def get_product_by_id(
    product_id: str,
    db: SDBDatabase = Depends(get_database)
):
    """Get detailed information about a specific product"""
    try:
        product = db.get_product_by_id(product_id)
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


@router.post("/api/faq/search", response_model=FAQSearchResponse)
async def search_faq(
    search_request: FAQSearchRequest,
    db: SDBDatabase = Depends(get_database)
):
    """Search FAQ items"""
    try:
        faq_items = db.search_faq(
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


@router.get("/api/stats")
async def get_api_stats(
    advisor: SDBFinancialAdvisor = Depends(get_advisor),
    db: SDBDatabase = Depends(get_database)
):
    """Get API and database statistics"""
    try:
        categories = db.get_categories()
        total_products = sum(cat.get("product_count", 0) for cat in categories)
        
        return {
            "total_products": total_products,
            "categories": len(categories),
            "advisor_status": "ready" if advisor.chat_model else "rule_based",
            "database_status": "connected"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting stats: {str(e)}")
