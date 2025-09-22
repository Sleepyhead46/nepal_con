#!/usr/bin/env python3
"""
Test script to verify Gemini integration is working correctly
"""

import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    
    try:
        import google.generativeai as genai
        print("✅ google.generativeai imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import google.generativeai: {e}")
        return False
    
    try:
        from config.settings import get_config
        print("✅ config.settings imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import config.settings: {e}")
        return False
    
    try:
        from src.query_pipeline.llm_processor import LlmProcessor
        print("✅ LlmProcessor imported successfully")
    except ImportError as e:
        print(f"❌ Failed to import LlmProcessor: {e}")
        return False
    
    return True

def test_configuration():
    """Test configuration loading"""
    print("\nTesting configuration...")
    
    try:
        from config.settings import get_config
        config = get_config()
        
        llm_config = config.get_llm_config()
        print(f"✅ LLM Model: {llm_config['model']}")
        print(f"✅ Provider: {llm_config.get('provider', 'gemini')}")
        print(f"✅ Max Tokens: {llm_config['max_tokens']}")
        print(f"✅ Temperature: {llm_config['temperature']}")
        
        api_key = llm_config.get('api_key')
        if api_key:
            print(f"✅ API Key: {'*' * (len(api_key) - 4)}{api_key[-4:]}")
        else:
            print("⚠️  No API key found (set GEMINI_API_KEY environment variable)")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_llm_processor():
    """Test LLM processor initialization"""
    print("\nTesting LLM processor...")
    
    try:
        from src.query_pipeline.llm_processor import LlmProcessor
        from config.settings import get_config
        
        config = get_config()
        llm_config = config.get_llm_config()
        
        # Test initialization
        processor = LlmProcessor(
            model_name=llm_config["model"],
            api_key=llm_config["api_key"],
            max_tokens=llm_config["max_tokens"],
            temperature=llm_config["temperature"],
            provider=llm_config.get("provider", "gemini")
        )
        
        print("✅ LlmProcessor initialized successfully")
        
        # Test statistics
        stats = processor.get_statistics()
        print(f"✅ Statistics: {stats}")
        
        return True
        
    except Exception as e:
        print(f"❌ LlmProcessor test failed: {e}")
        return False

def test_simple_query():
    """Test a simple query if API key is available"""
    print("\nTesting simple query...")
    
    try:
        from src.query_pipeline.llm_processor import LlmProcessor
        from config.settings import get_config
        
        config = get_config()
        llm_config = config.get_llm_config()
        
        api_key = llm_config.get('api_key')
        if not api_key or api_key == "your_gemini_api_key_here":
            print("⚠️  Skipping query test - no valid API key found")
            return True
        
        processor = LlmProcessor(
            model_name=llm_config["model"],
            api_key=api_key,
            max_tokens=llm_config["max_tokens"],
            temperature=llm_config["temperature"],
            provider=llm_config.get("provider", "gemini")
        )
        
        # Test simple query
        result = processor.process_query("What is 2+2?")
        
        if result.get('error'):
            print(f"❌ Query failed: {result.get('error_message')}")
            return False
        else:
            print(f"✅ Query successful: {result.get('response', '')[:100]}...")
            return True
        
    except Exception as e:
        print(f"❌ Query test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Gemini Integration Configuration\n")
    print("=" * 50)
    
    tests = [
        test_imports,
        test_configuration,
        test_llm_processor,
        test_simple_query
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Tests completed: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All tests passed! Gemini integration is ready.")
    else:
        print("⚠️  Some tests failed. Please check the configuration.")
        
        if passed < 2:  # If basic imports fail
            print("\n💡 To fix dependency issues, run:")
            print("   pip install -r requirements.txt")

if __name__ == "__main__":
    main()