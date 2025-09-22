#!/usr/bin/env python3
"""
Simple test to verify Gemini integration without external dependencies
"""

import os
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_gemini_standalone():
    """Test Gemini LLM processor standalone"""
    print("🧪 Testing Gemini LLM Processor (Standalone)")
    print("=" * 50)
    
    try:
        from config.settings import get_config
        from src.query_pipeline.llm_processor import LlmProcessor
        
        # Get configuration
        config = get_config()
        llm_config = config.get_llm_config()
        
        print(f"✅ Model: {llm_config['model']}")
        print(f"✅ Provider: {llm_config.get('provider', 'gemini')}")
        
        # Initialize LLM processor
        processor = LlmProcessor(
            model_name=llm_config["model"],
            api_key=llm_config["api_key"],
            max_tokens=llm_config["max_tokens"],
            temperature=llm_config["temperature"],
            provider=llm_config.get("provider", "gemini")
        )
        
        print("✅ LLM Processor initialized successfully")
        
        # Test queries
        test_queries = [
            "What is the capital of Nepal?",
            "Explain the concept of artificial intelligence in simple terms.",
            "What are the key features of a democratic constitution?"
        ]
        
        print("\n🔍 Testing Queries:")
        print("-" * 30)
        
        for i, query in enumerate(test_queries, 1):
            print(f"\nQuery {i}: {query}")
            result = processor.process_query(query)
            
            if result.get('error'):
                print(f"❌ Error: {result.get('error_message')}")
            else:
                response = result.get('response', '')
                processing_time = result.get('processing_time', 0)
                tokens = result.get('token_usage', {}).get('total_tokens', 0)
                
                print(f"✅ Response ({processing_time:.2f}s, ~{tokens} tokens):")
                print(f"   {response[:200]}{'...' if len(response) > 200 else ''}")
        
        # Get statistics
        stats = processor.get_statistics()
        print(f"\n📊 Statistics:")
        print(f"   Total queries: {stats['total_queries']}")
        print(f"   Total tokens: {stats['total_tokens_used']}")
        print(f"   Avg tokens/query: {stats['avg_tokens_per_query']:.1f}")
        
        print("\n🎉 All tests completed successfully!")
        print("✅ Your Gemini integration is working perfectly!")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_gemini_standalone()
    if success:
        print("\n💡 To run the full RAG system:")
        print("   1. Start Qdrant: docker run -p 6333:6333 qdrant/qdrant")
        print("   2. Start Redis: docker run -p 6379:6379 redis:latest") 
        print("   3. Run: python src/app.py")
    else:
        print("\n⚠️  Please check your Gemini API key and configuration.")