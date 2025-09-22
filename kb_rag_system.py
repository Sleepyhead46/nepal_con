#!/usr/bin/env python3
"""
Simple Knowledge Base RAG System for Nepal Constitution
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import logging
import json
from typing import List, Dict, Any

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Initialize FastAPI app
app = FastAPI(
    title="Nepal Constitution Knowledge Base RAG System",
    version="1.0.0",
    description="RAG System with Knowledge Base for Nepal Constitution Q&A using Gemini"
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
    use_knowledge_base: bool = True

class QueryResponse(BaseModel):
    response: str
    sources: List[str] = []
    processing_time: float
    timestamp: str
    model: str = "gemini-1.5-flash"
    knowledge_base_used: bool = False
    token_usage: Dict[str, int] = {}
    estimated_cost: float = 0.0
    context_chunks_found: int = 0
    similarity_threshold: float = 0.3
    prompt_length: int = 0
    response_length: int = 0

class KnowledgeEntry(BaseModel):
    title: str
    content: str
    category: str = "constitution"

class HealthResponse(BaseModel):
    status: str
    version: str
    knowledge_base_size: int
    timestamp: str

# Simple in-memory knowledge base
knowledge_base = []
llm_processor = None
startup_time = datetime.now()

def initialize_knowledge_base():
    """Initialize the knowledge base with Nepal Constitution content"""
    global knowledge_base
    
    # Nepal Constitution knowledge entries
    knowledge_base = [
        {
            "title": "Preamble of Nepal Constitution",
            "content": "We, the sovereign people of Nepal, having been able to fully exercise the sovereign and state power through the Constituent Assembly and being committed to protect the independence, sovereignty, territorial integrity, national unity, rights and freedoms of the people through democracy, socialism and republic-ism, draft and promulgate this Constitution through the Constituent Assembly to guarantee the rights of citizens.",
            "category": "preamble"
        },
        {
            "title": "Fundamental Rights - Article 16",
            "content": "Every person shall have the right to live with dignity. No person shall be deprived of his or her life except as may be provided by law. The capital punishment is prohibited.",
            "category": "fundamental_rights"
        },
        {
            "title": "Right to Equality - Article 18",
            "content": "All citizens shall be equal before the law. No person shall be discriminated against in the application of general laws on grounds of origin, religion, race, caste, tribe, sex, economic condition, language or geographical region, ideology or any other such ground.",
            "category": "fundamental_rights"
        },
        {
            "title": "Right to Freedom - Article 17",
            "content": "No citizen shall be deprived of his or her personal liberty except in accordance with law. Every citizen shall have the following freedoms: (a) freedom of opinion and expression, (b) freedom to assemble peacefully and without arms, (c) freedom to form political parties and unions.",
            "category": "fundamental_rights"
        },
        {
            "title": "Federal Democratic Republic - Article 4",
            "content": "Nepal is an independent, indivisible, sovereign, secular, inclusive, democratic, socialism-oriented, federal democratic republican state.",
            "category": "state_structure"
        },
        {
            "title": "Official Language - Article 7",
            "content": "The Nepali language in the Devanagari script shall be the official language of Nepal. All languages spoken as mother tongues in Nepal are the national languages of Nepal.",
            "category": "language"
        },
        {
            "title": "President - Article 60",
            "content": "There shall be a President of Nepal. The President shall be the Head of State of Nepal. The President shall be elected by an electoral college comprising members of the Federal Parliament and the Provincial Assemblies.",
            "category": "government_structure"
        },
        {
            "title": "Prime Minister - Article 76",
            "content": "The President shall appoint the leader of the political party which has a clear majority in the House of Representatives as the Prime Minister. The Prime Minister shall be the chief executive of the Government of Nepal.",
            "category": "government_structure"
        },
        {
            "title": "Federal Parliament - Article 83",
            "content": "The Federal Parliament of Nepal shall consist of two Houses: (a) House of Representatives, and (b) National Assembly. The House of Representatives shall consist of a maximum of two hundred and seventy-five members.",
            "category": "parliament"
        },
        {
            "title": "Judiciary - Article 118",
            "content": "The judicial power of Nepal shall be vested in courts and tribunals. The Supreme Court shall be the highest court in the judicial hierarchy. There shall be High Courts and District Courts as determined by federal law.",
            "category": "judiciary"
        },
        {
            "title": "Local Government - Article 214",
            "content": "Nepal shall have Village Assemblies, Municipalities and District Assemblies as units of local government. These units shall have legislative, executive and judicial powers as provided by the Constitution and federal law.",
            "category": "local_government"
        },
        {
            "title": "Citizenship - Article 10",
            "content": "Any person who was a citizen of Nepal at the commencement of this Constitution shall be a citizen of Nepal. Citizenship of Nepal shall be categorized as: (a) citizenship by descent, (b) citizenship by birth, and (c) naturalized citizenship.",
            "category": "citizenship"
        }
    ]
    
    logging.info(f"Knowledge base initialized with {len(knowledge_base)} entries")

def search_knowledge_base(query: str, max_results: int = 3) -> List[Dict[str, Any]]:
    """Search the knowledge base for relevant content"""
    query_lower = query.lower()
    results = []
    
    for entry in knowledge_base:
        score = 0
        
        # Simple keyword matching scoring
        title_words = entry["title"].lower().split()
        content_words = entry["content"].lower().split()
        query_words = query_lower.split()
        
        # Score based on keyword matches
        for word in query_words:
            if word in title_words:
                score += 3  # Title matches are more important
            if word in content_words:
                score += 1
        
        # Category-specific scoring
        if "right" in query_lower and entry["category"] == "fundamental_rights":
            score += 2
        if "government" in query_lower and "government" in entry["category"]:
            score += 2
        if "president" in query_lower and "president" in entry["title"].lower():
            score += 3
        if "parliament" in query_lower and entry["category"] == "parliament":
            score += 3
        
        if score > 0:
            results.append({
                "title": entry["title"],
                "content": entry["content"],
                "category": entry["category"],
                "score": score
            })
    
    # Sort by score and return top results
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:max_results]

@app.on_event("startup")
async def startup_event():
    """Initialize the system on startup"""
    global llm_processor
    
    try:
        # Initialize knowledge base
        initialize_knowledge_base()
        
        # Import and initialize LLM processor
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
        
        logging.info("Knowledge Base RAG System started successfully with Gemini")
        
    except Exception as e:
        logging.error(f"Failed to start system: {e}")
        raise

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy" if llm_processor else "unhealthy",
        version="1.0.0",
        knowledge_base_size=len(knowledge_base),
        timestamp=datetime.now().isoformat()
    )

@app.post("/query", response_model=QueryResponse)
async def query_endpoint(request: QueryRequest):
    """Query the system using knowledge base and Gemini"""
    if not llm_processor:
        raise HTTPException(status_code=503, detail="System not initialized")
    
    try:
        start_time = datetime.now()
        sources = []
        kb_used = False
        
        # Build the prompt
        if request.use_knowledge_base:
            # Search knowledge base for relevant content
            relevant_entries = search_knowledge_base(request.query)
            
            if relevant_entries:
                kb_used = True
                context_parts = []
                
                for entry in relevant_entries:
                    context_parts.append(f"**{entry['title']}**\n{entry['content']}")
                    sources.append(entry['title'])
                
                context = "\n\n".join(context_parts)
                
                prompt = f"""You are an expert on the Nepal Constitution. Use the following context from the Nepal Constitution to answer the user's question accurately and comprehensively.

