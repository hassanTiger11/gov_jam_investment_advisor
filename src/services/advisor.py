"""
AI Financial Advisor Service
Clean implementation using LangChain with Hugging Face
"""

import os
import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
from dotenv import load_dotenv
from .vector_db import SDBVectorDatabase

# Load environment variables
load_dotenv()

try:
    from langchain_huggingface import ChatHuggingFace, HuggingFaceEndpoint
    from langchain_core.messages import HumanMessage, SystemMessage
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False
    print("Warning: langchain-huggingface not available")

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("Warning: langchain-google-genai not available")

from .database import SDBDatabase
from models.schemas import UserProfile
from prompts.sdb_system_prompt import get_sdb_system_prompt


class SDBFinancialAdvisor:
    """AI Financial Advisor for SDB products"""
    
    def __init__(self):
        # Initialize database
        self.db = SDBDatabase()
        
        # Initialize vector database for semantic search
        self.vector_db = SDBVectorDatabase()
        self.vector_db.auto_populate(self.db)
        
        # Initialize AI client - DeepSeek as default, Gemini as fallback
        self.gemini_token = os.getenv('GEMINI_API_TOKEN', '')
        self.hf_token = os.getenv('HF_API_TOKEN', '')
        self.chat_model = None
        self.ai_failure_count = 0
        self.ai_disabled_until = None
        
        # Try DeepSeek first (default)
        if HF_AVAILABLE and self.hf_token:
            try:
                # Set the Hugging Face API token for the environment
                os.environ["HUGGINGFACEHUB_API_TOKEN"] = self.hf_token
                
                print("🤖 Initializing DeepSeek-R1...")
                llm = HuggingFaceEndpoint(
                    repo_id="deepseek-ai/DeepSeek-R1-0528",
                    task="text-generation",
                    max_new_tokens=512,
                    do_sample=False,
                    repetition_penalty=1.03,
                    provider="auto",
                    temprature=0.1,
                )
                self.chat_model = ChatHuggingFace(llm=llm)
                print("✅ DeepSeek-R1 initialized successfully")
                
            except Exception as e:
                print(f"⚠️ Failed to initialize DeepSeek-R1: {e}")
                self.chat_model = None
        
        # Fallback to Gemini if DeepSeek fails
        if not self.chat_model and GEMINI_AVAILABLE and self.gemini_token:
            try:
                print("🤖 Initializing Gemini as fallback...")
                self.chat_model = ChatGoogleGenerativeAI(
                    model="gemini-1.5-flash",
                    google_api_key=self.gemini_token,
                    temperature=0.7,
                    max_output_tokens=1024
                )
                print("✅ Gemini initialized successfully")
                
            except Exception as e:
                print(f"⚠️ Failed to initialize Gemini: {e}")
                self.chat_model = None
        
        if not self.chat_model:
            print("⚠️ No AI model available, using rule-based responses")
        
        # Conversation tracking
        self.conversation_history = []
        self.conversation_language = None
        self.user_profile = UserProfile()
        
        # System prompt
        self.system_prompt = get_sdb_system_prompt()

    def detect_language(self, text: str) -> str:
        """Detect if text is primarily Arabic or English"""
        arabic_chars = sum(1 for char in text if '\u0600' <= char <= '\u06FF')
        total_chars = len([char for char in text if char.isalpha()])
        
        if total_chars == 0:
            return 'english'
        
        arabic_ratio = arabic_chars / total_chars
        return 'arabic' if arabic_ratio > 0.1 else 'english'
    
    def extract_user_info(self, message: str) -> Dict[str, Any]:
        """Extract user information from message"""
        info = {}
        message_lower = message.lower()
        
        # Extract age
        age_match = re.search(r'(\d+)\s*(?:سنة|عام|years?|age)', message)
        if age_match:
            info['age'] = int(age_match.group(1))
        
        # Extract income/revenue
        income_patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:million|مليون|m)',
            r'(\d+(?:\.\d+)?)\s*(?:thousand|ألف|k)',
            r'(\d+(?:\.\d+)?)\s*(?:ريال|SAR)',
            r'(\d+(?:\.\d+)?)\s*(?:revenue|income|دخل|إيرادات)'
        ]
        
        for pattern in income_patterns:
            match = re.search(pattern, message_lower)
            if match:
                value = float(match.group(1))
                if 'million' in pattern or 'مليون' in pattern or 'm' in pattern:
                    info['annual_revenue'] = value * 1000000
                elif 'thousand' in pattern or 'ألف' in pattern or 'k' in pattern:
                    info['annual_revenue'] = value * 1000
                else:
                    info['annual_revenue'] = value
                break
        
        # Extract loan amount
        loan_patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:million|مليون|m)',
            r'(\d+(?:\.\d+)?)\s*(?:thousand|ألف|k)',
            r'(\d+(?:\.\d+)?)\s*(?:loan|قرض|financing|تمويل)'
        ]
        
        for pattern in loan_patterns:
            match = re.search(pattern, message_lower)
            if match:
                value = float(match.group(1))
                if 'million' in pattern or 'مليون' in pattern or 'm' in pattern:
                    info['loan_amount'] = value * 1000000
                elif 'thousand' in pattern or 'ألف' in pattern or 'k' in pattern:
                    info['loan_amount'] = value * 1000
                else:
                    info['loan_amount'] = value
                break
        
        # Extract company size (employees)
        employee_match = re.search(r'(\d+)\s*(?:employees?|موظف|عامل)', message_lower)
        if employee_match:
            info['company_size'] = int(employee_match.group(1))
        
        # Extract industry
        industry_keywords = {
            'it': ['it', 'technology', 'software', 'tech', 'consulting', 'تكنولوجيا', 'تقنية'],
            'retail': ['retail', 'store', 'shop', 'بيع', 'متجر'],
            'manufacturing': ['manufacturing', 'production', 'صناعة', 'إنتاج'],
            'services': ['services', 'consulting', 'خدمات', 'استشارات']
        }
        
        for industry, keywords in industry_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                info['industry'] = industry
                break
        
        # Extract employment status
        if any(word in message_lower for word in ['موظف', 'عمل', 'وظيفة', 'employed', 'employee']):
            info['employment_status'] = 'موظف' if self.detect_language(message) == 'arabic' else 'employed'
        elif any(word in message_lower for word in ['متقاعد', 'تقاعد', 'retired']):
            info['employment_status'] = 'متقاعد' if self.detect_language(message) == 'arabic' else 'retired'
        elif any(word in message_lower for word in ['طالب', 'دراسة', 'student']):
            info['employment_status'] = 'طالب' if self.detect_language(message) == 'arabic' else 'student'
        
        # Extract loan purpose
        purpose_keywords = {
            'operations': ['operations', 'operational', 'opex', 'تشغيل', 'تشغيلي'],
            'expansion': ['expansion', 'expand', 'growth', 'توسع', 'نمو'],
            'equipment': ['equipment', 'machinery', 'machines', 'معدات', 'آلات'],
            'working_capital': ['working capital', 'capital', 'رأس مال', 'رأس المال']
        }
        
        for purpose, keywords in purpose_keywords.items():
            if any(keyword in message_lower for keyword in keywords):
                info['loan_purpose'] = purpose
                break
        
        return info
    
    def update_user_profile(self, user_info: Dict[str, Any]):
        """Update user profile with extracted information"""
        for key, value in user_info.items():
            if hasattr(self.user_profile, key):
                setattr(self.user_profile, key, value)
    
    # In src/services/advisor.py, update the get_context method:

    def get_context(self, user_message: str) -> str:
        """Get relevant context using semantic search"""
        context_parts = []
        
        try:
            # Use vector database for semantic search
            if self.vector_db.is_populated():
                # Search products semantically
                products = self.vector_db.search_products(user_message, limit=3)
                if products:
                    context_parts.append("Relevant Products:")
                    for product in products:
                        metadata = product['metadata']
                        context_parts.append(f"- {metadata.get('name_en', '')}: {metadata.get('category', '')}")
                
                # Search FAQ semantically
                faq_items = self.vector_db.search_faq(user_message, limit=2)
                if faq_items:
                    context_parts.append("Relevant FAQ:")
                    for item in faq_items:
                        metadata = item['metadata']
                        context_parts.append(f"Q: {metadata.get('question_en', '')}")
                        context_parts.append(f"A: {metadata.get('answer_en', '')}")
                
                # Search documents semantically
                documents = self.vector_db.search_documents(user_message, limit=2)
                if documents:
                    context_parts.append("Relevant Documents:")
                    for doc in documents:
                        metadata = doc['metadata']
                        context_parts.append(f"- {metadata.get('file_name', '')}")
            else:
                # Fallback to traditional search if vector DB is not populated
                return self._get_traditional_context(user_message)
        
        except Exception as e:
            print(f"⚠️ Vector search failed, falling back to traditional search: {e}")
            return self._get_traditional_context(user_message)
        
        # Add conversation history
        if self.conversation_history:
            context_parts.append("Previous conversation context:")
            for exchange in self.conversation_history[-3:]:
                context_parts.append(f"Customer: {exchange['user']}")
                context_parts.append(f"Advisor: {exchange['assistant']}")
            context_parts.append("")
        
        return "\n".join(context_parts)


    def _get_traditional_context(self, query: str) -> str:
        """Get relevant context from database and conversation history"""
        context_parts = []
        
        try:
            # Add conversation history context
            if self.conversation_history:
                context_parts.append("Previous conversation context:")
                for exchange in self.conversation_history[-3:]:  # Last 3 exchanges
                    context_parts.append(f"Customer: {exchange['user']}")
                    context_parts.append(f"Advisor: {exchange['assistant']}")
                context_parts.append("")  # Empty line separator
            
            # Check if user is asking for all services/products
            is_comprehensive_request = any(word in query.lower() for word in [
                'all', 'list', 'services', 'products', 'everything', 'complete',
                'جميع', 'قائمة', 'خدمات', 'منتجات', 'كل', 'كامل'
            ])
            
            # Search for relevant products
            products = self.db.search_products(query)
            if products:
                limit = len(products) if is_comprehensive_request else 3
                for product in products[:limit]:
                    context_parts.append(self._format_product_info(product))
            
            # Search FAQ
            faq_items = self.db.search_faq(query)
            if faq_items:
                context_parts.append("Frequently Asked Questions:")
                for item in faq_items[:2]:
                    question = item.get('question_en', item.get('question_ar', ''))
                    answer = item.get('answer_en', item.get('answer_ar', ''))
                    if question and answer:
                        context_parts.append(f"Q: {question}")
                        context_parts.append(f"A: {answer}")
        
        except Exception as e:
            print(f"Error in get_context: {str(e)}")
            return "Available SDB products include savings programs, family funding, corporate funding, and support services."
        
        return "\n\n".join(context_parts) if context_parts else ""
    
    def _format_product_info(self, product: Dict[str, Any]) -> str:
        """Format product information for display"""
        name = product.get('name_en', product.get('name_ar', ''))
        description = product.get('description_en', product.get('description_ar', ''))
        
        info = f"**{name}**\n"
        info += f"{description}\n\n"
        
        # Add features
        features = product.get('features_en', product.get('features_ar', ''))
        if features:
            info += "Key Features:\n"
            if isinstance(features, str) and features.startswith('['):
                try:
                    features_list = json.loads(features)
                except:
                    features_list = features.split(',') if ',' in features else [features]
            else:
                features_list = features.split(',') if ',' in features else [features]
            
            for feature in features_list:
                if feature and feature.strip():
                    info += f"• {feature.strip()}\n"
            info += "\n"
        
        # Add application URL
        app_url = product.get('application_url', '')
        if app_url:
            info += f"🔗 **Apply Here:** {app_url}\n"
        
        return info
    
    def call_ai_api(self, prompt: str) -> str:
        """Call DeepSeek-R1 API using LangChain ChatHuggingFace with retry logic and circuit breaker"""
        import time
        
        # Check if AI is temporarily disabled due to failures
        if self.ai_disabled_until and time.time() < self.ai_disabled_until:
            print("⚠️ AI temporarily disabled due to repeated failures, using rule-based response")
            return self._get_rule_based_response(prompt)
        
        if not self.chat_model:
            print("⚠️ No chat model available, using rule-based response")
            return self._get_rule_based_response(prompt)
        
        # Try up to 3 times with exponential backoff
        for attempt in range(3):
            try:
                # Create messages for LangChain with conversation history
                messages = [SystemMessage(content=self.system_prompt)]
                
                # Add conversation history to provide context
                for exchange in self.conversation_history[-10:]:  # Last 10 exchanges
                    messages.append(HumanMessage(content=exchange["user"]))
                    messages.append(HumanMessage(content=exchange["assistant"]))
                
                # Add current user message
                messages.append(HumanMessage(content=prompt))
                
                print(f"🤖 Calling DeepSeek-R1 (attempt {attempt + 1}/3) with prompt length: {len(prompt)}")
                
                # Get response from ChatHuggingFace
                ai_msg = self.chat_model.invoke(messages)
                
                if ai_msg and hasattr(ai_msg, 'content'):
                    response_text = ai_msg.content
                    print(f"🤖 DeepSeek-R1 response: '{response_text}'")
                    
                    if response_text and len(response_text.strip()) > 5:
                        # Clean up response by removing <think> tags (for DeepSeek)
                        cleaned_response = self._clean_deepseek_response(response_text)
                        
                        if cleaned_response and len(cleaned_response.strip()) > 5:
                            # Reset failure count on success
                            self.ai_failure_count = 0
                            return cleaned_response.strip()
                
                print("⚠️ DeepSeek-R1 response too short, using rule-based response")
                return self._get_rule_based_response(prompt)
                
            except Exception as e:
                print(f"❌ Error calling DeepSeek-R1 (attempt {attempt + 1}/3): {e}")
                
                if attempt < 2:  # Not the last attempt
                    wait_time = (2 ** attempt) * 2  # 2, 4 seconds
                    print(f"⏳ Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                else:
                    # All attempts failed - implement circuit breaker
                    self.ai_failure_count += 1
                    print(f"❌ All DeepSeek-R1 attempts failed (failure count: {self.ai_failure_count})")
                    
                    # Disable AI for 5 minutes after 3 consecutive failures
                    if self.ai_failure_count >= 3:
                        self.ai_disabled_until = time.time() + 300  # 5 minutes
                        print("🚫 AI disabled for 5 minutes due to repeated failures")
                    
                    return self._get_rule_based_response(prompt)
    
    def _is_valid_response(self, response: str) -> bool:
        """Check if the AI response is valid and makes sense"""
        if not response or len(response.strip()) < 3:
            return False
        
        # Check for common gibberish patterns
        gibberish_patterns = [
            r'^\d+\.\s*[A-Z]\.\s*[A-Z]+\.\s*[A-Z]+\.\s*:',  # Like "1. N. ENER.!. :"
            r'^[A-Z]+\s*[A-Z]+\s*[A-Z]+$',  # All caps words
            r'^[0-9\.\s]+$',  # Just numbers and dots
            r'^[A-Z]\.\s*[A-Z]\.\s*[A-Z]',  # A. B. C pattern
        ]
        
        import re
        for pattern in gibberish_patterns:
            if re.match(pattern, response.strip()):
                print(f"⚠️ Detected gibberish pattern: {pattern}")
                return False
        
        # Check if response has reasonable word structure
        words = response.split()
        if len(words) < 1:  # Allow single word responses
            return False
        
        # Check if it's mostly punctuation or numbers
        alpha_chars = sum(1 for c in response if c.isalpha())
        total_chars = len(response.replace(' ', ''))
        if total_chars > 0 and alpha_chars / total_chars < 0.2:  # More lenient threshold
            print(f"⚠️ Response has too few alphabetic characters: {alpha_chars}/{total_chars}")
            return False
        
        return True
    
    def _is_coherent_response(self, response: str) -> bool:
        """Check if the AI response is coherent and makes sense"""
        if not response or len(response.strip()) < 3:
            return False
        
        # Check for incoherent patterns
        incoherent_patterns = [
            "Who is this?",
            "Me AI : No",
            "I'm not sure what you're talking about",
            "Dawn of a Dream",
            "We'll see ya in two months",
            "hello AI: hello",
            "AI: hello AI: hello"
        ]
        
        response_lower = response.lower()
        for pattern in incoherent_patterns:
            if pattern.lower() in response_lower:
                print(f"⚠️ Detected incoherent pattern: {pattern}")
                return False
        
        # Check if response has reasonable structure
        words = response.split()
        if len(words) < 2:
            return False
        
        # Check if it's mostly punctuation or numbers
        alpha_chars = sum(1 for c in response if c.isalpha())
        total_chars = len(response.replace(' ', ''))
        if total_chars > 0 and alpha_chars / total_chars < 0.5:
            print(f"⚠️ Response has too few alphabetic characters: {alpha_chars}/{total_chars}")
            return False
        
        return True
    
    def _is_appropriate_financial_response(self, response: str) -> bool:
        """Check if the response is appropriate for a financial advisor"""
        if not response or len(response.strip()) < 10:
            return False
        
        # Check for inappropriate meta-commentary
        inappropriate_patterns = [
            "We are adhering",
            "No thinking process",
            "No phrases that explain",
            "Respond in the same language",
            "Direct, professional",
            "Focus only on financial",
            "The customer said",
            "so we greet them",
            "Response:",
            "Okay, the customer",
            "Okay, the user",
            "I need to",
            "The guidelines",
            "I recall",
            "Given the",
            "This sets the stage",
            "First, I should",
            "Key questions",
            "Must remember",
            "I should acknowledge",
            "The company's",
            "Legal structure",
            "For operational",
            "Should ask",
            "Following the guidelines",
            "I'm supposed to",
            "Looking at the",
            "The goal is",
            "Noting an action",
            "Simple and welcoming",
            "Just what SDB would want",
            "I'll start by",
            "I'll model mine",
            "The customer just said",
            "Since I'm supposed to",
            "I need to keep it",
            "No financial advice",
            "Later, once they respond",
            "Noting that I must",
            "For compliance",
            "The tone matches",
            "I'm confirming this"
        ]
        
        response_lower = response.lower()
        for pattern in inappropriate_patterns:
            if pattern.lower() in response_lower:
                print(f"⚠️ Detected inappropriate pattern: {pattern}")
                return False
        
        # Check if response contains financial advisor keywords
        financial_keywords = [
            "loan", "financing", "savings", "investment", "credit", "bank", "financial",
            "funding", "fund", "money", "sar", "ريال", "amount", "cost", "expense",
            "قرض", "تمويل", "ادخار", "استثمار", "ائتمان", "بنك", "مالي", "مبلغ", "مبلغ"
        ]
        
        # Also check for SDB-specific terms
        sdb_keywords = [
            "sdb", "nonprofit", "non-profit", "organization", "charity", "operational",
            "support", "program", "service", "application", "sharia", "compliant",
            "منظمة", "جمعية", "خيرية", "دعم", "برنامج", "خدمة", "طلب"
        ]
        
        has_financial_content = any(keyword in response_lower for keyword in financial_keywords)
        has_sdb_content = any(keyword in response_lower for keyword in sdb_keywords)
        
        if not has_financial_content and not has_sdb_content:
            print("⚠️ Response doesn't contain financial or SDB content")
            return False
        
        return True
    
    def _clean_deepseek_response(self, response: str) -> str:
        """Clean up DeepSeek-R1 response by removing <think> tags and internal reasoning"""
        if not response:
            return response
        
        # Remove <think>...</think> tags and their content
        import re
        cleaned = re.sub(r'<think>.*?</think>', '', response, flags=re.DOTALL)
        
        # Remove any remaining <think> tags without closing tags
        cleaned = re.sub(r'<think>.*$', '', cleaned, flags=re.DOTALL)
        
        # Clean up extra whitespace
        cleaned = cleaned.strip()
        
        print(f"🤖 Cleaned response: '{cleaned}'")
        return cleaned
    
    def _enhance_with_product_urls(self, response: str, user_message: str) -> str:
        """Add relevant product URLs to the response"""
        user_lower = user_message.lower()
        
        # Check for loan-related keywords
        if any(word in user_lower for word in ['loan', 'financing', 'credit', 'قرض', 'تمويل']):
            if 'startup' in user_lower or 'entrepreneur' in user_lower or 'new business' in user_lower or 'رواد الأعمال' in user_lower:
                if '🔗' not in response and 'http' not in response:
                    response += "\n\n🔗 **Entrepreneurs Funding:** https://len.sdb.gov.sa/Guest/Login.aspx?key=76BB3FAE-5FEB-437E-A3CD-432EEE7AB4AA"
            elif 'freelancer' in user_lower or 'freelance' in user_lower or 'work' in user_lower or 'عمل حر' in user_lower:
                if '🔗' not in response and 'http' not in response:
                    response += "\n\n🔗 **Freelancer Funding:** https://lending.sdb.gov.sa/login/unified"
            elif 'family' in user_lower or 'family' in user_lower or 'أسرة' in user_lower or 'low income' in user_lower:
                if '🔗' not in response and 'http' not in response:
                    response += "\n\n🔗 **Family Funding:** https://lending.sdb.gov.sa/login/unified"
            elif 'business' in user_lower or 'company' in user_lower or 'corporate' in user_lower or 'شركة' in user_lower:
                if '🔗' not in response and 'http' not in response:
                    response += "\n\n🔗 **Corporate Funding:** https://len.sdb.gov.sa/Guest/Login.aspx"
        
        # Check for savings-related keywords
        elif any(word in user_lower for word in ['save', 'savings', 'deposit', 'ادخار', 'توفير']):
            if '🔗' not in response and 'http' not in response:
                response += "\n\n🔗 **Zood Savings Program:** https://len.sdb.gov.sa/Guest/Login.aspx?ReturnUrl=%2fRequest%2fLogin.aspxx"
        
        # Check for nonprofit/charity keywords
        elif any(word in user_lower for word in ['nonprofit', 'non-profit', 'charity', 'organization', 'جمعية', 'خيرية', 'منظمة']):
            if '🔗' not in response and 'http' not in response:
                response += "\n\n🔗 **Non-Profit Funding:** https://len.sdb.gov.sa/Guest/Login.aspx"
        
        return response
    
    def _get_rule_based_response(self, prompt: str) -> str:
        """Provide intelligent rule-based responses"""
        # Extract user message from prompt
        user_message = ""
        if "Customer message:" in prompt:
            user_message = prompt.split("Customer message:")[-1].split("\n")[0].strip()
        
        if not user_message:
            return "I'm here to help you with your financial needs. Could you tell me more about what you're looking for?"
        
        user_lower = user_message.lower()
        
        # Check for specific requests
        if any(word in user_lower for word in ['what', 'ماذا', 'products', 'منتجات', 'services', 'خدمات']):
            if any(word in user_lower for word in ['all', 'everything', 'جميع', 'كل']):
                return "We offer a comprehensive range of financial products including savings programs, individual funding, corporate funding, and support services. Let me provide you with more details about our offerings."
            else:
                return "I'd be happy to tell you about our products and services. We offer savings programs, funding solutions for individuals and businesses, and various support services. What specific area are you interested in?"
        
        elif any(word in user_lower for word in ['funding', 'loan', 'financing', 'تمويل', 'قرض']):
            return "I can help you with funding solutions. To provide the best recommendations, could you tell me about your business type, monthly revenue, and the amount of funding you need?"
        
        elif any(word in user_lower for word in ['savings', 'save', 'ادخار', 'توفير']):
            return "Great! I can help you with our savings programs. To recommend the best option, could you tell me your age, monthly income, and savings goals?"
        
        elif any(word in user_lower for word in ['hello', 'hi', 'مرحبا', 'السلام']):
            return "Welcome to Saudi Development Bank! I'm here to help you with your financial needs. How can I assist you today?"
        
        else:
            return "I'm here to help you with your financial needs. Could you tell me more about what you're looking for? I can assist with savings programs, funding solutions, and other financial services."
    
    def chat(self, user_message: str) -> str:
        """Main chat function"""
        try:
            # Detect conversation language
            message_language = self.detect_language(user_message)
            
            if self.conversation_language is None:
                self.conversation_language = message_language
            elif message_language != self.conversation_language:
                self.conversation_language = message_language
            
            # Extract user information
            user_info = self.extract_user_info(user_message)
            self.update_user_profile(user_info)
            
            # Get context from database
            context = self.get_context(user_message)
            
            # Get AI response from DeepSeek-R1
            ai_response = self.call_ai_api(user_message)
            
            # Enhance response with product URLs if relevant
            ai_response = self._enhance_with_product_urls(ai_response, user_message)
            
            # Clean up response
            ai_response = ai_response.replace("English\n", "").replace("Arabic\n", "")
            ai_response = ai_response.replace("English:", "").replace("Arabic:", "")
            ai_response = ai_response.strip()
            
            # Save to conversation history
            self.conversation_history.append({
                "user": user_message,
                "assistant": ai_response
            })
            
            # Keep only last 20 exchanges
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            return ai_response
        
        except Exception as e:
            return f"Sorry, there was an error processing your request: {str(e)}. Please try again."
