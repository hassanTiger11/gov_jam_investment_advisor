#!/usr/bin/env python3
"""
SDB Product Database Interface
Handles all database operations for the SDB Financial Advisor
"""

import sqlite3
import json
import os
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from bs4 import BeautifulSoup

# Add PostgreSQL support
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False
    print("PostgreSQL driver not available, using SQLite only")

@dataclass
class Product:
    """Product data structure"""
    product_id: str
    name_ar: str
    name_en: str
    category: str
    subcategory: str
    description_ar: str
    description_en: str
    features_ar: str
    features_en: str
    target_audience: str
    application_url: str

@dataclass
class EligibilityCriteria:
    """Eligibility criteria structure"""
    criteria_type: str
    criteria_value: str
    description_ar: str
    description_en: str

@dataclass
class FinancialTerm:
    """Financial terms structure"""
    term_type: str
    min_value: float
    max_value: float
    currency: str
    description_ar: str
    description_en: str

@dataclass
class FAQ:
    """FAQ structure"""
    question_ar: str
    question_en: str
    answer_ar: str
    answer_en: str
    category: str
    product_id: Optional[str]
    tags: str

class SDBProductDatabase:
    """Database interface for SDB products - supports both SQLite and PostgreSQL"""
    
    def __init__(self, db_path: str = "sdb_products.db"):
        self.db_path = db_path
        self.conn = None
        self.is_postgres = False
        self._connect()
        self._ensure_tables_exist()
    
    def _connect(self):
        """Connect to database - auto-detect environment"""
        try:
            # Check if we're in production (Render provides DATABASE_URL)
            database_url = os.getenv('DATABASE_URL')
            
            if database_url and POSTGRES_AVAILABLE:
                # Production: Use PostgreSQL
                self.conn = psycopg2.connect(database_url)
                self.conn.autocommit = True
                self.is_postgres = True
                print("✅ Connected to PostgreSQL database (Production)")
            elif POSTGRES_AVAILABLE:
                # Local development: Use PostgreSQL if available
                # You can set up a local PostgreSQL instance
                local_db_url = os.getenv('LOCAL_DATABASE_URL', 'postgresql://postgres:password@localhost:5432/sdb_advisor')
                try:
                    self.conn = psycopg2.connect(local_db_url)
                    self.conn.autocommit = True
                    self.is_postgres = True
                    print("✅ Connected to PostgreSQL database (Local)")
                except Exception as local_error:
                    print(f"⚠️ Local PostgreSQL not available ({local_error}), falling back to SQLite")
                    self.conn = sqlite3.connect(self.db_path)
                    self.conn.row_factory = sqlite3.Row
                    self.is_postgres = False
                    print("✅ Connected to SQLite database (Fallback)")
            else:
                # Fallback: Use SQLite
                self.conn = sqlite3.connect(self.db_path)
                self.conn.row_factory = sqlite3.Row
                self.is_postgres = False
                print("✅ Connected to SQLite database (Fallback)")
                
        except Exception as e:
            print(f"Error connecting to database: {str(e)}")
            raise
    
    def _ensure_tables_exist(self):
        """Create tables if they don't exist and populate with data"""
        try:
            # Create tables
            self._create_tables()
            
            # Check if data exists
            if self._is_database_empty():
                print("📊 Database is empty, populating with SDB products...")
                self._populate_initial_data()
            else:
                print("📊 Database already has data")
                
        except Exception as e:
            print(f"Error ensuring tables exist: {str(e)}")
            raise
    
    def _is_database_empty(self) -> bool:
        """Check if database has any products"""
        try:
            if self.is_postgres:
                cursor = self.conn.cursor(cursor_factory=RealDictCursor)
                cursor.execute("SELECT COUNT(*) FROM products")
                count = cursor.fetchone()['count']
            else:
                cursor = self.conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM products")
                count = cursor.fetchone()[0]
            
            return count == 0
        except:
            return True  # If table doesn't exist, consider it empty
    
    def _populate_initial_data(self):
        """Populate database with initial SDB products from HTML files"""
        try:
            # Extract products from HTML files
            products = self._extract_products_from_html()
            faq_items = self._extract_faq_from_html()
            
            # Insert products
            for product in products:
                self._insert_product(product)
            
            # Insert FAQ items
            for faq in faq_items:
                self._insert_faq(faq)
            
            print(f"✅ Populated database with {len(products)} products and {len(faq_items)} FAQ items")
            
        except Exception as e:
            print(f"Error populating database: {str(e)}")
            # Fallback: try to load from JSON if available
            try:
                products_data = self._load_json_data("data/products.json")
                faq_data = self._load_json_data("data/faq.json")
                
                if products_data.get('products') or faq_data.get('faq'):
                    for product in products_data.get('products', []):
                        self._insert_product(product)
                    for faq in faq_data.get('faq', []):
                        self._insert_faq(faq)
                    print(f"✅ Fallback: Populated from JSON with {len(products_data.get('products', []))} products and {len(faq_data.get('faq', []))} FAQ items")
            except:
                print("⚠️ No data sources available for population")
    
    def _extract_products_from_html(self) -> List[Dict]:
        """Extract products from HTML files in knowledge reference"""
        products = []
        knowledge_ref_path = "database/#knowldge_reference"
        
        if not os.path.exists(knowledge_ref_path):
            print(f"⚠️ Knowledge reference path not found: {knowledge_ref_path}")
            return products
        
        try:
            # Walk through all HTML files
            for root, dirs, files in os.walk(knowledge_ref_path):
                for file in files:
                    if file.endswith('.html'):
                        file_path = os.path.join(root, file)
                        try:
                            product_data = self._parse_html_file(file_path)
                            if product_data:
                                products.append(product_data)
                        except Exception as e:
                            print(f"Error parsing {file}: {str(e)}")
                            continue
            
            print(f"📊 Extracted {len(products)} products from HTML files")
            return products
            
        except Exception as e:
            print(f"Error extracting products from HTML: {str(e)}")
            return products
    
    def _parse_html_file(self, file_path: str) -> Dict:
        """Parse a single HTML file to extract product information"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Extract product information based on file name and content
            filename = os.path.basename(file_path)
            
            # Determine product category from file path
            category = self._determine_category_from_path(file_path)
            subcategory = self._determine_subcategory_from_path(file_path)
            
            # Extract product name (use filename as base)
            product_name = self._extract_product_name_from_filename(filename)
            
            # Extract description from HTML content
            description = self._extract_description_from_html(soup)
            
            # Extract features and other details
            features = self._extract_features_from_html(soup)
            target_audience = self._extract_target_audience_from_html(soup)
            application_url = self._extract_application_url_from_html(soup)
            
            # Generate product ID from filename
            product_id = self._generate_product_id_from_filename(filename)
            
            return {
                'id': product_id,
                'name_ar': product_name,
                'name_en': product_name,  # Same for now, can be enhanced
                'category': category,
                'subcategory': subcategory,
                'description_ar': description,
                'description_en': description,
                'features_ar': features,
                'features_en': features,
                'target_audience': target_audience,
                'application_url': application_url,
                'eligibility': self._extract_eligibility_from_html(soup),
                'financial_terms': self._extract_financial_terms_from_html(soup)
            }
            
        except Exception as e:
            print(f"Error parsing HTML file {file_path}: {str(e)}")
            return None
    
    def _determine_category_from_path(self, file_path: str) -> str:
        """Determine product category from file path"""
        path_lower = file_path.lower()
        
        if 'individual' in path_lower:
            return 'Individual Services'
        elif 'corporate' in path_lower:
            return 'Corporate Services'
        elif 'funding' in path_lower:
            return 'Funding Services'
        else:
            return 'Other'
    
    def _determine_subcategory_from_path(self, file_path: str) -> str:
        """Determine product subcategory from file path"""
        path_lower = file_path.lower()
        
        if 'saving' in path_lower or 'zood' in path_lower:
            return 'Savings Programs'
        elif 'family' in path_lower:
            return 'Family Funding'
        elif 'startup' in path_lower:
            return 'Startup Funding'
        elif 'excellence' in path_lower:
            return 'Excellence Funding'
        elif 'esport' in path_lower or 'gaming' in path_lower:
            return 'E-sports & Gaming'
        elif 'franchise' in path_lower:
            return 'Franchise Support'
        elif 'empretec' in path_lower:
            return 'Training Programs'
        else:
            return 'General'
    
    def _extract_product_name_from_filename(self, filename: str) -> str:
        """Extract product name from filename"""
        # Remove .html extension and clean up
        name = filename.replace('.html', '')
        
        # Remove SDB prefix and other common prefixes
        name = re.sub(r'^SDB[_\s]*', '', name)
        name = re.sub(r'^[^_]*[_\s]*', '', name)  # Remove first part before underscore
        
        # Convert underscores to spaces and title case
        name = name.replace('_', ' ').replace('  ', ' ').strip()
        name = ' '.join(word.capitalize() for word in name.split())
        
        return name
    
    def _extract_description_from_html(self, soup: BeautifulSoup) -> str:
        """Extract product description from HTML content"""
        # Look for common description patterns
        description_selectors = [
            'p', 'div.description', '.content', '.description',
            'h2', 'h3', '.info', '.details'
        ]
        
        description = ""
        for selector in description_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text().strip()
                if len(text) > 50:  # Look for substantial content
                    description = text
                    break
            if description:
                break
        
        # Clean up description
        description = re.sub(r'\s+', ' ', description).strip()
        if len(description) > 500:
            description = description[:500] + "..."
        
        return description
    
    def _extract_features_from_html(self, soup: BeautifulSoup) -> str:
        """Extract product features from HTML content"""
        features = []
        
        # Look for lists or feature sections
        lists = soup.find_all(['ul', 'ol'])
        for ul in lists:
            items = ul.find_all('li')
            for item in items:
                feature_text = item.get_text().strip()
                if feature_text and len(feature_text) > 10:
                    features.append(feature_text)
        
        return '; '.join(features[:5])  # Limit to 5 features
    
    def _extract_target_audience_from_html(self, soup: BeautifulSoup) -> str:
        """Extract target audience from HTML content"""
        text = soup.get_text().lower()
        
        if 'individual' in text or 'person' in text:
            return 'Individuals'
        elif 'company' in text or 'business' in text or 'corporate' in text:
            return 'Businesses'
        elif 'startup' in text:
            return 'Startups'
        elif 'family' in text:
            return 'Families'
        else:
            return 'General'
    
    def _extract_application_url_from_html(self, soup: BeautifulSoup) -> str:
        """Extract application URL from HTML content"""
        # Look for links
        links = soup.find_all('a', href=True)
        for link in links:
            href = link['href']
            if any(keyword in href.lower() for keyword in ['apply', 'application', 'register', 'form']):
                return href
        
        # Look for buttons or text that might indicate application process
        buttons = soup.find_all(['button', 'input'])
        for button in buttons:
            text = button.get_text().lower()
            if any(keyword in text for keyword in ['apply', 'register', 'submit']):
                # Return a placeholder URL that can be updated
                return f"https://sdb.gov.sa/apply/{self._generate_product_id_from_filename('placeholder')}"
        
        return ""  # No URL found
    
    def _extract_eligibility_from_html(self, soup: BeautifulSoup) -> Dict:
        """Extract eligibility criteria from HTML content"""
        eligibility = {}
        text = soup.get_text().lower()
        
        # Common eligibility patterns
        if 'age' in text:
            eligibility['age'] = '18-65 years'
        if 'income' in text:
            eligibility['income'] = 'Minimum income required'
        if 'citizen' in text:
            eligibility['citizenship'] = 'Saudi citizen or resident'
        if 'business' in text:
            eligibility['business_status'] = 'Registered business'
        
        return eligibility
    
    def _extract_financial_terms_from_html(self, soup: BeautifulSoup) -> Dict:
        """Extract financial terms from HTML content"""
        terms = {}
        text = soup.get_text()
        
        # Look for amount ranges (e.g., "50,000 - 5,000,000 SAR")
        amount_pattern = r'(\d{1,3}(?:,\d{3})*)\s*-\s*(\d{1,3}(?:,\d{3})*)\s*(SAR|ريال)'
        matches = re.findall(amount_pattern, text)
        
        if matches:
            terms['loan_amount'] = f"{matches[0][0]}-{matches[0][1]} {matches[0][2]}"
        
        # Look for interest rates
        interest_pattern = r'(\d+(?:\.\d+)?)\s*%'
        interest_matches = re.findall(interest_pattern, text)
        if interest_matches:
            terms['interest_rate'] = f"{interest_matches[0]}%"
        
        return terms
    
    def _generate_product_id_from_filename(self, filename: str) -> str:
        """Generate a product ID from filename"""
        # Remove .html and convert to lowercase with underscores
        product_id = filename.replace('.html', '').lower()
        product_id = re.sub(r'[^a-z0-9_]', '_', product_id)
        product_id = re.sub(r'_+', '_', product_id)  # Replace multiple underscores with single
        product_id = product_id.strip('_')
        
        return product_id
    
    def _extract_faq_from_html(self) -> List[Dict]:
        """Extract FAQ items from HTML files"""
        faq_items = []
        
        # For now, create some basic FAQ items
        # This can be enhanced to parse actual FAQ content from HTML
        basic_faq = [
            {
                'question_ar': 'ما هي متطلبات التقديم؟',
                'question_en': 'What are the application requirements?',
                'answer_ar': 'تختلف المتطلبات حسب نوع المنتج المطلوب',
                'answer_en': 'Requirements vary depending on the product type',
                'category': 'General',
                'product_id': '',
                'tags': 'requirements, application'
            },
            {
                'question_ar': 'كم يستغرق وقت الموافقة؟',
                'question_en': 'How long does approval take?',
                'answer_ar': 'عادة ما تستغرق العملية من 5-10 أيام عمل',
                'answer_en': 'The process usually takes 5-10 business days',
                'category': 'General',
                'product_id': '',
                'tags': 'timeline, approval'
            }
        ]
        
        return basic_faq
    
    def _insert_product(self, product_data: dict):
        """Insert a single product into the database"""
        try:
            # Insert into products table - use different syntax for SQLite vs PostgreSQL
            if self.is_postgres:
                product_query = """
                    INSERT INTO products (product_id, name_ar, name_en, category, subcategory, 
                                        description_ar, description_en, features_ar, features_en, 
                                        target_audience, application_url)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (product_id) DO UPDATE SET
                        name_ar = EXCLUDED.name_ar,
                        name_en = EXCLUDED.name_en,
                        category = EXCLUDED.category,
                        subcategory = EXCLUDED.subcategory,
                        description_ar = EXCLUDED.description_ar,
                        description_en = EXCLUDED.description_en,
                        features_ar = EXCLUDED.features_ar,
                        features_en = EXCLUDED.features_en,
                        target_audience = EXCLUDED.target_audience,
                        application_url = EXCLUDED.application_url
                """
            else:
                # SQLite syntax
                product_query = """
                    INSERT OR REPLACE INTO products (product_id, name_ar, name_en, category, subcategory, 
                                                    description_ar, description_en, features_ar, features_en, 
                                                    target_audience, application_url)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
            
            product_params = (
                product_data.get('id', ''),
                product_data.get('name_ar', ''),
                product_data.get('name_en', ''),
                product_data.get('category', ''),
                product_data.get('subcategory', ''),
                product_data.get('description_ar', ''),
                product_data.get('description_en', ''),
                product_data.get('features_ar', ''),
                product_data.get('features_en', ''),
                product_data.get('target_audience', ''),
                product_data.get('application_url', '')
            )
            
            self._execute_query(product_query, product_params)
            
            # Insert eligibility criteria if exists
            if 'eligibility' in product_data and product_data['eligibility']:
                for criteria_type, criteria_value in product_data['eligibility'].items():
                    if self.is_postgres:
                        criteria_query = """
                            INSERT INTO eligibility_criteria (product_id, criteria_type, criteria_value)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (product_id, criteria_type) DO UPDATE SET
                                criteria_value = EXCLUDED.criteria_value
                        """
                    else:
                        criteria_query = """
                            INSERT OR REPLACE INTO eligibility_criteria (product_id, criteria_type, criteria_value)
                            VALUES (?, ?, ?)
                        """
                    
                    self._execute_query(criteria_query, (
                        product_data.get('id', ''),
                        criteria_type,
                        criteria_value
                    ))
            
            # Insert financial terms if exists
            if 'financial_terms' in product_data and product_data['financial_terms']:
                for term_type, term_value in product_data['financial_terms'].items():
                    if self.is_postgres:
                        financial_query = """
                            INSERT INTO financial_terms (product_id, term_type, min_value, max_value, currency)
                            VALUES (%s, %s, %s, %s, %s)
                            ON CONFLICT (product_id, term_type) DO UPDATE SET
                                min_value = EXCLUDED.min_value,
                                max_value = EXCLUDED.max_value,
                                currency = EXCLUDED.currency
                        """
                    else:
                        financial_query = """
                            INSERT OR REPLACE INTO financial_terms (product_id, term_type, min_value, max_value, currency)
                            VALUES (?, ?, ?, ?, ?)
                        """
                    
                    # Parse financial terms (e.g., "50000-5000000 SAR")
                    min_val, max_val, currency = self._parse_financial_term(term_value)
                    
                    self._execute_query(financial_query, (
                        product_data.get('id', ''),
                        term_type,
                        min_val,
                        max_val,
                        currency
                    ))
                    
        except Exception as e:
            print(f"Error inserting product {product_data.get('id', 'unknown')}: {str(e)}")
    
    def _insert_faq(self, faq_data: dict):
        """Insert a single FAQ item into the database"""
        try:
            if self.is_postgres:
                faq_query = """
                    INSERT INTO faq (question_ar, question_en, answer_ar, answer_en, category, product_id, tags)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (question_en) DO UPDATE SET
                        question_ar = EXCLUDED.question_ar,
                        answer_ar = EXCLUDED.answer_ar,
                        answer_en = EXCLUDED.answer_en,
                        category = EXCLUDED.category,
                        product_id = EXCLUDED.product_id,
                        tags = EXCLUDED.tags
                """
            else:
                faq_query = """
                    INSERT OR REPLACE INTO faq (question_ar, question_en, answer_ar, answer_en, category, product_id, tags)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """
            
            faq_params = (
                faq_data.get('question_ar', ''),
                faq_data.get('question_en', ''),
                faq_data.get('answer_ar', ''),
                faq_data.get('answer_en', ''),
                faq_data.get('category', ''),
                faq_data.get('product_id', ''),
                faq_data.get('tags', '')
            )
            
            self._execute_query(faq_query, faq_params)
            
        except Exception as e:
            print(f"Error inserting FAQ: {str(e)}")
    
    def _parse_financial_term(self, term_value: str) -> tuple:
        """Parse financial term string into min, max, currency"""
        try:
            # Handle format like "50000-5000000 SAR"
            if '-' in term_value:
                parts = term_value.split('-')
                min_val = float(parts[0].strip())
                remaining = parts[1].strip()
                # Extract number and currency
                import re
                match = re.match(r'([\d,]+)\s*(.*)', remaining)
                if match:
                    max_val = float(match.group(1).replace(',', ''))
                    currency = match.group(2).strip()
                else:
                    max_val = 0
                    currency = 'SAR'
            else:
                min_val = max_val = 0
                currency = 'SAR'
            
            return min_val, max_val, currency
        except:
            return 0, 0, 'SAR'
    
    def _create_tables(self):
        """Create database tables if they don't exist"""
        try:
            # Products table
            products_table = """
                CREATE TABLE IF NOT EXISTS products (
                    product_id TEXT PRIMARY KEY,
                    name_ar TEXT,
                    name_en TEXT,
                    category TEXT,
                    subcategory TEXT,
                    description_ar TEXT,
                    description_en TEXT,
                    features_ar TEXT,
                    features_en TEXT,
                    target_audience TEXT,
                    application_url TEXT
                )
            """
            
            # Categories table
            categories_table = """
                CREATE TABLE IF NOT EXISTS categories (
                    id SERIAL PRIMARY KEY,
                    category_name_ar TEXT,
                    category_name_en TEXT UNIQUE
                )
            """
            
            # Eligibility criteria table
            eligibility_table = """
                CREATE TABLE IF NOT EXISTS eligibility_criteria (
                    id SERIAL PRIMARY KEY,
                    product_id TEXT REFERENCES products(product_id),
                    criteria_type TEXT,
                    criteria_value TEXT,
                    UNIQUE(product_id, criteria_type)
                )
            """
            
            # Financial terms table
            financial_terms_table = """
                CREATE TABLE IF NOT EXISTS financial_terms (
                    id SERIAL PRIMARY KEY,
                    product_id TEXT REFERENCES products(product_id),
                    term_type TEXT,
                    min_value REAL,
                    max_value REAL,
                    currency TEXT,
                    UNIQUE(product_id, term_type)
                )
            """
            
            # FAQ table
            faq_table = """
                CREATE TABLE IF NOT EXISTS faq (
                    id SERIAL PRIMARY KEY,
                    question_ar TEXT,
                    question_en TEXT UNIQUE,
                    answer_ar TEXT,
                    answer_en TEXT,
                    category TEXT,
                    product_id TEXT,
                    tags TEXT
                )
            """
            
            # Execute table creation queries
            tables = [products_table, categories_table, eligibility_table, financial_terms_table, faq_table]
            
            for table_query in tables:
                # Adjust syntax for SQLite vs PostgreSQL
                if not self.is_postgres:
                    # SQLite adjustments
                    table_query = table_query.replace('SERIAL PRIMARY KEY', 'INTEGER PRIMARY KEY AUTOINCREMENT')
                    table_query = table_query.replace('REFERENCES products(product_id)', 'REFERENCES products(product_id)')
                
                self._execute_query(table_query)
            
            print("✅ Database tables created successfully")
            
        except Exception as e:
            print(f"Error creating tables: {str(e)}")
            raise
    
    def _load_json_data(self, file_path: str) -> dict:
        """Load JSON data from file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: {file_path} not found")
            return {}
        except Exception as e:
            print(f"Error loading {file_path}: {str(e)}")
            return {}
    
    def _execute_query(self, query: str, params: tuple = ()) -> List:
        """Execute query and return results"""
        try:
            if self.is_postgres:
                cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            else:
                cursor = self.conn.cursor()
            
            cursor.execute(query, params)
            return cursor.fetchall()
        except Exception as e:
            print(f"Database query error: {str(e)}")
            return []
    
    def search_products(self, query: str, user_profile=None, limit: int = 5) -> List[Dict[str, Any]]:
        """Search products based on query and user profile"""
        
        # Check if this is a comprehensive request
        comprehensive_keywords = ['all', 'list', 'services', 'products', 'everything', 'complete',
                                 'جميع', 'قائمة', 'خدمات', 'منتجات', 'كل', 'كامل']
        
        if any(keyword in query.lower() for keyword in comprehensive_keywords):
            # For comprehensive requests, return all products
            return self.get_all_products()
        
        search_terms = query.lower().split()
        
        # Build search query
        where_conditions = []
        params = []
        
        for term in search_terms:
            where_conditions.append("""
                (LOWER(p.name_ar) LIKE ? OR 
                 LOWER(p.name_en) LIKE ? OR 
                 LOWER(p.description_ar) LIKE ? OR 
                 LOWER(p.description_en) LIKE ? OR 
                 LOWER(p.features_ar) LIKE ? OR 
                 LOWER(p.features_en) LIKE ? OR 
                 LOWER(p.category) LIKE ? OR 
                 LOWER(p.subcategory) LIKE ? OR 
                 LOWER(p.target_audience) LIKE ?)
            """)
            params.extend([f"%{term}%"] * 9)
        
        # Add user profile filters
        if user_profile:
            if user_profile.age:
                if user_profile.age < 25:
                    where_conditions.append("p.target_audience LIKE '%شاب%' OR p.target_audience LIKE '%young%'")
                elif user_profile.age > 50:
                    where_conditions.append("p.target_audience LIKE '%أسرة%' OR p.target_audience LIKE '%family%'")
            
            if user_profile.employment_status:
                if user_profile.employment_status.lower() in ['employed', 'موظف']:
                    where_conditions.append("(p.category = 'Individuals Services' OR p.category = 'Savings Programs')")
                elif user_profile.employment_status.lower() in ['entrepreneur', 'رائد أعمال', 'business owner']:
                    where_conditions.append("(p.category = 'Corporate Services' OR p.category = 'Support Services')")
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        query_sql = f"""
            SELECT p.product_id, p.name_ar, p.name_en, p.category, p.subcategory, 
                   p.description_ar, p.description_en, p.features_ar, p.features_en, 
                   p.target_audience, p.application_url, p.created_at, p.updated_at,
                   GROUP_CONCAT(e.criteria_type || ':' || e.criteria_value, ';') as eligibility,
                   GROUP_CONCAT(f.term_type || ':' || f.min_value || '-' || f.max_value || f.currency, ';') as financial_terms
            FROM products p
            LEFT JOIN eligibility_criteria e ON p.product_id = e.product_id
            LEFT JOIN financial_terms f ON p.product_id = f.product_id
            WHERE {where_clause}
            GROUP BY p.product_id, p.name_ar, p.name_en, p.category, p.subcategory, 
                     p.description_ar, p.description_en, p.features_ar, p.features_en, 
                     p.target_audience, p.application_url, p.created_at, p.updated_at
            ORDER BY 
                CASE WHEN LOWER(p.name_ar) LIKE ? THEN 1 ELSE 2 END,
                CASE WHEN LOWER(p.description_ar) LIKE ? THEN 1 ELSE 2 END
            LIMIT ?
        """
        
        # Add ordering parameters
        params.extend([f"%{query.lower()}%", f"%{query.lower()}%", limit])
        
        results = self._execute_query(query_sql, tuple(params))
        
        # Convert to dictionaries and add eligibility/financial terms
        products = []
        for row in results:
            product_dict = dict(row)
            
            # Parse eligibility criteria
            eligibility = {}
            if product_dict['eligibility']:
                for item in product_dict['eligibility'].split(';'):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        eligibility[key] = value
            
            # Parse financial terms
            financial_terms = {}
            if product_dict['financial_terms']:
                for item in product_dict['financial_terms'].split(';'):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        financial_terms[key] = value
            
            product_dict['eligibility'] = eligibility
            product_dict['financial_terms'] = financial_terms
            
            products.append(product_dict)
        
        return products
    
    def get_product_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get product by ID"""
        query = """
            SELECT p.product_id, p.name_ar, p.name_en, p.category, p.subcategory, 
                   p.description_ar, p.description_en, p.features_ar, p.features_en, 
                   p.target_audience, p.application_url, p.created_at, p.updated_at,
                   GROUP_CONCAT(e.criteria_type || ':' || e.criteria_value, ';') as eligibility,
                   GROUP_CONCAT(f.term_type || ':' || f.min_value || '-' || f.max_value || f.currency, ';') as financial_terms
            FROM products p
            LEFT JOIN eligibility_criteria e ON p.product_id = e.product_id
            LEFT JOIN financial_terms f ON p.product_id = f.product_id
            WHERE p.product_id = ?
            GROUP BY p.product_id, p.name_ar, p.name_en, p.category, p.subcategory, 
                     p.description_ar, p.description_en, p.features_ar, p.features_en, 
                     p.target_audience, p.application_url, p.created_at, p.updated_at
        """
        
        results = self._execute_query(query, (product_id,))
        
        if results:
            product_dict = dict(results[0])
            
            # Parse eligibility criteria
            eligibility = {}
            if product_dict['eligibility']:
                for item in product_dict['eligibility'].split(';'):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        eligibility[key] = value
            
            # Parse financial terms
            financial_terms = {}
            if product_dict['financial_terms']:
                for item in product_dict['financial_terms'].split(';'):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        financial_terms[key] = value
            
            product_dict['eligibility'] = eligibility
            product_dict['financial_terms'] = financial_terms
            
            return product_dict
        
        return None
    
    def get_products_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all products in a category"""
        query = """
            SELECT p.product_id, p.name_ar, p.name_en, p.category, p.subcategory, 
                   p.description_ar, p.description_en, p.features_ar, p.features_en, 
                   p.target_audience, p.application_url, p.created_at, p.updated_at,
                   GROUP_CONCAT(e.criteria_type || ':' || e.criteria_value, ';') as eligibility,
                   GROUP_CONCAT(f.term_type || ':' || f.min_value || '-' || f.max_value || f.currency, ';') as financial_terms
            FROM products p
            LEFT JOIN eligibility_criteria e ON p.product_id = e.product_id
            LEFT JOIN financial_terms f ON p.product_id = f.product_id
            WHERE p.category = ?
            GROUP BY p.product_id, p.name_ar, p.name_en, p.category, p.subcategory, 
                     p.description_ar, p.description_en, p.features_ar, p.features_en, 
                     p.target_audience, p.application_url, p.created_at, p.updated_at
            ORDER BY p.name_ar
        """
        
        results = self._execute_query(query, (category,))
        
        products = []
        for row in results:
            product_dict = dict(row)
            
            # Parse eligibility criteria
            eligibility = {}
            if product_dict['eligibility']:
                for item in product_dict['eligibility'].split(';'):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        eligibility[key] = value
            
            # Parse financial terms
            financial_terms = {}
            if product_dict['financial_terms']:
                for item in product_dict['financial_terms'].split(';'):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        financial_terms[key] = value
            
            product_dict['eligibility'] = eligibility
            product_dict['financial_terms'] = financial_terms
            
            products.append(product_dict)
        
        return products
    
    def search_faq(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Search FAQ based on query"""
        search_terms = query.lower().split()
        
        where_conditions = []
        params = []
        
        for term in search_terms:
            where_conditions.append("""
                (LOWER(question_ar) LIKE ? OR 
                 LOWER(question_en) LIKE ? OR 
                 LOWER(answer_ar) LIKE ? OR 
                 LOWER(answer_en) LIKE ? OR 
                 LOWER(tags) LIKE ?)
            """)
            params.extend([f"%{term}%"] * 5)
        
        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
        
        query_sql = f"""
            SELECT * FROM faq
            WHERE {where_clause}
            ORDER BY 
                CASE WHEN LOWER(question_ar) LIKE ? THEN 1 ELSE 2 END,
                CASE WHEN LOWER(answer_ar) LIKE ? THEN 1 ELSE 2 END
            LIMIT ?
        """
        
        # Add ordering parameters
        params.extend([f"%{query.lower()}%", f"%{query.lower()}%", limit])
        
        results = self._execute_query(query_sql, tuple(params))
        
        return [dict(row) for row in results]
    
    def get_categories(self) -> List[Dict[str, str]]:
        """Get all categories"""
        query = """
            SELECT DISTINCT category, 
                   COUNT(*) as product_count
            FROM products 
            GROUP BY category
            ORDER BY category
        """
        
        results = self._execute_query(query)
        
        return [dict(row) for row in results]
    
    def get_eligibility_criteria(self, product_id: str) -> List[Dict[str, Any]]:
        """Get eligibility criteria for a product"""
        query = """
            SELECT * FROM eligibility_criteria
            WHERE product_id = ?
            ORDER BY criteria_type
        """
        
        results = self._execute_query(query, (product_id,))
        
        return [dict(row) for row in results]
    
    def get_financial_terms(self, product_id: str) -> List[Dict[str, Any]]:
        """Get financial terms for a product"""
        query = """
            SELECT * FROM financial_terms
            WHERE product_id = ?
            ORDER BY term_type
        """
        
        results = self._execute_query(query, (product_id,))
        
        return [dict(row) for row in results]
    
    def get_all_products(self) -> List[Dict[str, Any]]:
        """Get all products from the database"""
        query = """
            SELECT p.*, 
                   c.category_name_ar, c.category_name_en,
                   GROUP_CONCAT(DISTINCT ec.criteria_type || ': ' || ec.criteria_value) as eligibility,
                   GROUP_CONCAT(DISTINCT ft.term_type || ': ' || ft.min_value || '-' || ft.max_value || ' ' || ft.currency) as financial_terms
            FROM products p
            LEFT JOIN categories c ON p.category = c.category_name_en
            LEFT JOIN eligibility_criteria ec ON p.product_id = ec.product_id
            LEFT JOIN financial_terms ft ON p.product_id = ft.product_id
            GROUP BY p.product_id
            ORDER BY p.category, p.name_en
        """
        
        results = self._execute_query(query)
        
        # Convert to list of dictionaries with proper structure
        products = []
        for row in results:
            product_dict = dict(row)
            
            # Parse eligibility if exists
            if product_dict.get('eligibility'):
                eligibility_dict = {}
                for item in product_dict['eligibility'].split(','):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        eligibility_dict[key.strip()] = value.strip()
                product_dict['eligibility'] = eligibility_dict
            
            # Parse financial terms if exists
            if product_dict.get('financial_terms'):
                financial_dict = {}
                for item in product_dict['financial_terms'].split(','):
                    if ':' in item:
                        key, value = item.split(':', 1)
                        financial_dict[key.strip()] = value.strip()
                product_dict['financial_terms'] = financial_dict
            
            products.append(product_dict)
        
        return products
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()

