# 🐘 PostgreSQL Setup Guide

## 🎯 **For Local Development**

### **Option 1: Install PostgreSQL Locally**

1. **Download PostgreSQL**:
   - Windows: Download from [postgresql.org](https://www.postgresql.org/download/windows/)
   - Or use: `winget install PostgreSQL.PostgreSQL`

2. **Set up database**:
   ```bash
   # Connect to PostgreSQL
   psql -U postgres

   # Create database
   CREATE DATABASE sdb_advisor;
   \q
   ```

3. **Set environment variable**:
   ```bash
   # Add to your .env file
   LOCAL_DATABASE_URL=postgresql://postgres:your_password@localhost:5432/sdb_advisor
   ```

### **Option 2: Use Docker (Recommended)**

1. **Run PostgreSQL in Docker**:
   ```bash
   docker run --name sdb-postgres -e POSTGRES_PASSWORD=password -e POSTGRES_DB=sdb_advisor -p 5432:5432 -d postgres:15
   ```

2. **Set environment variable**:
   ```bash
   # Add to your .env file
   LOCAL_DATABASE_URL=postgresql://postgres:password@localhost:5432/sdb_advisor
   ```

### **Option 3: Use Cloud PostgreSQL (Free)**

1. **Railway** (Free tier):
   - Go to [railway.app](https://railway.app)
   - Create new PostgreSQL database
   - Copy the connection string
   - Add to .env as `LOCAL_DATABASE_URL`

2. **Neon** (Free tier):
   - Go to [neon.tech](https://neon.tech)
   - Create new database
   - Copy connection string
   - Add to .env as `LOCAL_DATABASE_URL`

## 🚀 **For Production (Render)**

1. **Create PostgreSQL database on Render**:
   - Go to Render Dashboard
   - Click "New +" → "PostgreSQL"
   - Choose "Free" tier
   - Give it a name: `sdb-financial-advisor-db`

2. **Connect to your app**:
   - In your app settings on Render
   - Go to "Environment" tab
   - Click "Link Database"
   - Select your PostgreSQL database
   - Render automatically sets `DATABASE_URL`

## 🔧 **Environment Variables**

Create a `.env` file in your project root:

```bash
# Gemini API Key
GEMINI_API_KEY=your_gemini_api_key_here

# Local PostgreSQL (optional)
LOCAL_DATABASE_URL=postgresql://postgres:password@localhost:5432/sdb_advisor

# Production PostgreSQL (set by Render)
# DATABASE_URL=postgresql://user:pass@host:port/dbname
```

## ✅ **Test Your Setup**

```bash
# Test database connection
python -c "
from database.sdb_database import SDBProductDatabase
db = SDBProductDatabase()
print('✅ Database connected successfully')
print(f'📊 Products: {len(db.get_all_products())}')
"
```

## 🎯 **Benefits of PostgreSQL**

- ✅ **Production Ready**: Same database as Render
- ✅ **Better Performance**: Handles concurrent users
- ✅ **Advanced Features**: JSON columns, full-text search
- ✅ **Scalability**: Can handle growth
- ✅ **Consistency**: Same environment locally and in production

## 🚨 **Troubleshooting**

### **Connection Issues**
```bash
# Check if PostgreSQL is running
pg_isready -h localhost -p 5432

# Test connection
psql -h localhost -p 5432 -U postgres -d sdb_advisor
```

### **Permission Issues**
```bash
# Grant permissions
GRANT ALL PRIVILEGES ON DATABASE sdb_advisor TO postgres;
```

### **Port Conflicts**
```bash
# Use different port
docker run --name sdb-postgres -e POSTGRES_PASSWORD=password -e POSTGRES_DB=sdb_advisor -p 5433:5432 -d postgres:15
```

---

**🎯 Your app will now use PostgreSQL for both local development and production!**
