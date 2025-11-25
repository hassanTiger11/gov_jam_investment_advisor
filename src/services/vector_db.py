"""
ChromaDB Vector Database Service for SDB Financial Advisor
Handles semantic search for products, FAQ, and documents
"""

import os
import json
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import hashlib

class SDBVectorDatabase:
    """Vector database service using ChromaDB for semantic search"""
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        """Initialize ChromaDB client and collections"""
        self.persist_directory = persist_directory
        
        # Initialize ChromaDB client with persistence
        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Initialize sentence transformer for embeddings
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Get or create collections
        self.products_collection = self.client.get_or_create_collection(
            name="sdb_products",
            metadata={"description": "SDB financial products and services"}
        )
        
        self.faq_collection = self.client.get_or_create_collection(
            name="sdb_faq",
            metadata={"description": "SDB frequently asked questions"}
        )
        
        self.documents_collection = self.client.get_or_create_collection(
            name="sdb_documents",
            metadata={"description": "SDB knowledge documents and HTML files"}
        )
        
    # Add these methods to your SDBVectorDatabase class:

    def auto_populate(self, db_instance=None):
        """Automatically populate vector database with existing data"""
        try:
            print("🔄 Auto-populating vector database...")
            
            # Check if collections are empty
            if (self.products_collection.count() == 0 or 
                self.faq_collection.count() == 0 or 
                self.documents_collection.count() == 0):
                
                print("📊 Vector database is empty, populating with existing data...")
                
                # Populate products if empty
                if self.products_collection.count() == 0 and db_instance:
                    products = db_instance.get_all_products()
                    if products:
                        self.add_products(products)
                        print(f"✅ Added {len(products)} products")
                
                # Populate FAQ if empty
                if self.faq_collection.count() == 0 and db_instance:
                    faq_items = db_instance.get_all_faq()
                    if faq_items:
                        self.add_faq_items(faq_items)
                        print(f"✅ Added {len(faq_items)} FAQ items")
                
                # Populate documents if empty
                if self.documents_collection.count() == 0:
                    html_files = self._find_html_files()
                    if html_files:
                        self.add_html_files(html_files)
                        print(f"✅ Added {len(html_files)} HTML documents")
                
                print("✅ Vector database auto-population completed")
            else:
                print("✅ Vector database already populated")
                
        except Exception as e:
            print(f"⚠️ Auto-population failed: {e}")

    def _find_html_files(self):
        """Find HTML files in knowledge reference directory"""
        html_files = []
        knowledge_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "database", "#knowldge_reference")
        
        if os.path.exists(knowledge_dir):
            for root, dirs, files in os.walk(knowledge_dir):
                for file in files:
                    if file.endswith('.html'):
                        html_files.append(os.path.join(root, file))
        
        return html_files

    def is_populated(self) -> bool:
        """Check if vector database is populated"""
        return (self.products_collection.count() > 0 or 
                self.faq_collection.count() > 0 or 
                self.documents_collection.count() > 0)
    
    def add_products(self, products: List[Dict[str, Any]]):
        """Add products to vector database"""
        documents = []
        metadatas = []
        ids = []
        
        for product in products:
            # Create comprehensive document text
            doc_text = f"""
            Product: {product.get('name_en', '')} / {product.get('name_ar', '')}
            Category: {product.get('category', '')}
            Description: {product.get('description_en', '')} / {product.get('description_ar', '')}
            Features: {product.get('features_en', '')} / {product.get('features_ar', '')}
            Target Audience: {product.get('target_audience', '')}
            """
            
            documents.append(doc_text.strip())
            metadatas.append({
                "product_id": product.get('product_id', ''),
                "name_en": product.get('name_en', ''),
                "name_ar": product.get('name_ar', ''),
                "category": product.get('category', ''),
                "application_url": product.get('application_url', ''),
                "type": "product"
            })
            ids.append(f"product_{product.get('product_id', '')}")
        
        if documents:
            self.products_collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            print(f"✅ Added {len(products)} products to vector database")
    
    def add_faq_items(self, faq_items: List[Dict[str, Any]]):
        """Add FAQ items to vector database"""
        documents = []
        metadatas = []
        ids = []
        
        for item in faq_items:
            # Create comprehensive document text
            doc_text = f"""
            Question (EN): {item.get('question_en', '')}
            Question (AR): {item.get('question_ar', '')}
            Answer (EN): {item.get('answer_en', '')}
            Answer (AR): {item.get('answer_ar', '')}
            Tags: {item.get('tags', '')}
            """
            
            documents.append(doc_text.strip())
            metadatas.append({
                "faq_id": item.get('faq_id', ''),
                "question_en": item.get('question_en', ''),
                "question_ar": item.get('question_ar', ''),
                "tags": item.get('tags', ''),
                "type": "faq"
            })
            ids.append(f"faq_{item.get('faq_id', '')}")
        
        if documents:
            self.faq_collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            print(f"✅ Added {len(faq_items)} FAQ items to vector database")
    
    def add_html_files(self, html_files: List[str]):
        """Add HTML files to vector database"""
        documents = []
        metadatas = []
        ids = []
        
        for file_path in html_files:
            if os.path.exists(file_path):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Extract text from HTML (you might want to use BeautifulSoup here)
                    # For now, we'll use the raw content
                    documents.append(content)
                    metadatas.append({
                        "file_path": file_path,
                        "file_name": os.path.basename(file_path),
                        "type": "html_document"
                    })
                    ids.append(f"doc_{hashlib.md5(file_path.encode()).hexdigest()}")
                    
                except Exception as e:
                    print(f"⚠️ Error reading {file_path}: {e}")
        
        if documents:
            self.documents_collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            print(f"✅ Added {len(documents)} HTML documents to vector database")
    
    def search_products(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Semantic search for products"""
        results = self.products_collection.query(
            query_texts=[query],
            n_results=limit
        )
        
        products = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                products.append({
                    'content': doc,
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else 0
                })
        
        return products
    
    def search_faq(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Semantic search for FAQ items"""
        results = self.faq_collection.query(
            query_texts=[query],
            n_results=limit
        )
        
        faq_items = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                faq_items.append({
                    'content': doc,
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else 0
                })
        
        return faq_items
    
    def search_documents(self, query: str, limit: int = 3) -> List[Dict[str, Any]]:
        """Semantic search for documents"""
        results = self.documents_collection.query(
            query_texts=[query],
            n_results=limit
        )
        
        documents = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                documents.append({
                    'content': doc,
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else 0
                })
        
        return documents
    
    def search_all(self, query: str, limit: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        """Search across all collections"""
        return {
            'products': self.search_products(query, limit//3),
            'faq': self.search_faq(query, limit//3),
            'documents': self.search_documents(query, limit//3)
        }
    
    def get_collection_stats(self) -> Dict[str, int]:
        """Get statistics about collections"""
        return {
            'products': self.products_collection.count(),
            'faq': self.faq_collection.count(),
            'documents': self.documents_collection.count()
        }