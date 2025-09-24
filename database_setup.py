#!/usr/bin/env python3
"""
SDB Financial Advisor Database Setup
Creates and populates SQLite database with all SDB products and services
"""

import sqlite3
import json
import os
from datetime import datetime
from typing import Dict, List, Any

class SDBDatabaseSetup:
    def __init__(self, db_path: str = "database/sdb_products.db"):
        self.db_path = db_path
        self.conn = None
        
    def create_database(self):
        """Create database schema"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()
        
        # Products table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT UNIQUE NOT NULL,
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
                service_level_agreement TEXT,
                video_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Eligibility criteria table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS eligibility_criteria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL,
                criteria_type TEXT NOT NULL,
                criteria_value TEXT NOT NULL,
                description_ar TEXT,
                description_en TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products (product_id)
            )
        ''')
        
        # Financial terms table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS financial_terms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL,
                term_type TEXT NOT NULL,
                min_value DECIMAL(15,2),
                max_value DECIMAL(15,2),
                currency TEXT DEFAULT 'SAR',
                description_ar TEXT,
                description_en TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products (product_id)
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
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products (product_id)
            )
        ''')
        
        # Categories table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_name_ar TEXT NOT NULL,
                category_name_en TEXT,
                description_ar TEXT,
                description_en TEXT,
                parent_category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
        print("✅ Database schema created successfully")
        
    def populate_initial_data(self):
        """Populate database with comprehensive SDB product data"""
        cursor = self.conn.cursor()
        
        # Insert categories
        categories = [
            ("Individuals Services", "خدمات الأفراد", "Individual financial and savings products", "المنتجات المالية والادخارية للأفراد"),
            ("Corporate Services", "خدمات الشركات", "Corporate funding and support services", "خدمات التمويل والدعم للشركات"),
            ("Funding Programs", "برامج التمويل", "Various funding programs and initiatives", "برامج ومبادرات التمويل المختلفة"),
            ("Savings Programs", "برامج الادخار", "Savings and investment programs", "برامج الادخار والاستثمار"),
            ("Support Services", "خدمات الدعم", "Training and support services", "خدمات التدريب والدعم")
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO categories (category_name_en, category_name_ar, description_en, description_ar)
            VALUES (?, ?, ?, ?)
        ''', categories)
        
        # Comprehensive product data extracted from knowledge reference
        products = [
            # Individual Services - Funding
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
                "application_url": "https://len.sdb.gov.sa/Guest/Login.aspx?ReturnUrl=%2fRequest%2fLogin.aspxx"
            },
            
            # Individual Services - Family Funding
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
                "application_url": "https://lending.sdb.gov.sa/login/unified"
            },
            
            # Individual Services - Working Families Direct Funding
            {
                "product_id": "working_families_direct",
                "name_ar": "الأسر المنتجة التمويل المباشر",
                "name_en": "Working Families Direct Funding",
                "category": "Individuals Services",
                "subcategory": "Working Families",
                "description_ar": "تمويل مباشر يدعمك في تطوير مشروعك المنزلي أو مهنتك الحرفية، من خلال إجراءات سهلة وسريعة تساعدك على بدء أو توسيع نشاطك.",
                "description_en": "Direct funding that supports you in developing your home project or craft profession, through easy and fast procedures that help you start or expand your activity.",
                "features_ar": "قيمة التمويل تبدأ من 15 ألف ريال ويصل الى 60 ألف ريال، دعم المشاريع المنزلية والحرفية",
                "features_en": "Funding value starts from 15,000 SAR and reaches 60,000 SAR, support for home and craft projects",
                "target_audience": "Working families, craftsmen",
                "application_url": "https://nppf.sdb.gov.sa/pfPortal/auth"
            },
            
            # Corporate Services - Excellence Funding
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
                "application_url": "https://len.sdb.gov.sa/Guest/Login.aspx?ReturnUrl=%2fRequest%2fLogin.aspx"
            },
            
            # Funding Initiatives - E-sports and Gaming
            {
                "product_id": "esports_gaming",
                "name_ar": "منتج الألعاب والرياضات الإلكترونية",
                "name_en": "E-sports and Gaming Product",
                "category": "Funding Programs",
                "subcategory": "Funding Initiatives",
                "description_ar": "خدمة إلكترونية للتقديم على منتج الألعاب والرياضات الإلكترونية وهو مبادرة تمويلية بالشراكة بين البنك وصندوق التنمية الوطني، وتستهدف قطاع الألعاب والرياضات الإلكترونية بمبلغ تمويلي يصل إلى 45 مليون ريال سعودي.",
                "description_en": "Electronic service for applying for the e-sports and gaming product, which is a funding initiative in partnership between the bank and the National Development Fund, targeting the e-sports and gaming sector with funding up to 45 million Saudi riyals.",
                "features_ar": "مبلغ تمويلي يصل إلى 45 مليون ريال، شراكة مع صندوق التنمية الوطني، تطبيق إلكتروني",
                "features_en": "Funding up to 45 million SAR, partnership with National Development Fund, electronic application",
                "target_audience": "E-sports and gaming companies",
                "application_url": "https://len.sdb.gov.sa/Guest/Login.aspx?ReturnUrl=%2fRequest%2fLogin.aspx"
            },
            
            # Support Services - Empretec
            {
                "product_id": "empretec_workshop",
                "name_ar": "أمبريتيك لرواد الأعمال",
                "name_en": "Empretec for Entrepreneurs",
                "category": "Support Services",
                "subcategory": "Training Programs",
                "description_ar": "أمبريتيك هو البرنامج الدولي التابع لمنظمة الأمم المتحدة للتجارة والتنمية (الأونكتاد)، تم تصميمه لتطوير وتعزيز القدرات والكفاءات الريادية الشخصية وبناء منشآت المتناهية الصغر والصغيرة والمتوسطة الحجم مستدامة وتنافسية.",
                "description_en": "Empretec is the international program of the United Nations Conference on Trade and Development (UNCTAD), designed to develop and enhance personal entrepreneurial capabilities and build sustainable and competitive micro, small and medium enterprises.",
                "features_ar": "برنامج دولي معتمد، تطوير القدرات الريادية، بناء منشآت مستدامة",
                "features_en": "Internationally accredited program, entrepreneurial capacity development, building sustainable enterprises",
                "target_audience": "Entrepreneurs, business owners",
                "application_url": ""
            },
            
            # Support Services - Dulani Business Center
            {
                "product_id": "dulani_center",
                "name_ar": "مركز دلني للأعمال",
                "name_en": "Dulani Business Center",
                "category": "Support Services",
                "subcategory": "Business Support",
                "description_ar": "يبرز مركز دلني كأحد المراكز الرائدة في تقديم حزم متكاملة من الخدمات المساندة للمنشآت عبر تقديم برامج تطويرية وبناء القدرات والاستشارات والتدريب وتحفيز شبكات التواصل المهنية.",
                "description_en": "Dulani Center stands out as one of the leading centers in providing integrated packages of support services for enterprises through developmental programs, capacity building, consultations, training, and encouraging professional networking.",
                "features_ar": "خدمات متكاملة، برامج تطويرية، استشارات وتدريب، شبكات التواصل المهني",
                "features_en": "Integrated services, developmental programs, consultations and training, professional networking",
                "target_audience": "Small enterprises, entrepreneurs",
                "application_url": "https://dulani.gov.sa/"
            },
            
            # Support Services - Franchising Support
            {
                "product_id": "franchising_support",
                "name_ar": "برنامج الدعم للامتياز التجاري",
                "name_en": "Franchising Support Program",
                "category": "Support Services",
                "subcategory": "Business Development",
                "description_ar": "برنامج الامتياز التجاري المقدم من بنك التنمية الاجتماعية، يهدف إلى نشر ثقافة الامتياز التجاري وتطوير ودعم القطاع بالإضافة إلى تأهيل العلامات الوطنية للبدء بالعمل بنموذج الامتياز التجاري.",
                "description_en": "The franchising program offered by the Social Development Bank, aims to spread franchising culture and develop and support the sector, in addition to qualifying national brands to start working with the franchising model.",
                "features_ar": "نشر ثقافة الامتياز التجاري، تأهيل العلامات الوطنية، ربط برواد الأعمال",
                "features_en": "Spreading franchising culture, qualifying national brands, connecting with entrepreneurs",
                "target_audience": "National brands, entrepreneurs interested in franchising",
                "application_url": ""
            }
        ]
        
        # Insert products
        for product in products:
            cursor.execute('''
                INSERT OR REPLACE INTO products 
                (product_id, name_ar, name_en, category, subcategory, description_ar, description_en, 
                 features_ar, features_en, target_audience, application_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                product["product_id"], product["name_ar"], product["name_en"], 
                product["category"], product.get("subcategory"), 
                product["description_ar"], product["description_en"],
                product["features_ar"], product["features_en"],
                product["target_audience"], product.get("application_url", "")
            ))
        
        # Insert eligibility criteria
        eligibility_data = [
            # Zood Savings Program
            ("zood_savings", "customer_type", "SDB customer", "عميل بنك التنمية الاجتماعية", "Must be an existing SDB customer"),
            ("zood_savings", "age", "18-65", "18-65 سنة", "Age between 18 and 65 years"),
            
            # Family Funding
            ("family_funding", "income", "low_income", "دخل محدود", "Low-income families"),
            ("family_funding", "age", "21-60", "21-60 سنة", "Age between 21 and 60 years"),
            ("family_funding", "nationality", "saudi", "سعودي الجنسية", "Saudi nationality"),
            
            # Working Families Direct Funding
            ("working_families_direct", "project_type", "home_based", "مشروع منزلي", "Home-based or craft project"),
            ("working_families_direct", "age", "21-60", "21-60 سنة", "Age between 21 and 60 years"),
            
            # Excellence Funding for Companies
            ("excellence_funding", "company_size", "small_medium", "شركة صغيرة أو متوسطة", "Small or medium company"),
            ("excellence_funding", "registration", "commercial_register", "سجل تجاري", "Valid commercial registration"),
            
            # E-sports and Gaming
            ("esports_gaming", "sector", "esports_gaming", "قطاع الألعاب والرياضات الإلكترونية", "E-sports and gaming sector"),
            ("esports_gaming", "company_type", "registered_company", "شركة مسجلة", "Registered company"),
            
            # Empretec Workshop
            ("empretec_workshop", "target", "entrepreneurs", "رواد الأعمال", "Entrepreneurs and business owners"),
            ("empretec_workshop", "business_stage", "startup_growth", "مرحلة البدء أو النمو", "Startup or growth stage"),
            
            # Dulani Business Center
            ("dulani_center", "target", "small_enterprises", "المنشآت الصغيرة", "Small enterprises"),
            ("dulani_center", "location", "riyadh", "الرياض", "Based in Riyadh"),
            
            # Franchising Support
            ("franchising_support", "target", "national_brands", "العلامات الوطنية", "National brands and entrepreneurs"),
            ("franchising_support", "business_model", "franchising", "نموذج الامتياز التجاري", "Interested in franchising model")
        ]
        
        cursor.executemany('''
            INSERT OR REPLACE INTO eligibility_criteria 
            (product_id, criteria_type, criteria_value, description_ar, description_en)
            VALUES (?, ?, ?, ?, ?)
        ''', eligibility_data)
        
        # Insert financial terms
        financial_terms = [
            # Zood Savings Program
            ("zood_savings", "monthly_savings", 100, 5000, "SAR", "ادخار شهري من 100 إلى 5000 ريال", "Monthly savings from 100 to 5,000 SAR"),
            ("zood_savings", "incentive_rate", 0, 10, "percentage", "نسبة الحوافز تصل إلى 10%", "Incentive rate up to 10%"),
            
            # Family Funding
            ("family_funding", "loan_amount", 18000, 100000, "SAR", "قيمة التمويل من 18 ألف إلى 100 ألف ريال", "Funding value from 18,000 to 100,000 SAR"),
            ("family_funding", "repayment_period", 12, 60, "months", "فترة السداد من 12 إلى 60 شهر", "Repayment period from 12 to 60 months"),
            
            # Working Families Direct Funding
            ("working_families_direct", "loan_amount", 15000, 60000, "SAR", "قيمة التمويل من 15 ألف إلى 60 ألف ريال", "Funding value from 15,000 to 60,000 SAR"),
            ("working_families_direct", "repayment_period", 12, 48, "months", "فترة السداد من 12 إلى 48 شهر", "Repayment period from 12 to 48 months"),
            
            # Excellence Funding for Companies
            ("excellence_funding", "loan_amount", 50000, 5000000, "SAR", "قيمة التمويل من 50 ألف إلى 5 مليون ريال", "Funding value from 50,000 to 5 million SAR"),
            ("excellence_funding", "repayment_period", 12, 120, "months", "فترة السداد من 12 إلى 120 شهر", "Repayment period from 12 to 120 months"),
            
            # E-sports and Gaming
            ("esports_gaming", "loan_amount", 100000, 45000000, "SAR", "قيمة التمويل من 100 ألف إلى 45 مليون ريال", "Funding value from 100,000 to 45 million SAR"),
            ("esports_gaming", "partnership", 1, 1, "percentage", "شراكة مع صندوق التنمية الوطني", "Partnership with National Development Fund")
        ]
        
        cursor.executemany('''
            INSERT OR REPLACE INTO financial_terms 
            (product_id, term_type, min_value, max_value, currency, description_ar, description_en)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', financial_terms)
        
        # Insert FAQ data
        faq_data = [
            # General questions
            ("كيف يمكنني التقديم على منتجات البنك؟", "How can I apply for bank products?", 
             "يمكن التقديم إلكترونيًا من خلال الموقع الإلكتروني للبنك دون الحاجة لزيارة الفروع.", 
             "You can apply electronically through the bank's website without the need to visit branches.", 
             "General", None, "application,electronic"),
            
            ("ما هي متطلبات التقديم الأساسية؟", "What are the basic application requirements?", 
             "تختلف المتطلبات حسب نوع المنتج، لكن تشمل عادة الهوية الوطنية، إثبات الدخل، والسجل التجاري للشركات.", 
             "Requirements vary by product type, but usually include national ID, income proof, and commercial registration for companies.", 
             "General", None, "requirements,documents"),
            
            # Zood Savings specific
            ("هل برنامج زود الادخاري متوافق مع الشريعة الإسلامية؟", "Is the Zood savings program Sharia compliant?", 
             "نعم، برنامج زود الادخاري متوافق مع الشريعة الإسلامية بالكامل.", 
             "Yes, the Zood savings program is fully Sharia compliant.", 
             "Savings", "zood_savings", "sharia,compliance"),
            
            # Family Funding specific
            ("ما هو الحد الأقصى لتمويل الأسرة؟", "What is the maximum family funding amount?", 
             "يصل الحد الأقصى لتمويل الأسرة إلى 100 ألف ريال سعودي للأسر التي لم تستفد من منتجات التمويل الاجتماعي سابقًا.", 
             "The maximum family funding reaches 100,000 Saudi riyals for families that have not previously benefited from social funding products.", 
             "Funding", "family_funding", "family,maximum,amount"),
            
            # Working Families specific
            ("هل يمكن تمويل المشاريع الحرفية؟", "Can craft projects be funded?", 
             "نعم، يقدم البنك تمويل مباشر للمشاريع المنزلية والحرفية من خلال برنامج الأسر المنتجة.", 
             "Yes, the bank provides direct funding for home and craft projects through the working families program.", 
             "Funding", "working_families_direct", "craft,home,projects"),
            
            # Corporate specific
            ("ما هي شروط التقديم للشركات؟", "What are the application conditions for companies?", 
             "تشمل الشروط وجود سجل تجاري ساري المفعول، تقرير مالي حديث، وخطة عمل واضحة للمشروع.", 
             "Conditions include a valid commercial registration, recent financial report, and a clear business plan for the project.", 
             "Corporate", "excellence_funding", "companies,requirements"),
            
            # E-sports specific
            ("هل يدعم البنك قطاع الألعاب الإلكترونية؟", "Does the bank support the e-sports sector?", 
             "نعم، البنك يقدم مبادرة تمويلية متخصصة لقطاع الألعاب والرياضات الإلكترونية بالشراكة مع صندوق التنمية الوطني.", 
             "Yes, the bank offers a specialized funding initiative for the e-sports and gaming sector in partnership with the National Development Fund.", 
             "Funding", "esports_gaming", "esports,gaming,partnership")
        ]
        
        cursor.executemany('''
            INSERT OR REPLACE INTO faq 
            (question_ar, question_en, answer_ar, answer_en, category, product_id, tags)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', faq_data)
        
        self.conn.commit()
        print("✅ Database populated with comprehensive SDB product data")
        
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            
    def get_stats(self):
        """Get database statistics"""
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM products")
        products_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM categories")
        categories_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM eligibility_criteria")
        eligibility_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM financial_terms")
        terms_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM faq")
        faq_count = cursor.fetchone()[0]
        
        return {
            "products": products_count,
            "categories": categories_count,
            "eligibility_criteria": eligibility_count,
            "financial_terms": terms_count,
            "faq_items": faq_count
        }

def main():
    """Main setup function"""
    print("🏦 Setting up SDB Financial Advisor Database")
    print("=" * 50)
    
    # Create database setup instance
    db_setup = SDBDatabaseSetup()
    
    try:
        # Create database schema
        print("\n📊 Creating database schema...")
        db_setup.create_database()
        
        # Populate with data
        print("\n📝 Populating database with SDB products...")
        db_setup.populate_initial_data()
        
        # Show statistics
        print("\n📈 Database Statistics:")
        stats = db_setup.get_stats()
        for key, value in stats.items():
            print(f"   • {key.replace('_', ' ').title()}: {value}")
        
        print("\n✅ Database setup completed successfully!")
        print(f"   Database file: {db_setup.db_path}")
        
    except Exception as e:
        print(f"\n❌ Error setting up database: {str(e)}")
        return False
    
    finally:
        db_setup.close()
    
    return True

if __name__ == "__main__":
    main()
