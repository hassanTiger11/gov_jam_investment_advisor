# 🚀 SDB Financial Advisor - Deployment Guide

## 🎯 **Auto-Populate PostgreSQL on Render**

Your app now automatically detects the environment and populates the database when deployed!

### **Local Development (SQLite)**
- ✅ Uses SQLite database locally
- ✅ Auto-creates tables and populates data
- ✅ No manual setup required

### **Production Deployment (PostgreSQL)**
- ✅ Automatically connects to PostgreSQL on Render
- ✅ Creates tables if they don't exist
- ✅ Populates with all SDB products automatically
- ✅ Zero manual database setup required

## 📋 **Deployment Steps for Render**

### **Step 1: Create PostgreSQL Database on Render**
1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click **"New +"** → **"PostgreSQL"**
3. Choose **"Free"** tier
4. Give it a name: `sdb-financial-advisor-db`
5. Click **"Create Database"**
6. Wait for it to provision (2-3 minutes)

### **Step 2: Deploy Your App**
1. In Render Dashboard, click **"New +"** → **"Web Service"**
2. Connect your GitHub repository
3. Render will auto-detect it's a Python/FastAPI app
4. Use these settings:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - **Environment**: `Python 3`

### **Step 3: Set Environment Variables**
In your Render app settings, add:
```
GEMINI_API_KEY=your_gemini_api_key_here
```

**Note**: `DATABASE_URL` is automatically provided by Render when you connect the PostgreSQL database.

### **Step 4: Connect Database to App**
1. In your app settings on Render
2. Go to **"Environment"** tab
3. Click **"Link Database"**
4. Select your PostgreSQL database
5. Render will automatically set `DATABASE_URL`

### **Step 5: Deploy!**
Click **"Deploy"** and watch the magic happen:
- ✅ App builds and installs dependencies
- ✅ Connects to PostgreSQL automatically
- ✅ Creates tables if they don't exist
- ✅ Populates with all 31+ SDB products
- ✅ Starts serving requests

## 🔧 **What Happens During Deployment**

1. **Build Phase**: Installs `psycopg2-binary` for PostgreSQL support
2. **Start Phase**: App initializes and detects `DATABASE_URL`
3. **Database Setup**: 
   - Connects to PostgreSQL
   - Creates tables if they don't exist
   - Checks if database is empty
   - Populates with SDB products and FAQ data
4. **Ready**: App starts serving requests with full database

## 📊 **Database Features**

### **Auto-Population**
- ✅ **Extracts all 38+ SDB products from HTML files** in `#knowledge_reference`
- ✅ **Intelligent HTML parsing** using BeautifulSoup
- ✅ **Automatic categorization** based on file paths
- ✅ **Smart content extraction** (descriptions, features, eligibility)
- ✅ **Financial terms parsing** (loan amounts, interest rates)
- ✅ **Application URL detection** from HTML links
- ✅ **Creates proper table relationships**
- ✅ **Populates FAQ data**
- ✅ **Idempotent** (safe to run multiple times)
- ✅ **Fallback to JSON** if HTML files not available

### **Environment Detection**
- ✅ **Local**: Uses SQLite (`sdb_products.db`)
- ✅ **Production**: Uses PostgreSQL (Render's `DATABASE_URL`)
- ✅ **Fallback**: Uses JSON files if database fails

### **Data Structure**
- **Products**: All SDB financial products with Arabic/English names
- **Categories**: Organized product categories
- **Eligibility**: Detailed eligibility criteria for each product
- **Financial Terms**: Loan amounts, interest rates, terms
- **FAQ**: Frequently asked questions and answers

## 🎉 **Benefits**

- ✅ **Zero Manual Setup**: Database populates automatically
- ✅ **Production Ready**: Proper PostgreSQL support
- ✅ **Environment Aware**: Works locally and in production
- ✅ **Robust**: Handles errors gracefully with fallbacks
- ✅ **Scalable**: PostgreSQL can handle production load

## 🔗 **Your App URLs**

After deployment:
- **Main App**: `https://your-app-name.onrender.com/chat`
- **API Docs**: `https://your-app-name.onrender.com/docs`
- **Health Check**: `https://your-app-name.onrender.com/`

## 🚨 **Troubleshooting**

### **Database Connection Issues**
- Check that PostgreSQL database is running
- Verify `DATABASE_URL` is set correctly
- Check app logs for connection errors

### **Auto-Population Issues**
- Check that `data/products.json` and `data/faq.json` exist
- Verify file paths are correct
- Check app logs for population errors

### **Performance Issues**
- PostgreSQL free tier has limitations
- Consider upgrading to paid tier for production
- Monitor database connection limits

---

**🎯 Your app will automatically populate the PostgreSQL database when deployed to Render!**
