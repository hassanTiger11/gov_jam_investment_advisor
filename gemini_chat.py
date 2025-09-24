"""
Simple Interactive Chat with SDB Financial Advisor using Gemini
"""

import os
from dotenv import load_dotenv
from sdb_advisor_gemini import SDBFinancialAdvisor

# Load environment variables from .env file
load_dotenv()

def main():
    """Simple chat interface with Gemini"""
    print("🏦 SDB Financial Advisor - Gemini Chat")
    print("=" * 50)
    
    # Setup API key
    if not os.getenv("GEMINI_API_KEY"):
        print("Please create a .env file with your Gemini API key:")
        print("GEMINI_API_KEY=your_api_key_here")
        print("\nOr enter it now:")
        api_key = input("Enter Gemini API Key: ")
        if api_key:
            os.environ["GEMINI_API_KEY"] = api_key
        else:
            print("No API key provided. Exiting...")
            return
    
    # Initialize advisor
    try:
        print("Initializing Gemini AI Advisor...")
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
            
            # Show profile after a few exchanges
            if any([advisor.user_profile.age, advisor.user_profile.monthly_income, advisor.user_profile.employment_status]):
                print(f"\n📋 {advisor.get_user_profile_summary()}")
                
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
