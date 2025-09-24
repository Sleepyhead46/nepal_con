import logging
import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
import traceback
from datetime import datetime

# FastAPI imports
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import all components
from config.settings import settings, get_config
from src.document_ingestion.pdf_processor import PdfProcessor
from src.document_ingestion.text_chunker import TextChunker
from src.document_ingestion.metadata_extractor import MetadataExtractor
from src.embeddings.embedding_model import EmbeddingModel
from src.embeddings.vector_store import VectorStore
from src.query_pipeline.cache_lookup import CacheLookup
from src.query_pipeline.kb_lookup import KbLookup
from src.query_pipeline.llm_processor import LlmProcessor
from src.answer_generation.response_generator import ResponseGenerator
from src.caching.cache_manager import CacheManager

# Pydantic models for API
class QueryRequest(BaseModel):
    query: str
    response_type: str = "default"
    include_sources: bool = True
    max_results: int = 5

class QueryResponse(BaseModel):
    response: str
    sources: Optional[List[Dict]] = None
    confidence_score: float
    processing_time: float
    timestamp: str

class DocumentUploadResponse(BaseModel):
    success: bool
    message: str
    document_id: Optional[str] = None
    chunks_created: int = 0

class HealthResponse(BaseModel):
    status: str
    version: str
    components: Dict[str, str]
    timestamp: str

# Global components
app_components = {}

