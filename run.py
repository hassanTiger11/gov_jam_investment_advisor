#!/usr/bin/env python3
"""
Simple script to run the SDB Financial Advisor application
"""

import sys
import os

# Add current directory to Python path so modules can find each other
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)
sys.path.insert(0, os.path.join(current_dir, 'src'))

if __name__ == "__main__":
    try:
        import uvicorn
        
        print("🚀 Starting SDB Financial Advisor...")
        print("📱 Web Interface: http://localhost:8000/chat")
        print("📊 API Docs: http://localhost:8000/docs")
        print("🛑 Press Ctrl+C to stop")
        
        # Run the FastAPI app
        uvicorn.run("src.app:app", host="0.0.0.0", port=8000, reload=True)
        
    except ImportError as e:
        print(f"❌ Import Error: {e}")
        print("💡 Make sure you have installed all dependencies: pip install -r requirements.txt")
    except Exception as e:
        print(f"❌ Error starting application: {e}")