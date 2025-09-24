# 🚀 SDB Financial Advisor API - Deployment Guide

## 📋 Overview
This FastAPI application provides a ChatGPT-like interface for the SDB Financial Advisor with comprehensive API endpoints.

## 🏗️ Architecture
- **Backend**: FastAPI with async support
- **Frontend**: ChatGPT-like web interface
- **Database**: SQLite with comprehensive SDB product data
- **AI**: Google Gemini 1.5 Flash integration

## 📁 Project Structure
```
├── main.py                 # FastAPI application
├── sdb_advisor.py         # AI advisor logic
├── sdb_database.py        # Database interface
├── templates/
│   ├── index.html         # Landing page
│   └── chat.html          # ChatGPT-like interface
├── static/                # Static files
├── sdb_products.db        # SQLite database
├── requirements.txt       # Dependencies
├── Dockerfile            # Docker configuration
├── railway.json          # Railway deployment
├── render.yaml           # Render deployment
└── .env                  # Environment variables
```

## 🔧 Local Development

### Prerequisites
- Python 3.11+
- Gemini API key

### Setup
1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Create .env file**:
   ```bash
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

3. **Run locally**:
   ```bash
   python main.py
   ```

4. **Access the application**:
   - Chat Interface: http://localhost:8000/chat
   - API Documentation: http://localhost:8000/docs
   - Health Check: http://localhost:8000/api/health

## 🌐 API Endpoints

### Chat Endpoints
- `POST /api/chat` - Chat with the AI advisor
- `GET /chat` - Web chat interface

### Product Endpoints
- `GET /api/products/categories` - Get all product categories
- `POST /api/products/search` - Search products
- `GET /api/products/{product_id}` - Get specific product details

### FAQ Endpoints
- `POST /api/faq/search` - Search FAQ items

### Utility Endpoints
- `GET /api/health` - Health check
- `GET /api/stats` - API statistics
- `GET /docs` - API documentation

## 🚀 Deployment Options

### Option 1: Railway (Recommended)
1. **Connect to Railway**:
   - Visit [railway.app](https://railway.app)
   - Connect your GitHub repository

2. **Deploy**:
   - Railway will automatically detect the `railway.json` configuration
   - Set `GEMINI_API_KEY` in Railway environment variables
   - Deploy automatically on push

3. **Access**:
   - Your app will be available at `https://your-app-name.railway.app`

### Option 2: Render
1. **Connect to Render**:
   - Visit [render.com](https://render.com)
   - Connect your GitHub repository

2. **Configure**:
   - Select "Web Service"
   - Render will detect `render.yaml` configuration
   - Set `GEMINI_API_KEY` in environment variables

3. **Deploy**:
   - Render will build and deploy automatically

### Option 3: Docker
1. **Build image**:
   ```bash
   docker build -t sdb-advisor .
   ```

2. **Run container**:
   ```bash
   docker run -p 8000:8000 -e GEMINI_API_KEY=your_key sdb-advisor
   ```

### Option 4: Heroku
1. **Install Heroku CLI**
2. **Create Heroku app**:
   ```bash
   heroku create your-app-name
   ```

3. **Set environment variables**:
   ```bash
   heroku config:set GEMINI_API_KEY=your_key
   ```

4. **Deploy**:
   ```bash
   git push heroku main
   ```

## 🔑 Environment Variables
- `GEMINI_API_KEY` - Required: Google Gemini API key
- `PORT` - Optional: Port for deployment (default: 8000)

## 📊 Features

### ChatGPT-like Interface
- Real-time chat with typing indicators
- Message history and session tracking
- Product recommendations display
- FAQ suggestions
- Mobile-responsive design

### API Features
- RESTful API with automatic documentation
- Request/response validation with Pydantic
- Error handling and logging
- CORS support for frontend integration
- Health checks and monitoring

### AI Features
- 31 SDB products in database
- Intelligent product matching
- Contextual FAQ suggestions
- Multi-language support (Arabic/English)
- Session-based conversation memory

## 🛠️ Development

### Adding New Endpoints
1. Define Pydantic models in `main.py`
2. Create endpoint function with proper typing
3. Add error handling and validation
4. Update API documentation

### Modifying UI
1. Edit `templates/chat.html` for chat interface
2. Modify CSS in the `<style>` section
3. Update JavaScript for new functionality
4. Test responsive design

### Database Updates
1. Modify `sdb_database.py` for schema changes
2. Update product data in database
3. Test with API endpoints
4. Update documentation

## 📈 Monitoring

### Health Checks
- `GET /api/health` - Basic health status
- `GET /api/stats` - Detailed statistics

### Logging
- Application logs via Uvicorn
- Error tracking in API responses
- Database query logging

## 🔒 Security
- Input validation with Pydantic
- CORS configuration
- Error message sanitization
- API rate limiting (can be added)

## 📞 Support
- API Documentation: `/docs`
- Health Check: `/api/health`
- GitHub Issues for bug reports

## 🎯 Next Steps
1. Deploy to your preferred platform
2. Set up monitoring and logging
3. Add authentication if needed
4. Implement rate limiting
5. Add analytics tracking
6. Scale with load balancers
