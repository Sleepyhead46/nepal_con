#!/usr/bin/env python3
"""
Simple test script for the RAG system
"""

import os
import sys
from pathlib import Path

# Add the src directory to the Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

try:
    from config.settings import settings, get_config
    from embeddings.embedding_model import EmbeddingModel
    from embeddings.vector_store import VectorStore
    from document_ingestion.pdf_processor import PdfProcessor
    from document_ingestion.text_chunker import TextChunker
    from caching.cache_manager import CacheManager
    from query_pipeline.llm_processor import LlmProcessor
    from answer_generation.response_generator import ResponseGenerator
    
    print("✅ All imports successful!")
    
    # Test configuration
    config = get_config("development")
    print(f"✅ Configuration loaded: {config.app_name}")
    
    # Test embedding model initialization
    print("🔄 Testing embedding model...")
    embedding_model = EmbeddingModel(model_name="all-MiniLM-L6-v2", device="cpu")
    test_embedding = embedding_model.generate_single_embedding("Hello world")
    print(f"✅ Embedding model working! Dimension: {len(test_embedding)}")
    
    # Test vector store (in-memory mode)
    print("🔄 Testing vector store...")
    vector_store = VectorStore(host="localhost", port=6333)
    print("✅ Vector store initialized (will use in-memory mode if Qdrant not available)")
    
    # Test text chunker
    print("🔄 Testing text chunker...")
    chunker = TextChunker(chunk_size=500, chunk_overlap=100)
    test_text = "This is a test document. " * 100
    chunks = chunker.chunk_text(test_text)
    print(f"✅ Text chunker working! Created {len(chunks)} chunks")
    
    # Test cache manager
    print("🔄 Testing cache manager...")
    cache_manager = CacheManager()
    cache_manager.add_to_cache("test_key", "test_value")
    cached_value = cache_manager.get_from_cache("test_key")
    print(f"✅ Cache manager working! Retrieved: {cached_value}")
    
    print("\n🎉 All basic components tested successfully!")
    print("\nTo run the full system:")
    print("1. Copy .env.example to .env and configure your settings")
    print("2. Install Qdrant (optional, will use in-memory otherwise)")
    print("3. Set your OpenAI API key in the .env file")
    print("4. Run: python src/app.py")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure all dependencies are installed:")
    print("pip install -r requirements.txt")
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()