"""
Database service for SDB products and FAQ data
Simplified and clean database interface
"""

import sqlite3
import json
import os
from typing import List, Dict, Any, Optional
from contextlib import contextmanager


class SDBDatabase:
    """Clean database interface for SDB products"""
    
    def __init__(self, db_path: str = "sdb_products.db"):
        self.db_path = db_path
        self._ensure_database_exists()
    
    def _ensure_database_exists(self):
        """Create database and tables if they don't exist"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Products table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS products (
                    product_id TEXT PRIMARY KEY,
                    name_ar TEXT NOT NULL,
                    name_en TEXT,
                    category TEXT NOT NULL,
                    subcategory TEXT,
                    description_ar TEXT,
                    description_en TEXT,
                    features_ar TEXT,
                    features_en TEXT,
                    target_audience TEXT,
                    application_url TEXT,
                    eligibility TEXT,
                    financial_terms TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # FAQ table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS faq (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_ar TEXT NOT NULL,
                    question_en TEXT,
                    answer_ar TEXT NOT NULL,
                    answer_en TEXT,
                    category TEXT,
                    product_id TEXT,
                    tags TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            
            # Check if database is empty and populate if needed
            cursor.execute("SELECT COUNT(*) FROM products")
            if cursor.fetchone()[0] == 0:
                self._populate_initial_data(conn)
    
    @contextmanager
    def _get_connection(self):
        """Get database connection with proper cleanup"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _populate_initial_data(self, conn):
        """Populate database with initial SDB products"""
        cursor = conn.cursor()
        
        # Sample SDB products
        products = [
            {
                "product_id": "zood_savings",
                "name_ar": "برنامج زود الادخاري",
                "name_en": "Zood Savings Program",
                "category": "Individuals Services",
                "subcategory": "Savings Program",
                "description_ar": "برنامج ادخاري مدعوم يستهدف عملاء بنك التنمية الاجتماعية، يساعدهم على ادخار مبالغ مالية شهرية تغطي احتياجاتهم المستقبلية على المدى القصير من خلال خطة ادخارية مبسّطة.",
                "description_en": "A supported savings program targeting SDB customers, helping them save monthly amounts to cover their future short-term needs through a simplified savings plan.",
                "features_ar": "متوافق مع الشريعة الإسلامية، ادخار شهري مدعوم، تطبيق إلكتروني، حوافز مالية",
                "features_en": "Sharia compliant, supported monthly savings, electronic application, financial incentives",
                "target_audience": "SDB customers",
                "application_url": "https://len.sdb.gov.sa/Guest/Login.aspx?ReturnUrl=%2fRequest%2fLogin.aspx",
                "eligibility": json.dumps({"age": "18-65", "customer_type": "SDB customer"}),
                "financial_terms": json.dumps({"min_monthly_savings": 100, "max_monthly_savings": 5000, "currency": "SAR"})
            },
            {
                "product_id": "family_funding",
                "name_ar": "تمويل الأسرة",
                "name_en": "Family Funding",
                "category": "Individuals Services",
                "subcategory": "Social Funding",
                "description_ar": "تمويل مخصص للأسر ذات الدخل المحدود بهدف مساعدتها على تغطية احتياجاتها الأساسية وتحقيق الاستقرار المعيشي.",
                "description_en": "Funding dedicated to low-income families to help them cover their basic needs and achieve living stability.",
                "features_ar": "تمويل يبدأ من 18 ألف ويصل إلى 100 ألف ريال، إجراءات سهلة وسريعة، تطبيق إلكتروني",
                "features_en": "Funding from 18,000 to 100,000 SAR, easy and fast procedures, electronic application",
                "target_audience": "Low-income families",
                "application_url": "https://lending.sdb.gov.sa/login/unified",
                "eligibility": json.dumps({"age": "21-60", "income": "low_income", "nationality": "saudi"}),
                "financial_terms": json.dumps({"min_amount": 18000, "max_amount": 100000, "currency": "SAR"})
            },
            {
                "product_id": "excellence_funding",
                "name_ar": "تمويل التميز للشركات",
                "name_en": "Excellence Funding for Companies",
                "category": "Corporate Services",
                "subcategory": "Company Funding",
                "description_ar": "برنامج تمويلي يهدف إلى دعم الشركات الصغيرة والمتوسطة في المملكة العربية السعودية من خلال تمويل مرن وميسر.",
                "description_en": "A funding program aimed at supporting small and medium companies in Saudi Arabia through flexible and accessible financing.",
                "features_ar": "تمويل مرن للشركات، إجراءات مبسطة، دعم شامل للمشاريع",
                "features_en": "Flexible funding for companies, simplified procedures, comprehensive project support",
                "target_audience": "Small and medium companies",
                "application_url": "https://len.sdb.gov.sa/Guest/Login.aspx?ReturnUrl=%2fRequest%2fLogin.aspx",
                "eligibility": json.dumps({"company_size": "small_medium", "registration": "commercial_register"}),
                "financial_terms": json.dumps({"min_amount": 50000, "max_amount": 5000000, "currency": "SAR"})
            }
        ]
        
        # Insert products
        for product in products:
            cursor.execute('''
                INSERT INTO products (product_id, name_ar, name_en, category, subcategory,
                                   description_ar, description_en, features_ar, features_en,
                                   target_audience, application_url, eligibility, financial_terms)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                product["product_id"], product["name_ar"], product["name_en"],
                product["category"], product["subcategory"], product["description_ar"],
                product["description_en"], product["features_ar"], product["features_en"],
                product["target_audience"], product["application_url"],
                product["eligibility"], product["financial_terms"]
            ))
        
        # Sample FAQ items
        faq_items = [
            ("كيف يمكنني التقديم على منتجات البنك؟", "How can I apply for bank products?",
             "يمكن التقديم إلكترونيًا من خلال الموقع الإلكتروني للبنك دون الحاجة لزيارة الفروع.",
             "You can apply electronically through the bank's website without the need to visit branches.",
             "General", None, "application,electronic"),
            ("ما هي متطلبات التقديم الأساسية؟", "What are the basic application requirements?",
             "تختلف المتطلبات حسب نوع المنتج، لكن تشمل عادة الهوية الوطنية، إثبات الدخل، والسجل التجاري للشركات.",
             "Requirements vary by product type, but usually include national ID, income proof, and commercial registration for companies.",
             "General", None, "requirements,documents")
        ]
        
        for faq in faq_items:
            cursor.execute('''
                INSERT INTO faq (question_ar, question_en, answer_ar, answer_en, category, product_id, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', faq)
        
        conn.commit()
        print("✅ Database populated with initial data")
    
    def search_products(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search products based on query"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if this is a comprehensive request
            comprehensive_keywords = ['all', 'list', 'services', 'products', 'everything', 'complete',
                                     'جميع', 'قائمة', 'خدمات', 'منتجات', 'كل', 'كامل']
            
            if any(keyword in query.lower() for keyword in comprehensive_keywords):
                cursor.execute("SELECT * FROM products ORDER BY name_ar")
            else:
                search_terms = query.lower().split()
                where_conditions = []
                params = []
                
                for term in search_terms:
                    where_conditions.append("""
                        (LOWER(name_ar) LIKE ? OR 
                         LOWER(name_en) LIKE ? OR 
                         LOWER(description_ar) LIKE ? OR 
                         LOWER(description_en) LIKE ? OR 
                         LOWER(features_ar) LIKE ? OR 
                         LOWER(features_en) LIKE ? OR 
                         LOWER(category) LIKE ? OR 
                         LOWER(subcategory) LIKE ? OR 
                         LOWER(target_audience) LIKE ?)
                    """)
                    params.extend([f"%{term}%"] * 9)
                
                where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"
                
                cursor.execute(f"""
                    SELECT * FROM products 
                    WHERE {where_clause}
                    ORDER BY 
                        CASE WHEN LOWER(name_ar) LIKE ? THEN 1 ELSE 2 END,
                        CASE WHEN LOWER(description_ar) LIKE ? THEN 1 ELSE 2 END
                    LIMIT ?
                """, params + [f"%{query.lower()}%", f"%{query.lower()}%", limit])
            
            results = cursor.fetchall()
            products = []
            
            for row in results:
                product_dict = dict(row)
                
                # Parse JSON fields
                if product_dict.get('eligibility'):
                    product_dict['eligibility'] = json.loads(product_dict['eligibility'])
                if product_dict.get('financial_terms'):
                    product_dict['financial_terms'] = json.loads(product_dict['financial_terms'])
                
                products.append(product_dict)
            
            return products
    
    def get_product_by_id(self, product_id: str) -> Optional[Dict[str, Any]]:
        """Get product by ID"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM products WHERE product_id = ?", (product_id,))
            result = cursor.fetchone()
            
            if result:
                product_dict = dict(result)
                if product_dict.get('eligibility'):
                    product_dict['eligibility'] = json.loads(product_dict['eligibility'])
                if product_dict.get('financial_terms'):
                    product_dict['financial_terms'] = json.loads(product_dict['financial_terms'])
                return product_dict
            
            return None
    
    def search_faq(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Search FAQ based on query"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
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
            
            cursor.execute(f"""
                SELECT * FROM faq
                WHERE {where_clause}
                ORDER BY 
                    CASE WHEN LOWER(question_ar) LIKE ? THEN 1 ELSE 2 END,
                    CASE WHEN LOWER(answer_ar) LIKE ? THEN 1 ELSE 2 END
                LIMIT ?
            """, params + [f"%{query.lower()}%", f"%{query.lower()}%", limit])
            
            results = cursor.fetchall()
            return [dict(row) for row in results]
    
    def get_categories(self) -> List[Dict[str, str]]:
        """Get all categories"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT DISTINCT category, 
                       COUNT(*) as product_count
                FROM products 
                GROUP BY category
                ORDER BY category
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_all_products(self) -> List[Dict[str, Any]]:
        """Get all products"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM products ORDER BY category, name_ar")
            results = cursor.fetchall()
            
            products = []
            for row in results:
                product_dict = dict(row)
                if product_dict.get('eligibility'):
                    product_dict['eligibility'] = json.loads(product_dict['eligibility'])
                if product_dict.get('financial_terms'):
                    product_dict['financial_terms'] = json.loads(product_dict['financial_terms'])
                products.append(product_dict)
            
            return products

