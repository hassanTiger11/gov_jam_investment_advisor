"""
Pydantic schemas for API request/response models
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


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


class UserProfile(BaseModel):
    """User profile for personalized recommendations"""
    age: Optional[int] = None
    nationality: Optional[str] = None
    employment_status: Optional[str] = None
    monthly_income: Optional[float] = None
    monthly_expenses: Optional[float] = None
    financial_goals: Optional[str] = None
    risk_tolerance: Optional[str] = None
    preferred_products: List[str] = Field(default_factory=list)

