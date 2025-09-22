#!/usr/bin/env python3
"""
Minimal RAG System for Nepal Constitution - Quick Start Version
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import logging

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Initialize FastAPI app
app = FastAPI(
    title="Nepal Constitution RAG System",
    version="1.0.0",
    description="RAG System for Nepal Constitution Q&A with Gemini"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class QueryRequest(BaseModel):
    query: str
    response_type: str = "default"

class QueryResponse(BaseModel):
    response: str
    processing_time: float
    timestamp: str
    model: str = "gemini-1.5-flash"

class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: str

# Global LLM processor
llm_processor = None

@app.on_event("startup")
async def startup_event():
    """Initialize the system on startup"""
    global llm_processor
    
    try:
        # Import here to avoid startup issues
        from config.settings import get_config
        from src.query_pipeline.llm_processor import LlmProcessor
        
        config = get_config()
        llm_config = config.get_llm_config()
        
        llm_processor = LlmProcessor(
            model_name=llm_config["model"],
            api_key=llm_config["api_key"],
            max_tokens=llm_config["max_tokens"],
            temperature=llm_config["temperature"],
            provider=llm_config.get("provider", "gemini")
        )
        
        logging.info("Minimal RAG System started successfully with Gemini")
        
    except Exception as e:
        logging.error(f"Failed to start system: {e}")
        raise

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy" if llm_processor else "unhealthy",
        version="1.0.0",
        timestamp=datetime.now().isoformat()
    )

@app.post("/query", response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    """Query the system using Gemini"""
    if not llm_processor:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        start_time = datetime.now()
        
        # Add context about Nepal Constitution if the query seems related
        context_prompt = f"""
You are an AI assistant helping with questions about Nepal and its Constitution. 
Please provide accurate, helpful responses based on your knowledge.

User Question: {request.query}

Response:"""
        
        result = llm_processor.process_query(context_prompt, prompt_type=request.response_type)
        
        if result.get('error'):
            raise HTTPException(status_code=500, detail=result.get('error_message', 'Unknown error'))
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return QueryResponse(
            response=result['response'],
            processing_time=processing_time,
            timestamp=datetime.now().isoformat(),
            model=result.get('model', 'gemini-1.5-flash')
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in query endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    """Root endpoint with system info"""
    return {
        "message": "Nepal Constitution RAG System with Gemini",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "query": "/query",
            "docs": "/docs"
        },
        "status": "running"
    }

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    uvicorn.run(
        "minimal_app:app",
        host="0.0.0.0",
        port=8000,
        reload=False
    )