#!/usr/bin/env python3
"""
Development startup script for SDB Financial Advisor
With reload enabled for development
"""

import sys
import os

# Add src to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(current_dir, 'src')
sys.path.insert(0, src_dir)

if __name__ == "__main__":
    print("🚀 Starting SDB Financial Advisor (Development Mode)...")
    print("📱 Web Interface: http://localhost:8000/chat")
    print("📊 API Docs: http://localhost:8000/docs")
    print("🛑 Press Ctrl+C to stop")
    print("=" * 50)
    
    try:
        import uvicorn
        
        # Use a different approach for Windows multiprocessing
        if os.name == 'nt':  # Windows
            # Use spawn method to avoid multiprocessing issues
            import multiprocessing
            multiprocessing.set_start_method('spawn', force=True)
        
        uvicorn.run(
            "src.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            reload_dirs=["src"],
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Shutting down SDB Financial Advisor...")
    except Exception as e:
        print(f"❌ Error starting application: {e}")
        print("💡 Make sure you have installed all dependencies: pip install -r requirements.txt")

