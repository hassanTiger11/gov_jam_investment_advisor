"""
SDB Financial Advisor - AI-Powered Financial Consultation Agent
Built with LangChain for Arabic language support and financial product recommendations
"""

import json
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from dotenv import load_dotenv
import os

try:
    import google.generativeai as genai
except ImportError:
    print("Please install google-generativeai: pip install google-generativeai")
    exit(1)

# Load environment variables from .env file
load_dotenv()

# Import database interface
try:
    from sdb_database import SDBProductDatabase
    DATABASE_AVAILABLE = True
except ImportError:
    print("Warning: Database interface not available, using legacy JSON files")
    from sdb_database import SDBProductDatabaseLegacy as SDBProductDatabase
    DATABASE_AVAILABLE = False

@dataclass
class UserProfile:
    """User profile for personalized recommendations"""
    age: Optional[int] = None
    nationality: Optional[str] = None
    employment_status: Optional[str] = None
    monthly_income: Optional[float] = None
    monthly_expenses: Optional[float] = None
    financial_goals: Optional[str] = None
    risk_tolerance: Optional[str] = None
    preferred_products: List[str] = None

    def __post_init__(self):
        if self.preferred_products is None:
            self.preferred_products = []

class SDBProductDatabase:
    """Database class to manage SDB products and FAQ data"""
    
    def __init__(self, products_file: str = "data/products.json", faq_file: str = "data/faq.json"):
        self.products_file = products_file
        self.faq_file = faq_file
        self.products = self.load_products()
        self.faq = self.load_faq()
    
    def load_products(self) -> List[Dict[str, Any]]:
        """Load products from JSON file"""
        try:
            with open(self.products_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('products', [])
        except FileNotFoundError:
            print(f"Products file {self.products_file} not found. Using empty list.")
            return []
    
    def load_faq(self) -> List[Dict[str, Any]]:
        """Load FAQ from JSON file"""
        try:
            with open(self.faq_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('faq', [])
        except FileNotFoundError:
            print(f"FAQ file {self.faq_file} not found. Using empty list.")
            return []
    
    def search_products(self, query: str, category: str = None) -> List[Dict[str, Any]]:
        """Search products by query and optional category"""
        results = []
        query_lower = query.lower()
        
        for product in self.products:
            # Search in Arabic name, description, and features
            searchable_text = f"{product.get('name_ar', '')} {product.get('description_ar', '')}"
            searchable_text += " ".join(product.get('features', []))
            
            if query_lower in searchable_text.lower() or any(query_lower in feature.lower() for feature in product.get('features', [])):
                if category is None or product.get('category') == category:
                    results.append(product)
        
        return results
    
    def get_product_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get product by ID"""
        for product in self.products:
            if product.get('id') == product_id:
                return product
        return None
    
    def get_products_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all products in a category"""
        return [product for product in self.products if product.get('category') == category]
    
    def search_faq(self, query: str) -> List[Dict[str, Any]]:
        """Search FAQ by query"""
        results = []
        query_lower = query.lower()
        
        for item in self.faq:
            if (query_lower in item.get('question_ar', '').lower() or 
                query_lower in item.get('answer_ar', '').lower()):
                results.append(item)
        
        return results

class SDBFinancialAdvisor:
    """Main AI Financial Advisor class"""
    
    def __init__(self, gemini_api_key: str = None):
        # Initialize Gemini API key
        if gemini_api_key:
            os.environ["GEMINI_API_KEY"] = gemini_api_key
        elif not os.getenv("GEMINI_API_KEY"):
            print("Warning: Gemini API key not found in .env file. Please set GEMINI_API_KEY environment variable.")
        
        # Configure Gemini
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
        
        # Initialize the model
        self.model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Initialize database (try SQLite first, fallback to JSON)
        try:
            self.db = SDBProductDatabase("sdb_products.db")
            print("✅ Connected to SQLite database")
        except Exception as e:
            print(f"⚠️  SQLite database not available ({str(e)}), using JSON files")
            from sdb_database import SDBProductDatabaseLegacy
            self.db = SDBProductDatabaseLegacy()
        
        # Conversation history for memory
        self.conversation_history = []
        
        # User profile
        self.user_profile = UserProfile()
        
        # System prompt for the AI advisor
        self.system_prompt = """You are a comprehensive financial advisor specialized in Saudi Development Bank (SDB) products and services.

Your main task is to help customers choose the most suitable financial products, savings programs, and support services for their needs.

Available SDB Products & Services:

INDIVIDUAL SERVICES:
• Zood Savings Program: Monthly savings program with incentives for SDB customers
• Family Funding: Funding for low-income families (18,000-100,000 SAR)
• Working Families Direct Funding: Support for home-based and craft projects (15,000-60,000 SAR)

CORPORATE SERVICES:
• Excellence Funding for Companies: Comprehensive funding for small and medium companies (50,000-5,000,000 SAR)
• E-sports and Gaming Funding: Specialized funding for gaming sector (up to 45 million SAR)

SUPPORT SERVICES:
• Empretec Workshop: International entrepreneurship training program
• Dulani Business Center: Comprehensive business support and consulting
• Franchising Support Program: Support for national brands and franchising

Important rules:
1. Respond in English for now
2. Be helpful, polite, and professional
3. Provide accurate information from the comprehensive database
4. Ask about customer details (age, income, employment, goals) for personalized recommendations
5. Explain products clearly with eligibility criteria, terms, and requirements
6. If you're not sure about information, say so clearly
7. Guide customers to the appropriate application channels
8. Highlight key features and benefits of each product

Start with a warm welcome and inquire about the customer's financial needs and goals."""

    def extract_user_info(self, message: str) -> Dict[str, Any]:
        """Extract user information from message"""
        info = {}
        message_lower = message.lower()
        
        # Extract age
        import re
        age_match = re.search(r'(\d+)\s*(?:سنة|عام)', message)
        if age_match:
            info['age'] = int(age_match.group(1))
        
        # Extract income
        income_match = re.search(r'(\d+)\s*(?:ريال|ألف)', message)
        if income_match:
            info['monthly_income'] = float(income_match.group(1))
        
        # Extract employment status
        if any(word in message_lower for word in ['موظف', 'عمل', 'وظيفة']):
            info['employment_status'] = 'موظف'
        elif any(word in message_lower for word in ['متقاعد', 'تقاعد']):
            info['employment_status'] = 'متقاعد'
        elif any(word in message_lower for word in ['طالب', 'دراسة']):
            info['employment_status'] = 'طالب'
        
        return info
    
    def update_user_profile(self, user_info: Dict[str, Any]):
        """Update user profile with extracted information"""
        for key, value in user_info.items():
            if hasattr(self.user_profile, key):
                setattr(self.user_profile, key, value)
    
    def check_eligibility(self, product: Dict[str, Any]) -> Dict[str, Any]:
        """Check user eligibility for a product"""
        eligibility = product.get('eligibility', {})
        results = {
            'eligible': True,
            'reasons': [],
            'missing_info': []
        }
        
        # Check age requirements
        if 'age_min' in eligibility and self.user_profile.age:
            if self.user_profile.age < eligibility['age_min']:
                results['eligible'] = False
                results['reasons'].append(f"العمر أقل من الحد الأدنى ({eligibility['age_min']} سنة)")
        
        if 'age_max' in eligibility and self.user_profile.age:
            if self.user_profile.age > eligibility['age_max']:
                results['eligible'] = False
                results['reasons'].append(f"العمر أكبر من الحد الأقصى ({eligibility['age_max']} سنة)")
        
        # Check nationality
        if 'nationality' in eligibility and self.user_profile.nationality:
            if self.user_profile.nationality not in eligibility['nationality']:
                results['eligible'] = False
                results['reasons'].append("الجنسية غير مؤهلة")
        
        # Check if we have enough info
        if not self.user_profile.age:
            results['missing_info'].append("العمر")
        if not self.user_profile.nationality:
            results['missing_info'].append("الجنسية")
        
        return results
    
    def get_recommendations(self, query: str = None) -> List[Dict[str, Any]]:
        """Get product recommendations based on user profile and query"""
        recommendations = []
        
        # Search products based on query
        if query:
            products = self.db.search_products(query)
        else:
            # Get all products if no specific query
            products = self.db.products
        
        for product in products:
            eligibility = self.check_eligibility(product)
            
            recommendation = {
                'product': product,
                'eligibility': eligibility,
                'match_score': 0.8,  # Default score
                'reasoning': []
            }
            
            # Calculate match score based on user profile
            if self.user_profile.monthly_income and product.get('financial_terms'):
                # Check if income is suitable for the product
                min_deposit = product['financial_terms'].get('min_monthly_deposit', 0)
                if self.user_profile.monthly_income >= min_deposit * 3:  # Should be 3x minimum
                    recommendation['match_score'] += 0.2
                    recommendation['reasoning'].append("الدخل مناسب للمنتج")
            
            if eligibility['eligible']:
                recommendation['match_score'] += 0.3
                recommendation['reasoning'].append("تستوفي شروط الأهلية")
            
            recommendations.append(recommendation)
        
        # Sort by match score
        recommendations.sort(key=lambda x: x['match_score'], reverse=True)
        return recommendations[:3]  # Return top 3 recommendations
    
    def format_product_info(self, product: Dict[str, Any]) -> str:
        """Format product information for display"""
        # Use English names and descriptions for better AI understanding
        name = product.get('name_en', product.get('name_ar', ''))
        description = product.get('description_en', product.get('description_ar', ''))
        
        info = f"**{name}**\n"
        info += f"{description}\n\n"
        
        # Handle features (new database format)
        features = product.get('features_en', product.get('features_ar', ''))
        if features:
            info += "Key Features:\n"
            try:
                # Try to parse as JSON first (new database format)
                if isinstance(features, str) and features.startswith('['):
                    import json
                    features_list = json.loads(features)
                elif isinstance(features, str):
                    # Handle comma-separated strings
                    features_list = features.split(',') if ',' in features else [features]
                else:
                    features_list = features
                
                for feature in features_list:
                    if feature and feature.strip():
                        info += f"• {feature.strip()}\n"
                info += "\n"
            except (json.JSONDecodeError, TypeError):
                # Fallback for any parsing issues
                if features and features.strip():
                    info += f"• {features.strip()}\n\n"
        
        # Add financial terms
        if product.get('financial_terms'):
            financial = product['financial_terms']
            info += f"""
💰 **الشروط المالية:**
"""
            if financial.get('min_monthly_deposit'):
                info += f"• الحد الأدنى للادخار الشهري: {financial['min_monthly_deposit']} ريال\n"
            if financial.get('max_monthly_deposit'):
                info += f"• الحد الأقصى للادخار الشهري: {financial['max_monthly_deposit']} ريال\n"
            if financial.get('monthly_incentive_rate'):
                info += f"• الحافز الشهري: {financial['monthly_incentive_rate']}\n"
        
        # Add eligibility criteria (new database format)
        eligibility = product.get('eligibility', {})
        if eligibility:
            info += "Eligibility Criteria:\n"
            for criteria_type, criteria_value in eligibility.items():
                info += f"• {criteria_type}: {criteria_value}\n"
            info += "\n"
        
        # Add financial terms (new database format)
        financial_terms = product.get('financial_terms', {})
        if financial_terms:
            info += "Financial Terms:\n"
            for term_type, term_value in financial_terms.items():
                info += f"• {term_type}: {term_value}\n"
            info += "\n"
        
        # Add application URL if available
        app_url = product.get('application_url', '')
        if app_url:
            info += f"Apply at: {app_url}\n"
        
        return info
    
    def chat(self, user_message: str) -> str:
        """Main chat function"""
        try:
            # Extract user information
            user_info = self.extract_user_info(user_message)
            self.update_user_profile(user_info)
            
            # Get context from database
            context = self.get_context(user_message)
            
            # Build the prompt
            prompt = f"{self.system_prompt}\n\n"
            
            # Add conversation history (last 6 exchanges = 3 conversations)
            if self.conversation_history:
                prompt += "Previous conversation:\n"
                for msg in self.conversation_history[-6:]:
                    prompt += f"{msg}\n"
                prompt += "\n"
            
            # Add context if available
            if context:
                prompt += f"Available product information:\n{context}\n\n"
            
            # Add current user message
            prompt += f"Customer message: {user_message}\n\n"
            prompt += "Please provide a helpful response:"
            
            # Get response from Gemini
            response = self.model.generate_content(prompt)
            ai_response = response.text
            
            # Save to conversation history
            self.conversation_history.append(f"Customer: {user_message}")
            self.conversation_history.append(f"Advisor: {ai_response}")
            
            # Keep only last 20 exchanges to manage context length
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            return ai_response
            
        except Exception as e:
            return f"Sorry, there was an error processing your request: {str(e)}. Please try again."
    
    def get_context(self, query: str) -> str:
        """Get relevant context from database"""
        context_parts = []
        
        try:
            # Search for relevant products
            products = self.db.search_products(query)
            if products:
                for product in products[:2]:  # Limit to 2 most relevant
                    if isinstance(product, dict):
                        try:
                            context_parts.append(self.format_product_info(product))
                        except Exception as format_error:
                            print(f"Error formatting product: {format_error}")
                            # Skip this product if formatting fails
                            continue
            
            # Search FAQ
            faq_items = self.db.search_faq(query)
            if faq_items:
                context_parts.append("Frequently Asked Questions:")
                for item in faq_items[:2]:  # Limit to 2 most relevant
                    if isinstance(item, dict):
                        try:
                            # Prioritize English, fallback to Arabic
                            question = item.get('question_en', item.get('question_ar', ''))
                            answer = item.get('answer_en', item.get('answer_ar', ''))
                            if question and answer:
                                context_parts.append(f"Q: {question}")
                                context_parts.append(f"A: {answer}")
                        except Exception as faq_error:
                            print(f"Error processing FAQ item: {faq_error}")
                            continue
        
        except Exception as e:
            print(f"Error in get_context: {str(e)}")
            # Return basic context if there's an error
            return "Available SDB products include savings programs, family funding, corporate funding, and support services."
        
        return "\n\n".join(context_parts) if context_parts else ""
    
    def get_user_profile_summary(self) -> str:
        """Get summary of user profile"""
        summary = "Customer Profile:\n"
        if self.user_profile.age:
            summary += f"• Age: {self.user_profile.age} years\n"
        if self.user_profile.nationality:
            summary += f"• Nationality: {self.user_profile.nationality}\n"
        if self.user_profile.employment_status:
            summary += f"• Employment Status: {self.user_profile.employment_status}\n"
        if self.user_profile.monthly_income:
            summary += f"• Monthly Income: {self.user_profile.monthly_income} SAR\n"
        if self.user_profile.financial_goals:
            summary += f"• Financial Goals: {self.user_profile.financial_goals}\n"
        
        return summary

def main():
    """Main function for testing"""
    # Initialize advisor
    advisor = SDBFinancialAdvisor()
    
    print("🏦 مرحباً بك في مستشار بنك التنمية الاجتماعية الذكي!")
    print("يمكنني مساعدتك في اختيار المنتجات التمويلية والادخارية المناسبة.")
    print("اكتب 'خروج' لإنهاء المحادثة.\n")
    
    while True:
        user_input = input("أنت: ")
        if user_input.lower() in ['خروج', 'exit', 'quit']:
            print("شكراً لك! نتمنى لك يوماً سعيداً. 🏦")
            break
        
        response = advisor.chat(user_input)
        print(f"\nالمستشار: {response}\n")
        
        # Show user profile if it has info
        if any([advisor.user_profile.age, advisor.user_profile.monthly_income, advisor.user_profile.employment_status]):
            print(f"📋 {advisor.get_user_profile_summary()}\n")

if __name__ == "__main__":
    main()