Context from Nepal Constitution:
{context}

User Question: {request.query}

Instructions:
1. Base your answer primarily on the provided constitutional context
2. If the context doesn't fully answer the question, clearly state what information is available
3. Provide specific article references when applicable
4. Be accurate and cite the relevant constitutional provisions

Answer:"""
            else:
                prompt = f"""You are an expert on the Nepal Constitution. Please answer the following question about Nepal's Constitution based on your knowledge:

Question: {request.query}

Answer:"""
        else:
            prompt = f"""You are an AI assistant. Please answer the following question:

Question: {request.query}

Answer:"""
        
        # Get response from Gemini
        result = llm_processor.process_query(prompt, prompt_type=request.response_type)
        
        if result.get('error'):
            raise HTTPException(status_code=500, detail=result.get('error_message', 'Unknown error'))
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Calculate estimated cost (approximate for Gemini)
        token_usage = result.get('token_usage', {})
        total_tokens = token_usage.get('total_tokens', 0)
        estimated_cost = total_tokens * 0.000001  # Rough estimate: $1 per million tokens
        
        return QueryResponse(
            response=result['response'],
            sources=sources,
            processing_time=processing_time,
            timestamp=datetime.now().isoformat(),
            model=result.get('model', 'gemini-1.5-flash'),
            knowledge_base_used=kb_used,
            token_usage=token_usage,
            estimated_cost=round(estimated_cost, 6),
            context_chunks_found=len(relevant_entries) if request.use_knowledge_base else 0,
            similarity_threshold=0.3,
            prompt_length=len(prompt),
            response_length=len(result['response'])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in query endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/knowledge-base")
async def get_knowledge_base():
    """Get all knowledge base entries"""
    return {
        "total_entries": len(knowledge_base),
        "categories": list(set(entry["category"] for entry in knowledge_base)),
        "entries": knowledge_base
    }

@app.post("/knowledge-base")
async def add_knowledge_entry(entry: KnowledgeEntry):
    """Add a new entry to the knowledge base"""
    knowledge_base.append({
        "title": entry.title,
        "content": entry.content,
        "category": entry.category
    })
    
    return {
        "message": "Entry added successfully",
        "total_entries": len(knowledge_base)
    }

@app.get("/search")
async def search_endpoint(q: str, max_results: int = 5):
    """Search the knowledge base directly"""
    results = search_knowledge_base(q, max_results)
    return {
        "query": q,
        "results": results,
        "total_found": len(results)
    }

@app.get("/stats")
async def get_system_stats():
    """Get comprehensive system statistics"""
    llm_stats = llm_processor.get_statistics() if llm_processor else {}
    
    return {
        "system_stats": {
            "uptime_hours": (datetime.now() - startup_time).total_seconds() / 3600,
            "total_queries": llm_stats.get('total_queries', 0),
            "total_tokens_used": llm_stats.get('total_tokens_used', 0),
            "avg_tokens_per_query": llm_stats.get('avg_tokens_per_query', 0),
            "estimated_total_cost": llm_stats.get('total_tokens_used', 0) * 0.000001
        },
        "knowledge_base_stats": {
            "total_entries": len(knowledge_base),
            "categories": list(set(entry["category"] for entry in knowledge_base)),
            "avg_content_length": sum(len(entry["content"]) for entry in knowledge_base) / len(knowledge_base)
        },
        "model_config": {
            "llm_model": llm_stats.get('model_name', 'gemini-1.5-flash'),
            "provider": llm_stats.get('provider', 'gemini'),
            "max_tokens": llm_stats.get('max_tokens', 1500),
            "temperature": llm_stats.get('temperature', 0.7)
        }
    }

@app.get("/")
async def root():
    """Root endpoint with system info"""
    return {
        "message": "Nepal Constitution Knowledge Base RAG System with Gemini",
        "version": "1.0.0",
        "knowledge_base_size": len(knowledge_base),
        "endpoints": {
            "health": "/health",
            "query": "/query",
            "knowledge_base": "/knowledge-base",
            "search": "/search",
            "docs": "/docs"
        },
        "status": "running"
    }

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    uvicorn.run(
        "kb_rag_system:app",
        host="0.0.0.0",
        port=8001,
        reload=False
    )