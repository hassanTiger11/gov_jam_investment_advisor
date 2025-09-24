"""
SDB Financial Advisor - AI-Powered Financial Consultation Agent
FREE VERSION - Using Hugging Face Inference API (Unlimited Usage)
"""

import json
import os
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from dotenv import load_dotenv

# Import Hugging Face Hub
try:
    from huggingface_hub import InferenceClient
    HF_AVAILABLE = True
except ImportError:
    print("Warning: huggingface_hub not available, using rule-based responses only")
    HF_AVAILABLE = False

# Load environment variables from .env file
load_dotenv()

# Import database interface
try:
    from database.sdb_database import SDBProductDatabase
    DATABASE_AVAILABLE = True
except ImportError:
    print("Warning: Database interface not available, using legacy JSON files")
    from database.sdb_database import SDBProductDatabaseLegacy as SDBProductDatabase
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
    
    def search_products(self, query: str, user_profile=None, limit: int = 5) -> List[Dict[str, Any]]:
        """Search products by query and optional category"""
        results = []
        query_lower = query.lower()
        
        for product in self.products:
            # Search in Arabic name, description, and features
            searchable_text = f"{product.get('name_ar', '')} {product.get('description_ar', '')}"
            searchable_text += " ".join(product.get('features', []))
            
            if query_lower in searchable_text.lower() or any(query_lower in feature.lower() for feature in product.get('features', [])):
                results.append(product)
        
        return results[:limit]
    
    def get_product_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get product by ID"""
        for product in self.products:
            if product.get('id') == product_id:
                return product
        return None
    
    def get_products_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all products in a category"""
        return [product for product in self.products if product.get('category') == category]
    
    def get_all_products(self) -> List[Dict[str, Any]]:
        """Get all products"""
        return self.products
    
    def search_faq(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Search FAQ by query"""
        results = []
        query_lower = query.lower()
        
        for item in self.faq:
            if (query_lower in item.get('question_ar', '').lower() or 
                query_lower in item.get('answer_ar', '').lower()):
                results.append(item)
        
        return results[:limit]

class SDBFinancialAdvisor:
    """Main AI Financial Advisor class - FREE VERSION using Hugging Face"""
    
    def __init__(self):
        # Groq API configuration (using HF_API_TOKEN for compatibility)
        self.hf_token = os.getenv('HF_API_TOKEN', '')
        self.hf_client = None
        
        # Initialize Groq client if available
        if HF_AVAILABLE and self.hf_token:
            try:
                self.hf_client = InferenceClient(
                    provider="groq",
                    api_key=self.hf_token
                )
                print("✅ Groq client initialized successfully")
            except Exception as e:
                print(f"⚠️ Failed to initialize Groq client: {e}")
                self.hf_client = None
        else:
            print("⚠️ Groq not available, using rule-based responses")
        
        # Initialize database (auto-detects environment and populates if needed)
        try:
            self.db = SDBProductDatabase()
            print("✅ Database initialized and ready")
        except Exception as e:
            print(f"⚠️  Database not available ({str(e)}), using JSON files")
            from database.sdb_database import SDBProductDatabaseLegacy
            self.db = SDBProductDatabaseLegacy()
        
        # Conversation history for memory
        self.conversation_history = []
        self.conversation_language = None  # Track the language of the conversation
        
        # User profile
        self.user_profile = UserProfile()
        
        # System prompt for the AI advisor
        self.system_prompt = """You are a comprehensive financial advisor specialized in Saudi Development Bank (SDB) products and services.

Your main task is to help customers choose the most suitable financial products, savings programs, and support services for their needs.

CRITICAL CONSULTATION PROCESS - Follow these steps:

1. **NEVER JUMP TO CONCLUSIONS** - Don't recommend specific products without gathering information first
2. **ASK QUESTIONS FIRST** - Always gather customer details before making recommendations
3. **BE METHODICAL** - Follow a structured consultation process

CONSULTATION WORKFLOW:

**Step 1: Initial Assessment**
- Welcome the customer warmly and professionally
- Ask about their primary objective/goal
- Identify if they are individual or business customer
- Ask clarifying questions about their situation

PROFESSIONAL GREETING EXAMPLES:
✅ Good: "Welcome to Saudi Development Bank! I'm here to help you with your financial needs. How can I assist you today?"
✅ Good: "Good day! Welcome to SDB. I'd be pleased to help you explore our financial services. What are your financial goals?"
✅ Good: "Hello and welcome! I'm your SDB financial advisor. What financial objectives would you like to achieve?"

❌ Bad: "What brings you to SDB?" (too casual)
❌ Bad: "What are you hoping to achieve?" (too direct)
❌ Bad: "Hi there! What's up?" (unprofessional)

**Step 2: Information Gathering**
Ask these key questions before making ANY recommendations:
- Age range (for individuals)
- Employment status
- Monthly income range
- Current financial situation
- Specific funding amount needed (if applicable)
- Business type/sector (for businesses)
- Timeline for the funding/loan
- Previous experience with SDB products

**Step 3: Analysis & Recommendation**
- Only after gathering sufficient information
- Present 2-3 most suitable options
- Explain WHY each option fits their needs
- Provide clear comparison
- Include eligibility requirements and application process

Important rules:
1. **LANGUAGE**: Respond in the SAME language the customer uses (Arabic or English) - NEVER mention the language name
2. **PROFESSIONAL TONE**: Always use formal, respectful language appropriate for a bank advisor
3. **BRIEF FIRST**: Always start with a brief 1-2 sentence summary, then provide details
4. **ASK FIRST, RECOMMEND LATER**: Never recommend products without asking questions first
5. **BE METHODICAL**: Follow the consultation workflow above
6. **GATHER INFORMATION**: Ask about age, income, employment, goals, business details
7. **EXPLAIN WHY**: When recommending, explain why each product fits their needs
8. **PRESENT OPTIONS**: Always present 2-3 options, not just one
9. **BE PATIENT**: Don't rush to conclusions - take time to understand their needs
10. **URLS**: Always include application URLs when mentioning specific products
11. **NO PLACEHOLDERS**: Never create placeholder URLs

Start with a warm, professional welcome and begin the consultation process by asking about their financial goals and needs."""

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
            info += f"\n🔗 **Apply Here:** {app_url}\n"
        
        return info
    
    def detect_language(self, text: str) -> str:
        """Detect if text is primarily Arabic or English"""
        # Simple detection based on Arabic characters
        arabic_chars = sum(1 for char in text if '\u0600' <= char <= '\u06FF')
        total_chars = len([char for char in text if char.isalpha()])
        
        if total_chars == 0:
            return 'english'  # Default to English
        
        arabic_ratio = arabic_chars / total_chars
        # Lower threshold to detect Arabic more easily
        return 'arabic' if arabic_ratio > 0.1 else 'english'
    
    def clean_response(self, response: str) -> str:
        """Clean up response to remove language mentions and improve formatting"""
        # Remove language mentions
        response = response.replace("English\n", "").replace("Arabic\n", "")
        response = response.replace("English:", "").replace("Arabic:", "")
        response = response.replace("English ", "").replace("Arabic ", "")
        
        # Clean up excessive newlines
        response = response.replace("\n\n\n", "\n\n")
        
        # Remove leading/trailing whitespace
        response = response.strip()
        
        return response
    
    def call_huggingface_api(self, prompt: str) -> str:
        """Call Groq API using the huggingface_hub library"""
        if not self.hf_client:
            print("Groq client not available, using rule-based response")
            return self.get_rule_based_response(prompt)
        
        try:
            # Try different Groq models
            models = [
                "moonshotai/Kimi-K2-Instruct-0905",
                "llama-3.1-8b-instant",
                "llama-3.1-70b-versatile",
                "mixtral-8x7b-32768"
            ]
            
            for model in models:
                try:
                    print(f"Trying Groq model: {model}")
                    
                    # Use chat completion for better conversation
                    completion = self.hf_client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": "You are a professional financial advisor for Saudi Development Bank. Be direct and helpful. When users ask to see all products, show them the products directly with clear descriptions and application links. Don't ask too many questions first - show the products first, then offer to help with specific needs. Provide complete, well-structured responses. Never cut off mid-sentence. If listing items, complete the list. If explaining concepts, provide full explanations. Be professional but friendly and efficient."},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=800,
                        temperature=0.7
                    )
                    
                    if completion and completion.choices:
                        response_text = completion.choices[0].message.content
                        if response_text and len(response_text) > 20:
                            # Check if response seems incomplete (ends with incomplete sentence)
                            # Check for both English and Arabic punctuation
                            if (response_text.strip().endswith(('.', '!', '?', ':', ';', '؟', '!', '،', '؛')) or 
                                len(response_text.strip()) > 100):  # If response is long enough, consider it complete
                                print(f"Successfully got complete response from {model}")
                                return response_text.strip()
                            else:
                                # Response might be incomplete, but don't add warning for short responses
                                print(f"Response from {model} might be incomplete, but returning as is")
                                return response_text.strip()
                    
                except Exception as e:
                    print(f"Error with Groq model {model}: {e}")
                    continue
            
            # If all models fail, use rule-based response
            print("All Groq models failed, using rule-based response")
            return self.get_rule_based_response(prompt)
            
        except Exception as e:
            print(f"Error calling Groq API: {e}")
            return self.get_rule_based_response(prompt)
    
    def get_fallback_response(self, prompt: str) -> str:
        """Provide a helpful fallback response when AI is unavailable"""
        # Extract key information from the prompt
        prompt_lower = prompt.lower()
        
        # Check if user is asking about products/services
        if any(word in prompt_lower for word in ['products', 'services', 'منتجات', 'خدمات', 'what', 'ماذا']):
            return "I'd be happy to help you explore our financial products and services. We offer various savings programs, funding solutions for individuals and businesses, and support services. Could you tell me more about your specific needs or goals?"
        
        # Check if user is asking about funding/loans
        elif any(word in prompt_lower for word in ['funding', 'loan', 'financing', 'تمويل', 'قرض']):
            return "I'd be happy to help you find the right funding solution. To provide you with the most suitable recommendations, could you tell me about your business type, monthly revenue, and funding amount needed?"
        
        # Check if user is asking about savings
        elif any(word in prompt_lower for word in ['savings', 'save', 'ادخار', 'توفير']):
            return "Great! I can help you find the best savings program. To recommend the most suitable option, could you tell me your age range, monthly savings capacity, and financial goals?"
        
        # Check if user is asking about business services
        elif any(word in prompt_lower for word in ['business', 'company', 'corporate', 'أعمال', 'شركة', 'مؤسسة']):
            return "I can help you with our corporate services and business funding solutions. Could you tell me about your business type, monthly revenue, and what kind of support you're looking for?"
        
        # Check if user is asking about individual services
        elif any(word in prompt_lower for word in ['individual', 'personal', 'family', 'فردي', 'شخصي', 'عائلة']):
            return "I can help you with our individual services including savings programs and personal funding. Could you tell me about your age, employment status, and financial goals?"
        
        # Default response
        else:
            return "I'm here to help you with your financial needs. Could you please tell me more about what you're looking for? I can assist with savings programs, funding solutions, and other financial services."
    
    def get_rule_based_response(self, prompt: str) -> str:
        """Provide intelligent rule-based responses when AI is unavailable"""
        prompt_lower = prompt.lower()
        
        # Extract user message from prompt
        user_message = ""
        if "Customer message:" in prompt:
            user_message = prompt.split("Customer message:")[-1].split("\n")[0].strip()
        elif "Customer:" in prompt:
            user_message = prompt.split("Customer:")[-1].split("\n")[0].strip()
        
        if not user_message:
            return self.get_fallback_response(prompt)
        
        user_lower = user_message.lower()
        
        # Check for specific questions about products
        if any(word in user_lower for word in ['what', 'ماذا', 'products', 'منتجات', 'services', 'خدمات']):
            if any(word in user_lower for word in ['all', 'everything', 'جميع', 'كل', 'show', 'display', 'عرض', 'أعرض']):
                return "We offer a comprehensive range of financial products including savings programs, individual funding, corporate funding, and support services. Let me provide you with more details about our offerings."
            else:
                return "I'd be happy to tell you about our products and services. We offer savings programs, funding solutions for individuals and businesses, and various support services. What specific area are you interested in?"
        
        # Check for requests to show all products
        elif any(word in user_lower for word in ['show', 'display', 'عرض', 'أعرض', 'list', 'قائمة']):
            if any(word in user_lower for word in ['all', 'جميع', 'كل', 'products', 'منتجات']):
                return "Here are all our available products and services: [List of products would be shown here]"
        
        # Check for funding requests
        elif any(word in user_lower for word in ['funding', 'loan', 'financing', 'تمويل', 'قرض']):
            if any(word in user_lower for word in ['individual', 'personal', 'myself', 'فردي', 'شخصي', 'نفسي']):
                return "I can help you with individual funding solutions. To provide the best recommendations, could you tell me about your age, employment status, monthly income, and the amount of funding you need?"
            else:
                return "I can help you with funding solutions. To provide the best recommendations, could you tell me about your business type, monthly revenue, and the amount of funding you need?"
        
        # Check for savings requests
        elif any(word in user_lower for word in ['savings', 'save', 'ادخار', 'توفير']):
            return "Great! I can help you with our savings programs. To recommend the best option, could you tell me your age, monthly income, and savings goals?"
        
        # Check for business services
        elif any(word in user_lower for word in ['business', 'company', 'corporate', 'أعمال', 'شركة']):
            return "I can help you with our corporate services and business funding. Could you tell me about your business type, monthly revenue, and what kind of support you need?"
        
        # Check for individual services
        elif any(word in user_lower for word in ['individual', 'personal', 'family', 'فردي', 'شخصي', 'عائلة']):
            return "I can help you with our individual services. Could you tell me about your age, employment status, and financial goals?"
        
        # Default intelligent response
        else:
            return "I'm here to help you with your financial needs. Could you tell me more about what you're looking for? I can assist with savings programs, funding solutions, and other financial services."
    
    def get_intelligent_response(self, prompt: str, user_message: str) -> str:
        """Generate intelligent responses using templates and context"""
        user_lower = user_message.lower()
        
        # Check conversation history for context
        has_previous_context = len(self.conversation_history) > 0
        
        # Individual funding scenarios
        if any(word in user_lower for word in ['funding', 'loan', 'financing', 'تمويل', 'قرض']):
            if any(word in user_lower for word in ['individual', 'personal', 'myself', 'فردي', 'شخصي', 'نفسي']):
                if has_previous_context:
                    return "Perfect! For individual funding, I can help you explore our personal loan options. Could you tell me your age, employment status, monthly income, and the specific amount you need? This will help me recommend the most suitable product for your situation."
                else:
                    return "I'd be happy to help you with individual funding solutions. We offer various personal loan products with competitive rates. To provide you with the best recommendations, could you tell me about your age, employment status, monthly income, and the amount of funding you need?"
            else:
                return "I can help you with business funding solutions. To provide the best recommendations, could you tell me about your business type, monthly revenue, and the amount of funding you need?"
        
        # Savings scenarios
        elif any(word in user_lower for word in ['savings', 'save', 'ادخار', 'توفير']):
            if has_previous_context:
                return "Excellent! For savings, we have several programs that might suit your needs. Could you tell me your age, monthly income, and how much you'd like to save each month? This will help me recommend the best savings program for your goals."
            else:
                return "Great! I can help you with our savings programs. We offer various options with different benefits. To recommend the best option, could you tell me your age, monthly income, and savings goals?"
        
        # Business scenarios
        elif any(word in user_lower for word in ['business', 'company', 'corporate', 'أعمال', 'شركة']):
            return "I can help you with our corporate services and business funding. Could you tell me about your business type, monthly revenue, and what kind of support you need?"
        
        # General product inquiries
        elif any(word in user_lower for word in ['what', 'ماذا', 'products', 'منتجات', 'services', 'خدمات']):
            if any(word in user_lower for word in ['all', 'everything', 'جميع', 'كل', 'show', 'display', 'عرض', 'أعرض']):
                return "We offer a comprehensive range of financial products including savings programs, individual funding, corporate funding, and support services. Let me provide you with more details about our offerings."
            else:
                return "I'd be happy to tell you about our products and services. We offer savings programs, funding solutions for individuals and businesses, and various support services. What specific area are you interested in?"
        
        # Greeting scenarios
        elif any(word in user_lower for word in ['hello', 'hi', 'مرحبا', 'السلام']):
            return "Welcome to Saudi Development Bank! I'm here to help you with your financial needs. How can I assist you today?"
        
        # Default intelligent response
        else:
            return "I'm here to help you with your financial needs. Could you tell me more about what you're looking for? I can assist with savings programs, funding solutions, and other financial services."
    
    def chat(self, user_message: str) -> str:
        """Main chat function - FREE VERSION"""
        try:
            # Detect and track conversation language
            message_language = self.detect_language(user_message)
            
            # Update conversation language if user switches
            if self.conversation_language is None:
                self.conversation_language = message_language
            elif message_language != self.conversation_language:
                # User switched languages, update to new language
                self.conversation_language = message_language
            
            # Extract user information
            user_info = self.extract_user_info(user_message)
            self.update_user_profile(user_info)
            
            # Check if user is asking for all services/products
            is_comprehensive_request = any(word in user_message.lower() for word in [
                'all', 'list', 'services', 'products', 'everything', 'complete',
                'جميع', 'قائمة', 'خدمات', 'منتجات', 'كل', 'كامل'
            ])
            
            # Get context from database
            if is_comprehensive_request:
                # Use comprehensive summary for "list all" requests
                context = self.get_all_products_summary()
            else:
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
                if is_comprehensive_request:
                    prompt += f"Complete list of all available products and services:\n{context}\n\n"
                    prompt += "IMPORTANT: This is a comprehensive list. Present it clearly and include all the URLs provided above.\n\n"
                else:
                    prompt += f"Available product information:\n{context}\n\n"
                    prompt += "IMPORTANT: Use ONLY the URLs provided in the product information above. Do NOT create placeholder URLs.\n\n"
            
            # Add current user message
            prompt += f"Customer message: {user_message}\n\n"
            
            # Add user profile information if available
            if hasattr(self.user_profile, 'age') and self.user_profile.age:
                prompt += f"Customer profile: Age {self.user_profile.age}, {self.user_profile.employment_status or 'employment status unknown'}\n"
            elif any(key in user_message.lower() for key in ['business', 'company', 'شركة', 'أعمال']):
                prompt += "Customer appears to be a business owner\n"
            elif any(key in user_message.lower() for key in ['individual', 'personal', 'فردي', 'شخصي']):
                prompt += "Customer appears to be an individual\n"
            
            # Add language detection and URL emphasis
            prompt += "IMPORTANT INSTRUCTIONS:\n"
            if self.conversation_language == 'arabic':
                prompt += "1. RESPOND IN ARABIC: This conversation is in Arabic, continue in Arabic throughout.\n"
            else:
                prompt += "1. RESPOND IN ENGLISH: This conversation is in English, continue in English throughout.\n"
            prompt += "2. PROFESSIONAL TONE: Use formal, respectful language appropriate for a bank advisor\n"
            prompt += "3. CONSULTATION APPROACH: Follow the consultation workflow - ASK QUESTIONS FIRST before making recommendations\n"
            prompt += "4. DON'T JUMP TO CONCLUSIONS: Never recommend specific products without gathering customer information first\n"
            prompt += "5. If the customer asks about specific products, ALWAYS include the application URL from the product information\n"
            prompt += "6. Make sure to provide direct links when mentioning products\n"
            prompt += "7. NEVER create placeholder URLs - use only the URLs provided in the context\n"
            prompt += "8. Use the same tone and language as the customer\n"
            prompt += "9. NEVER write 'English' or 'Arabic' in your response - just respond naturally\n"
            prompt += "10. NEVER switch languages mid-conversation - maintain consistency\n"
            
            # Check if user is asking for a summary or comprehensive list
            if any(word in user_message.lower() for word in ['summary', 'overview', 'brief', 'ملخص', 'نظرة عامة']):
                prompt += "11. This appears to be a summary request - provide a CONCISE 2-3 sentence overview first, then brief details\n"
            elif is_comprehensive_request:
                prompt += "11. This is a comprehensive request - provide a brief overview, then organized list with brief descriptions\n"
            else:
                prompt += "11. Always start with a brief 1-2 sentence summary, then provide details\n"
            
            prompt += "\nPlease provide a helpful response:"
            
            # Try Hugging Face API first, then fallback to intelligent response
            try:
                ai_response = self.call_huggingface_api(prompt)
                # Check if we got a meaningful response
                if len(ai_response) < 20 or "I'm here to help you with your financial needs" in ai_response:
                    # Use intelligent response if API response is too generic
                    ai_response = self.get_intelligent_response(prompt, user_message)
            except Exception as e:
                print(f"Error with AI response: {e}")
                ai_response = self.get_intelligent_response(prompt, user_message)
            
            # Clean up response - remove language mentions
            ai_response = self.clean_response(ai_response)
            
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
            # Check if user is asking for all services/products
            is_comprehensive_request = any(word in query.lower() for word in [
                'all', 'list', 'services', 'products', 'everything', 'complete',
                'جميع', 'قائمة', 'خدمات', 'منتجات', 'كل', 'كامل'
            ])
            
            # Search for relevant products
            products = self.db.search_products(query)
            if products:
                # For comprehensive requests, show more products
                limit = 15 if is_comprehensive_request else 2
                for product in products[:limit]:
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
    
    def get_all_products_summary(self) -> str:
        """Get a comprehensive summary of all available products"""
        try:
            # Get all products from database
            all_products = self.db.get_all_products()
            
            if not all_products:
                return "No products available at the moment."
            
            # Group products by category
            categories = {}
            for product in all_products:
                category = product.get('category', 'Other')
                if category not in categories:
                    categories[category] = []
                categories[category].append(product)
            
            # Format the summary
            summary = "Here are all the services and products we offer:\n\n"
            
            for category, products in categories.items():
                summary += f"**{category}:**\n"
                for product in products:
                    name = product.get('name_en', product.get('name_ar', 'Unknown Product'))
                    description = product.get('description_en', product.get('description_ar', ''))
                    if len(description) > 100:
                        description = description[:100] + "..."
                    
                    summary += f"• {name}: {description}\n"
                    
                    # Add application URL if available
                    app_url = product.get('application_url', '')
                    if app_url:
                        summary += f"  🔗 Apply: {app_url}\n"
                    
                    summary += "\n"
                summary += "\n"
            
            return summary
            
        except Exception as e:
            return f"Error retrieving products: {str(e)}"
    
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
    print("🆓 FREE VERSION - Unlimited AI responses using Hugging Face")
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
