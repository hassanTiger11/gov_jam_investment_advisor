#!/usr/bin/env python3
"""
Simple startup script for SDB Financial Advisor
Avoids multiprocessing issues on Windows
"""

import sys
import os

# Add src to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
sys.path.insert(0, src_dir)

if __name__ == "__main__":
    print("🚀 Starting SDB Financial Advisor...")
    print("📱 Web Interface: http://localhost:8000/chat")
    print("📊 API Docs: http://localhost:8000/docs")
    print("🛑 Press Ctrl+C to stop")
    print("=" * 50)
    
    try:
        import uvicorn
        from src.main import app
        
        # Run without reload to avoid multiprocessing issues
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000,
            reload=False,  # Disable reload to avoid multiprocessing issues
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Shutting down SDB Financial Advisor...")
    except Exception as e:
        print(f"❌ Error starting application: {e}")
        print("💡 Make sure you have installed all dependencies: pip install -r requirements.txt")

