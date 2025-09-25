#!/usr/bin/env python3
"""
Test script to verify Hugging Face connection
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path
sys.path.insert(0, 'src')

def test_huggingface_connection():
    """Test Hugging Face connection"""
    print("🧪 Testing Hugging Face Connection...")
    
    # Check if token is available
    hf_token = os.getenv('HF_API_TOKEN')
    if not hf_token:
        print("❌ No HF_API_TOKEN found in environment")
        return False
    
    print(f"✅ Found HF_API_TOKEN: {hf_token[:10]}...")
    
    try:
        from langchain_huggingface import ChatHuggingFace, HuggingFacePipeline
        from langchain_core.messages import HumanMessage, SystemMessage
        print("✅ LangChain Hugging Face imports successful")
        
        # Set the token
        os.environ["HUGGINGFACEHUB_API_TOKEN"] = hf_token
        
        # Test with a simple model using local pipeline
        print("🤖 Testing with GPT-2 using local pipeline...")
        llm = HuggingFacePipeline.from_model_id(
            model_id="gpt2",
            task="text-generation",
            pipeline_kwargs=dict(
                max_new_tokens=50,
                do_sample=True,
                temperature=0.7,
                return_full_text=False,
            ),
        )
        
        chat_model = ChatHuggingFace(llm=llm)
        
        # Test a simple message
        messages = [
            SystemMessage(content="You are a helpful assistant."),
            HumanMessage(content="Hello, how are you?")
        ]
        
        print("🤖 Sending test message...")
        response = chat_model.invoke(messages)
        
        print(f"✅ Response received: {type(response)}")
        if hasattr(response, 'content'):
            print(f"✅ Response content: {response.content[:100]}...")
        else:
            print(f"⚠️ Response attributes: {dir(response)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing Hugging Face: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        return False

if __name__ == "__main__":
    success = test_huggingface_connection()
    if success:
        print("🎉 Hugging Face connection test successful!")
    else:
        print("💥 Hugging Face connection test failed!")
