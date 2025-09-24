"""
Interactive CMD Chat with SDB Financial Advisor
Simple command-line interface for testing the AI agent
"""

import os
import sys
from dotenv import load_dotenv
from sdb_advisor import SDBFinancialAdvisor

# Suppress Google API warnings
os.environ['GLOG_minloglevel'] = '2'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# Load environment variables from .env file
load_dotenv()

def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header():
    """Print the application header"""
    print("=" * 70)
    print("🏦 SDB Financial Advisor - Interactive Chat")
    print("🤖 AI-Powered Financial Consultation Agent")
    print("=" * 70)
    print("📝 Type 'help' for commands, 'quit' to exit")
    print("💡 Start with: 'مرحبا' or 'أريد معرفة المنتجات المتوفرة'")
    print("-" * 70)

def print_help():
    """Print help information"""
    print("\n📚 Available Commands:")
    print("  help          - Show this help message")
    print("  quit/exit     - Exit the application")
    print("  clear         - Clear the chat history")
    print("  profile       - Show your current profile")
    print("  products      - List available products")
    print("  faq           - Show frequently asked questions")
    print("  reset         - Reset your profile")
    print("\n💬 Example Questions (Arabic):")
    print("  مرحبا - Hello")
    print("  أريد معرفة المنتجات المتوفرة - I want to know available products")
    print("  عمري 30 سنة - I am 30 years old")
    print("  أريد ادخار 500 ريال شهرياً - I want to save 500 SAR monthly")
    print("  ما هو برنامج زود الادخاري؟ - What is Zood savings program?")
    print("  هل أستطيع الحصول على تمويل الشركات؟ - Can I get corporate funding?")
    print("-" * 70)

def print_profile(advisor):
    """Print user profile"""
    if any([advisor.user_profile.age, advisor.user_profile.monthly_income, 
            advisor.user_profile.employment_status, advisor.user_profile.nationality]):
        print("\n👤 Your Profile:")
        print(advisor.get_user_profile_summary())
    else:
        print("\n👤 No profile information yet. Tell me about yourself!")

def list_products(advisor):
    """List available products"""
    print("\n📋 Available SDB Products:")
    for i, product in enumerate(advisor.db.products, 1):
        print(f"  {i}. {product['name_ar']} ({product['category']})")
    print(f"\nTotal: {len(advisor.db.products)} products available")

def show_faq(advisor):
    """Show FAQ"""
    print("\n❓ Frequently Asked Questions:")
    for i, item in enumerate(advisor.db.faq, 1):
        print(f"  {i}. {item['question_ar']}")
    print(f"\nTotal: {len(advisor.db.faq)} questions")

def reset_profile(advisor):
    """Reset user profile"""
    from sdb_advisor import UserProfile
    advisor.user_profile = UserProfile()
    advisor.memory.clear()
    print("\n🔄 Profile and conversation history cleared!")

def main():
    """Main interactive chat function"""
    clear_screen()
    print_header()
    
    # Check for API key
    if not os.getenv("GEMINI_API_KEY"):
        print("\n⚠️  Gemini API Key Required")
        print("Please create a .env file with your API key:")
        print("GEMINI_API_KEY=your_api_key_here")
        print("\nOr enter it now:")
        api_key = input("Enter Gemini API Key: ").strip()
        if api_key:
            os.environ["GEMINI_API_KEY"] = api_key
            print("✅ API key set successfully!")
        else:
            print("❌ No API key provided. Exiting...")
            return
    
    # Initialize advisor
    try:
        print("\n🔄 Initializing AI Advisor...")
        advisor = SDBFinancialAdvisor()
        print("✅ AI Advisor ready!")
        print(f"📊 Loaded {len(advisor.db.products)} products and {len(advisor.db.faq)} FAQ items")
    except Exception as e:
        print(f"❌ Error initializing advisor: {e}")
        print("Please check your API key and try again.")
        return
    
    # Interactive chat loop
    conversation_count = 0
    print("\n" + "=" * 70)
    print("💬 Chat Started! Type your questions below:")
    print("=" * 70)
    
    while True:
        try:
            # Get user input
            user_input = input("\n👤 You: ").strip()
            
            # Handle empty input
            if not user_input:
                continue
            
            # Handle commands
            if user_input.lower() in ['quit', 'exit', 'خروج']:
                print("\n👋 Thank you! Goodbye! 🏦")
                break
            
            elif user_input.lower() == 'help':
                print_help()
                continue
            
            elif user_input.lower() == 'clear':
                clear_screen()
                print_header()
                advisor.memory.clear()
                conversation_count = 0
                print("\n🔄 Chat history cleared!")
                continue
            
            elif user_input.lower() == 'profile':
                print_profile(advisor)
                continue
            
            elif user_input.lower() == 'products':
                list_products(advisor)
                continue
            
            elif user_input.lower() == 'faq':
                show_faq(advisor)
                continue
            
            elif user_input.lower() == 'reset':
                reset_profile(advisor)
                continue
            
            # Process with AI agent
            conversation_count += 1
            print(f"\n🤖 Advisor: ", end="", flush=True)
            
            # Get AI response
            response = advisor.chat(user_input)
            print(response)
            
            # Show profile update after a few conversations
            if conversation_count == 3 and any([advisor.user_profile.age, advisor.user_profile.monthly_income]):
                print(f"\n📊 {advisor.get_user_profile_summary()}")
            
            # Show conversation count
            if conversation_count % 5 == 0:
                print(f"\n💡 Tip: Type 'help' for commands, 'profile' to see your info")
        
        except KeyboardInterrupt:
            print("\n\n👋 Chat interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")
            print("Please try again or type 'help' for assistance.")

if __name__ == "__main__":
    main()
