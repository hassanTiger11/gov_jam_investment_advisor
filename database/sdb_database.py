#!/usr/bin/env python3
"""
SDB Product Database Interface
Handles all database operations for the SDB Financial Advisor
"""

import sqlite3
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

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
    """Database interface for SDB products"""
    
    def __init__(self, db_path: str = "sdb_products.db"):
        self.db_path = db_path
        self.conn = None
        self._connect()
    
    def _connect(self):
        """Connect to database"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row  # Enable column access by name
        except Exception as e:
            print(f"Error connecting to database: {str(e)}")
            raise
    
    def _execute_query(self, query: str, params: tuple = ()) -> List[sqlite3.Row]:
        """Execute query and return results"""
        try:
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
