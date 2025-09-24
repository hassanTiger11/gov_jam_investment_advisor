"""
Simple Interactive Chat - SDB Financial Advisor
Minimal command-line interface for quick testing
"""

import os
from dotenv import load_dotenv
from sdb_advisor import SDBFinancialAdvisor

# Suppress Google API warnings
os.environ['GLOG_minloglevel'] = '2'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# Load environment variables from .env file
load_dotenv()

def main():
    """Simple chat interface"""
    print("🏦 SDB Financial Advisor - Simple Chat")
    print("=" * 50)
    
    # Setup API key
    if not os.getenv("GEMINI_API_KEY"):
        api_key = input("Enter Gemini API Key: ")
        if api_key:
            os.environ["GEMINI_API_KEY"] = api_key
        else:
            print("No API key provided. Exiting...")
            return
    
    # Initialize advisor
    try:
        print("Initializing...")
        advisor = SDBFinancialAdvisor()
        print("Ready! Start chatting (type 'quit' to exit)")
        print("-" * 50)
    except Exception as e:
        print(f"Error: {e}")
        return
    
    # Chat loop
    while True:
        user_input = input("\nYou: ")
        
        if user_input.lower() in ['quit', 'exit']:
            print("Goodbye!")
            break
        
        try:
            response = advisor.chat(user_input)
            print(f"Advisor: {response}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