class RAGSystem:
    def __init__(self, config):
        """Initialize the RAG system with all components"""
        self.config = config
        self.logger = self._setup_logging()
        
        # Initialize components
        self._initialize_components()
        
        self.logger.info("RAG System initialized successfully")

    def _setup_logging(self):
        """Set up logging configuration"""
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler('rag_system.log')
            ]
        )
        return logging.getLogger(__name__)

    def _initialize_components(self):
        """Initialize all RAG system components"""
        try:
            # Initialize embedding model
            self.logger.info("Initializing embedding model...")
            embedding_config = self.config.get_embedding_config()
            self.embedding_model = EmbeddingModel(
                model_name=embedding_config["model_name"],
                device=embedding_config["device"]
            )
            
            # Initialize vector store
            self.logger.info("Initializing vector store...")
            qdrant_config = self.config.get_qdrant_config()
            self.vector_store = VectorStore(
                host=qdrant_config["host"],
                port=qdrant_config["port"],
                collection_name=qdrant_config["collection_name"]
            )
            
            # Create collection if it doesn't exist
            self.vector_store.create_collection(self.config.vector_dimension)
            
            # Initialize cache manager
            self.logger.info("Initializing cache manager...")
            cache_config = self.config.get_cache_config()
            self.cache_manager = CacheManager(
                redis_host=cache_config["redis_host"],
                redis_port=cache_config["redis_port"],
                redis_db=cache_config["redis_db"],
                default_ttl=cache_config["timeout"],
                max_memory_size=cache_config["max_size"]
            )
            
            # Initialize LLM processor
            self.logger.info("Initializing LLM processor...")
            llm_config = self.config.get_llm_config()
            self.llm_processor = LlmProcessor(
                model_name=llm_config["model"],
                api_key=llm_config["api_key"],
                max_tokens=llm_config["max_tokens"],
                temperature=llm_config["temperature"],
                provider=llm_config.get("provider", "gemini")
            )
            
            # Initialize other components
            self.cache_lookup = CacheLookup(self.cache_manager)
            self.kb_lookup = KbLookup(self.vector_store, self.embedding_model)
            self.response_generator = ResponseGenerator(
                self.llm_processor, 
                max_context_length=self.config.max_context_length
            )
            
            # Document processing components
            self.pdf_processor = PdfProcessor("")  # Path will be set per document
            chunking_config = self.config.get_chunking_config()
            self.text_chunker = TextChunker(
                chunk_size=chunking_config["chunk_size"],
                chunk_overlap=chunking_config["chunk_overlap"],
                min_chunk_size=chunking_config["min_chunk_size"]
            )
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing components: {e}")
            raise

    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process a document through the complete ingestion pipeline
        
        Args:
            file_path: Path to the document file
            
        Returns:
            Processing results with metadata
        """
        try:
            self.logger.info(f"Processing document: {file_path}")
            
            # Extract metadata
            metadata_extractor = MetadataExtractor(file_path)
            metadata = metadata_extractor.extract_metadata()
            
            # Process PDF
            self.pdf_processor.file_path = file_path
            pdf_result = self.pdf_processor.process_pdf()
            
            if 'error' in pdf_result:
                return pdf_result
            
            # Chunk text
            chunks = self.text_chunker.process_document(
                pdf_result['normalized_text'],
                method=self.config.chunking_method
            )
            
            # Generate embeddings
            chunk_texts = [chunk['text'] for chunk in chunks]
            embeddings = self.embedding_model.generate_embeddings(chunk_texts)
            
            # Prepare payloads for vector store
            payloads = []
            for i, chunk in enumerate(chunks):
                payload = {
                    'text': chunk['text'],
                    'chunk_id': chunk['chunk_id'],
                    'source': os.path.basename(file_path),
                    'file_path': file_path,
                    'metadata': metadata,
                    'chunk_metadata': chunk
                }
                payloads.append(payload)
            
            # Store in vector database
            vector_ids = self.vector_store.add_vectors(embeddings, payloads)
            
            result = {
                'success': True,
                'document_id': vector_ids[0] if vector_ids else None,
                'chunks_created': len(chunks),
                'embeddings_stored': len(vector_ids),
                'metadata': metadata,
                'processing_stats': {
                    'total_pages': pdf_result.get('total_pages', 0),
                    'total_chars': pdf_result.get('total_chars', 0),
                    'total_words': pdf_result.get('total_words', 0)
                }
            }
            
            self.logger.info(f"Document processed successfully: {len(chunks)} chunks created")
            return result
            
        except Exception as e:
            self.logger.error(f"Error processing document: {e}")
            return {
                'success': False,
                'error': str(e),
                'traceback': traceback.format_exc()
            }

    def query_system(self, query: str, response_type: str = "default", 
                    include_sources: bool = True, max_results: int = 5) -> Dict[str, Any]:
        """
        Process a query through the complete RAG pipeline
        
        Args:
            query: User query
            response_type: Type of response to generate
            include_sources: Whether to include source citations
            max_results: Maximum number of results to retrieve
            
        Returns:
            Query response with metadata
        """
        try:
            start_time = datetime.now()
            self.logger.info(f"Processing query: {query[:100]}...")
            
            # Check cache first
            cached_result = self.cache_lookup.check_cache(query)
            if cached_result:
                self.logger.info("Returning cached result")
                cached_result['from_cache'] = True
                return cached_result
            
            # Search knowledge base
            retrieved_docs = self.kb_lookup.query(
                query, 
                top_k=max_results, 
                score_threshold=self.config.similarity_threshold
            )
            
            # Generate response
            response_data = self.response_generator.generate_response(
                query=query,
                retrieved_info=retrieved_docs,
                response_type=response_type,
                include_sources=include_sources
            )
            
            # Cache the result
            processing_time = (datetime.now() - start_time).total_seconds()
            response_data['processing_time'] = processing_time
            response_data['from_cache'] = False
            
            self.cache_lookup.cache_result(
                query, 
                response_data, 
                ttl=self.config.cache_timeout
            )
            
            self.logger.info(f"Query processed in {processing_time:.2f} seconds")
            return response_data
            
        except Exception as e:
            self.logger.error(f"Error processing query: {e}")
            return {
                'response': "I encountered an error while processing your query. Please try again.",
                'error': True,
                'error_message': str(e),
                'processing_time': (datetime.now() - start_time).total_seconds(),
                'timestamp': datetime.now().isoformat()
            }

    def get_health_status(self) -> Dict[str, Any]:
        """Get system health status"""
        components_status = {}
        
        # Check vector store
        try:
            collection_info = self.vector_store.get_collection_info()
            components_status['vector_store'] = 'healthy'
        except:
            components_status['vector_store'] = 'unhealthy'
        
        # Check cache
        try:
            cache_health = self.cache_manager.health_check()
            components_status['cache'] = 'healthy' if cache_health['redis'] else 'degraded'
        except:
            components_status['cache'] = 'unhealthy'
        
        # Check LLM
        try:
            llm_stats = self.llm_processor.get_statistics()
            components_status['llm'] = 'healthy'
        except:
            components_status['llm'] = 'unhealthy'
        
        overall_status = 'healthy' if all(
            status == 'healthy' for status in components_status.values()
        ) else 'degraded'
        
        return {
            'status': overall_status,
            'components': components_status,
            'version': self.config.app_version,
            'timestamp': datetime.now().isoformat()
        }

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="RAG System for Nepal Constitution Q&A"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global RAG system instance
rag_system = None

@app.on_event("startup")
async def startup_event():
    """Initialize the RAG system on startup"""
    global rag_system
    
    try:
        config = get_config()
        rag_system = RAGSystem(config)
        
        # Validate settings
        errors = config.validate_settings()
        if errors:
            for error in errors:
                logging.warning(f"Configuration warning: {error}")
        
        logging.info("RAG System started successfully")
        
    except Exception as e:
        logging.error(f"Failed to start RAG system: {e}")
        raise

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    if not rag_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    health_status = rag_system.get_health_status()
    return HealthResponse(**health_status)

@app.post("/query", response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    """Query the RAG system"""
    if not rag_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        result = rag_system.query_system(
            query=request.query,
            response_type=request.response_type,
            include_sources=request.include_sources,
            max_results=request.max_results
        )
        
        if result.get('error'):
            raise HTTPException(status_code=500, detail=result.get('error_message', 'Unknown error'))
        
        return QueryResponse(
            response=result['response'],
            sources=result.get('sources'),
            confidence_score=result.get('confidence_score', 0.0),
            processing_time=result.get('processing_time', 0.0),
            timestamp=result.get('timestamp', datetime.now().isoformat())
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in query endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a document"""
    if not rag_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    # Validate file type
    if not any(file.filename.endswith(ext) for ext in settings.supported_file_types):
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported file type. Supported types: {settings.supported_file_types}"
        )
    
    try:
        # Save uploaded file
        upload_dir = Path(settings.documents_path)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_dir / file.filename
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Process document
        result = rag_system.process_document(str(file_path))
        
        if not result.get('success'):
            raise HTTPException(status_code=500, detail=result.get('error', 'Processing failed'))
        
        return DocumentUploadResponse(
            success=True,
            message="Document processed successfully",
            document_id=result.get('document_id'),
            chunks_created=result.get('chunks_created', 0)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in upload endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/documents")
async def list_documents():
    """List all uploaded documents"""
    if not rag_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        documents_dir = Path(settings.documents_path)
        documents = []
        
        if documents_dir.exists():
            for file_path in documents_dir.glob("*"):
                if file_path.is_file() and file_path.suffix.lower() in settings.supported_file_types:
                    stat = file_path.stat()
                    documents.append({
                        "filename": file_path.name,
                        "size": stat.st_size,
                        "size_mb": round(stat.st_size / (1024 * 1024), 2),
                        "uploaded_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "file_type": file_path.suffix.lower()
                    })
        
        # Sort by upload time (newest first)
        documents.sort(key=lambda x: x["uploaded_at"], reverse=True)
        
        return {
            "documents": documents,
            "total_count": len(documents),
            "total_size_mb": round(sum(doc["size"] for doc in documents) / (1024 * 1024), 2)
        }
        
    except Exception as e:
        logging.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_system_stats():
    """Get system statistics"""
    if not rag_system:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        stats = {
            'vector_store': rag_system.vector_store.get_collection_info(),
            'cache': rag_system.cache_manager.get_cache_stats(),
            'llm': rag_system.llm_processor.get_statistics(),
            'kb_lookup': rag_system.kb_lookup.get_statistics(),
            'response_generator': rag_system.response_generator.get_statistics()
        }
        return stats
    except Exception as e:
        logging.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def main():
    """Run the application"""
    import uvicorn
    
    # Load configuration
    config = get_config()
    
    # Run the FastAPI application
    uvicorn.run(
        "app:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level=config.log_level.lower()
    )

if __name__ == "__main__":
    main()