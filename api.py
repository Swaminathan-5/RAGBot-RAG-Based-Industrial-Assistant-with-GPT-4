from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging
import os

from config import Config
from document_processor import DocumentProcessor
from vector_store import VectorStore
from rag_engine import RAGEngine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="RAGBot - Industrial Support Ticket Assistant",
    description="AI-powered industrial support assistant using RAG (Retrieval-Augmented Generation)",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
document_processor = DocumentProcessor()
vector_store = VectorStore()
rag_engine = RAGEngine(vector_store)

# Pydantic models
class QueryRequest(BaseModel):
    query: str
    equipment_type: Optional[str] = None
    doc_type: Optional[str] = None
    keywords: Optional[List[str]] = None
    k: Optional[int] = 5
    include_sources: Optional[bool] = True

class UploadResponse(BaseModel):
    message: str
    documents_processed: int
    collection_stats: Dict[str, Any]

class StatsResponse(BaseModel):
    total_documents: int
    document_types: Dict[str, int]
    equipment_types: Dict[str, int]
    collection_name: str

@app.on_event("startup")
async def startup_event():
    """Initialize the system on startup."""
    logger.info("Starting RAGBot Industrial Support Assistant...")
    
    # Check if OpenAI API key is configured
    if not Config.OPENAI_API_KEY:
        logger.warning("OpenAI API key not found. Please set OPENAI_API_KEY environment variable.")
    
    # Load sample data if collection is empty
    stats = vector_store.get_collection_stats()
    if stats.get("total_documents", 0) == 0:
        logger.info("Loading sample industrial support data...")
        sample_docs = document_processor.create_sample_data()
        vector_store.add_documents(sample_docs)
        logger.info("Sample data loaded successfully")

@app.get("/")
async def root():
    """Root endpoint with basic information."""
    return {
        "message": "RAGBot Industrial Support Ticket Assistant",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "docs": "/docs",
            "query": "/query",
            "upload": "/upload",
            "stats": "/stats",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "openai_configured": bool(Config.OPENAI_API_KEY),
        "vector_store": "connected",
        "timestamp": "2024-01-15T10:00:00Z"
    }

@app.post("/query", response_model=Dict[str, Any])
async def query_knowledge_base(request: QueryRequest):
    """Query the industrial support knowledge base."""
    try:
        # Analyze query intent
        intent_analysis = rag_engine.analyze_query_intent(request.query)
        
        # Generate response based on filters
        if request.equipment_type:
            response = rag_engine.generate_equipment_specific_response(
                request.query, 
                request.equipment_type, 
                request.k
            )
        elif request.doc_type:
            response = rag_engine.generate_document_type_response(
                request.query, 
                request.doc_type, 
                request.k
            )
        elif request.keywords:
            response = rag_engine.generate_keyword_filtered_response(
                request.query, 
                request.keywords, 
                request.k
            )
        else:
            response = rag_engine.generate_response(
                request.query, 
                request.k, 
                include_sources=request.include_sources
            )
        
        # Add intent analysis and suggestions
        response["intent_analysis"] = intent_analysis
        response["suggested_queries"] = rag_engine.get_suggested_queries(request.query)
        
        return response
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/upload", response_model=UploadResponse)
async def upload_documents(
    files: List[UploadFile] = File(...),
    directory_path: Optional[str] = Form(None)
):
    """Upload and process industrial support documents."""
    try:
        total_processed = 0
        
        if directory_path:
            # Process entire directory
            documents = document_processor.process_directory(directory_path)
            vector_store.add_documents(documents)
            total_processed = len(documents)
        else:
            # Process uploaded files
            for file in files:
                if file.filename:
                    # Save uploaded file temporarily
                    temp_path = f"temp_{file.filename}"
                    with open(temp_path, "wb") as buffer:
                        content = await file.read()
                        buffer.write(content)
                    
                    try:
                        # Process the file
                        documents = document_processor.load_document(temp_path)
                        processed_docs = document_processor.preprocess_documents(documents)
                        chunks = document_processor.chunk_documents(processed_docs)
                        vector_store.add_documents(chunks)
                        total_processed += len(chunks)
                        
                    finally:
                        # Clean up temporary file
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
        
        # Get updated collection stats
        stats = vector_store.get_collection_stats()
        
        return UploadResponse(
            message=f"Successfully processed {total_processed} document chunks",
            documents_processed=total_processed,
            collection_stats=stats
        )
        
    except Exception as e:
        logger.error(f"Error uploading documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats", response_model=StatsResponse)
async def get_knowledge_base_stats():
    """Get statistics about the knowledge base."""
    try:
        stats = vector_store.get_collection_stats()
        return StatsResponse(**stats)
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/reset")
async def reset_knowledge_base():
    """Reset the knowledge base (use with caution)."""
    try:
        vector_store.reset_collection()
        return {"message": "Knowledge base reset successfully"}
    except Exception as e:
        logger.error(f"Error resetting knowledge base: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/equipment-types")
async def get_equipment_types():
    """Get list of equipment types in the knowledge base."""
    try:
        stats = vector_store.get_collection_stats()
        equipment_types = list(stats.get("equipment_types", {}).keys())
        return {"equipment_types": equipment_types}
    except Exception as e:
        logger.error(f"Error getting equipment types: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/document-types")
async def get_document_types():
    """Get list of document types in the knowledge base."""
    try:
        stats = vector_store.get_collection_stats()
        document_types = list(stats.get("document_types", {}).keys())
        return {"document_types": document_types}
    except Exception as e:
        logger.error(f"Error getting document types: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search")
async def search_documents(query: str, k: int = 5):
    """Search for relevant documents without generating a response."""
    try:
        documents = vector_store.similarity_search(query, k)
        
        results = []
        for doc in documents:
            results.append({
                "content": doc.page_content,
                "metadata": doc.metadata,
                "source": doc.metadata.get("source", "Unknown")
            })
        
        return {
            "query": query,
            "results": results,
            "total_found": len(results)
        }
        
    except Exception as e:
        logger.error(f"Error searching documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host=Config.API_HOST,
        port=Config.API_PORT,
        reload=True
    ) 