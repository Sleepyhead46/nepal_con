# Nepal Constitution RAG System

## Overview
The Nepal Constitution RAG (Retrieval-Augmented Generation) System is an advanced AI-powered application designed to answer questions about Nepal's Constitution. The system processes constitutional documents, creates embeddings for semantic search, and uses Large Language Models to generate accurate, contextual responses.

## Architecture
The system follows a complete RAG pipeline as shown in the architecture diagram:

1. **Document Ingestion**: PDF processing, text chunking, metadata extraction
2. **Embeddings**: Vector generation using SentenceTransformers
3. **Query Pipeline**: Cache lookup, knowledge base search, LLM processing
4. **Answer Generation**: Response generation with source citations
5. **Caching Strategy**: Multi-level caching with eviction policies

## Features
- 🔍 **Semantic Search**: Find relevant constitutional sections using vector similarity
- 🧠 **AI-Powered Responses**: Generate comprehensive answers using OpenAI GPT models
- ⚡ **Smart Caching**: Redis and in-memory caching for improved performance
- 📚 **Source Citations**: Include relevant document sections with responses
- 🔄 **Real-time Processing**: Fast document ingestion and query processing
- 📊 **Monitoring**: Built-in health checks and performance metrics
- 🌐 **RESTful API**: Easy integration with web and mobile applications

## Quick Start

### 1. Setup Environment
```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your OpenAI API key
OPENAI_API_KEY=your_openai_api_key_here
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Place Constitution Document
```bash
# Copy the Nepal Constitution PDF to the documents folder
cp Constitution-of-Nepal.pdf data/documents/
```

### 4. Run the System
```bash
# Start the RAG system
python src/app.py

# The API will be available at http://localhost:8000
```

### 5. Test the System
```bash
# Test basic functionality
python test_system.py

# Upload and process the constitution
curl -X POST "http://localhost:8000/upload" -F "file=@Constitution-of-Nepal.pdf"

# Query the system
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{"query": "What are the fundamental rights in Nepal Constitution?"}'
```

## API Usage

### Upload Document
```bash
curl -X POST "http://localhost:8000/upload" \
     -F "file=@Constitution-of-Nepal.pdf"
```

### Query System
```bash
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "What is the structure of government in Nepal?",
       "response_type": "legal",
       "include_sources": true,
       "max_results": 5
     }'
```

### Check System Health
```bash
curl "http://localhost:8000/health"
```

## Docker Setup (Optional)

### Start with Docker Compose
```bash
# Start all services (includes Qdrant and Redis)
docker-compose up -d

# View logs
docker-compose logs -f rag-system
```

## Configuration

Key settings in `.env`:
- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `EMBEDDING_MODEL_NAME`: Sentence transformer model (default: all-MiniLM-L6-v2)
- `CHUNK_SIZE`: Text chunk size for processing (default: 1000)
- `LLM_MODEL`: OpenAI model to use (default: gpt-3.5-turbo)

## Troubleshooting

### Common Issues

1. **Import Errors**: Make sure all dependencies are installed with `pip install -r requirements.txt`

2. **OpenAI API Errors**: Verify your API key is set correctly in the `.env` file

3. **Vector Store Issues**: The system will use in-memory storage if Qdrant is not available

4. **Performance**: For better performance, install and configure Redis and Qdrant

### Check System Status
```bash
# Test all components
python test_system.py

# Check API health
curl "http://localhost:8000/health"

# View system statistics
curl "http://localhost:8000/stats"
```

## Architecture Components

- **Document Ingestion**: PDF processing with PyMuPDF and PyPDF2
- **Text Chunking**: Semantic and token-based chunking strategies
- **Embeddings**: SentenceTransformers for vector generation
- **Vector Store**: Qdrant for similarity search
- **Caching**: Redis + in-memory caching with LRU/LFU eviction
- **LLM Integration**: OpenAI GPT models for response generation
- **API**: FastAPI with async support

## License
This project is licensed under the MIT License.