# For backward compatibility with existing JSON-based code
class SDBProductDatabaseLegacy:
    """Legacy JSON-based database interface for backward compatibility"""
    
    def __init__(self):
        self.products = self._load_json_data("data/products.json")
        self.faq = self._load_json_data("data/faq.json")
    
    def _load_json_data(self, file_path: str) -> List[Dict]:
        """Load JSON data from file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: {file_path} not found, using empty list")
            return []
        except Exception as e:
            print(f"Error loading {file_path}: {str(e)}")
            return []
    
    def search_products(self, query: str, user_profile=None, limit: int = 5) -> List[Dict]:
        """Search products using simple text matching"""
        results = []
        query_lower = query.lower()
        
        # Check if this is a comprehensive request
        comprehensive_keywords = ['all', 'list', 'services', 'products', 'everything', 'complete',
                                  'جميع', 'قائمة', 'خدمات', 'منتجات', 'كل', 'كامل']
        
        if any(keyword in query_lower for keyword in comprehensive_keywords):
            # For comprehensive requests, return all products
            return self.products
        
        for product in self.products:
            score = 0
            
            # Check name matches
            if query_lower in product.get('name_ar', '').lower():
                score += 3
            if query_lower in product.get('name_en', '').lower():
                score += 3
            
            # Check description matches
            if query_lower in product.get('description_ar', '').lower():
                score += 2
            if query_lower in product.get('description_en', '').lower():
                score += 2
            
            # Check features matches
            if query_lower in product.get('features_ar', '').lower():
                score += 1
            if query_lower in product.get('features_en', '').lower():
                score += 1
            
            if score > 0:
                product['search_score'] = score
                results.append(product)
        
        # Sort by score and return top results
        results.sort(key=lambda x: x.get('search_score', 0), reverse=True)
        return results[:limit]
    
    def search_faq(self, query: str, limit: int = 2) -> List[Dict]:
        """Search FAQ using simple text matching"""
        results = []
        query_lower = query.lower()
        
        for item in self.faq:
            score = 0
            
            # Check question matches
            if query_lower in item.get('question_ar', '').lower():
                score += 2
            if query_lower in item.get('question_en', '').lower():
                score += 2
            
            # Check answer matches
            if query_lower in item.get('answer_ar', '').lower():
                score += 1
            if query_lower in item.get('answer_en', '').lower():
                score += 1
            
            if score > 0:
                item['search_score'] = score
                results.append(item)
        
        # Sort by score and return top results
        results.sort(key=lambda x: x.get('search_score', 0), reverse=True)
        return results[:limit]
    
    def get_all_products(self) -> List[Dict]:
        """Get all products from JSON data"""
        return self.products
