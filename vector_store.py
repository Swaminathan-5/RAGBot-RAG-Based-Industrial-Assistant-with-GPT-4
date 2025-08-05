import os
import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings

from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain.schema import Document

from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VectorStore:
    """Manages ChromaDB vector store for industrial support knowledge base."""
    
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=Config.EMBEDDING_MODEL,
            model_kwargs={'device': 'cpu'}
        )
        
        # Initialize ChromaDB client
        self.client = chromadb.PersistentClient(
            path=Config.CHROMA_PERSIST_DIRECTORY,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=Config.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        # Initialize LangChain vector store
        self.vectorstore = Chroma(
            client=self.client,
            collection_name=Config.CHROMA_COLLECTION_NAME,
            embedding_function=self.embeddings
        )
        
        logger.info(f"Vector store initialized with collection: {Config.CHROMA_COLLECTION_NAME}")
    
    def add_documents(self, documents: List[Document]) -> None:
        """Add documents to the vector store."""
        try:
            # Add documents to ChromaDB
            self.vectorstore.add_documents(documents)
            
            logger.info(f"Successfully added {len(documents)} documents to vector store")
            
        except Exception as e:
            logger.error(f"Error adding documents to vector store: {e}")
            raise
    
    def similarity_search(
        self, 
        query: str, 
        k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """Search for similar documents based on query."""
        try:
            results = self.vectorstore.similarity_search(
                query=query,
                k=k,
                filter=filter_dict
            )
            
            logger.info(f"Retrieved {len(results)} documents for query: {query[:50]}...")
            return results
            
        except Exception as e:
            logger.error(f"Error in similarity search: {e}")
            raise
    
    def similarity_search_with_score(
        self, 
        query: str, 
        k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[tuple]:
        """Search for similar documents with similarity scores."""
        try:
            results = self.vectorstore.similarity_search_with_score(
                query=query,
                k=k,
                filter=filter_dict
            )
            
            logger.info(f"Retrieved {len(results)} documents with scores for query: {query[:50]}...")
            return results
            
        except Exception as e:
            logger.error(f"Error in similarity search with score: {e}")
            raise
    
    def search_by_equipment_type(self, equipment_type: str, query: str, k: int = 5) -> List[Document]:
        """Search for documents related to specific equipment type."""
        filter_dict = {"equipment_type": equipment_type}
        return self.similarity_search(query, k, filter_dict)
    
    def search_by_document_type(self, doc_type: str, query: str, k: int = 5) -> List[Document]:
        """Search for documents of specific type (manual, log, ticket, etc.)."""
        filter_dict = {"doc_type": doc_type}
        return self.similarity_search(query, k, filter_dict)
    
    def search_by_keywords(self, keywords: List[str], query: str, k: int = 5) -> List[Document]:
        """Search for documents containing specific industrial keywords."""
        # Create filter for documents containing any of the keywords
        filter_dict = {"industrial_keywords": {"$in": keywords}}
        return self.similarity_search(query, k, filter_dict)
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store collection."""
        try:
            count = self.collection.count()
            
            # Get sample documents to analyze metadata
            sample_docs = self.collection.get(limit=100)
            
            # Analyze document types
            doc_types = {}
            equipment_types = {}
            
            if sample_docs['metadatas']:
                for metadata in sample_docs['metadatas']:
                    if metadata:
                        doc_type = metadata.get('doc_type', 'unknown')
                        doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
                        
                        equipment_type = metadata.get('equipment_type', 'unknown')
                        equipment_types[equipment_type] = equipment_types.get(equipment_type, 0) + 1
            
            stats = {
                "total_documents": count,
                "document_types": doc_types,
                "equipment_types": equipment_types,
                "collection_name": Config.CHROMA_COLLECTION_NAME
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {"error": str(e)}
    
    def delete_collection(self) -> None:
        """Delete the entire collection (use with caution)."""
        try:
            self.client.delete_collection(Config.CHROMA_COLLECTION_NAME)
            logger.info(f"Deleted collection: {Config.CHROMA_COLLECTION_NAME}")
        except Exception as e:
            logger.error(f"Error deleting collection: {e}")
            raise
    
    def reset_collection(self) -> None:
        """Reset the collection by deleting and recreating it."""
        try:
            self.delete_collection()
            
            # Recreate collection
            self.collection = self.client.get_or_create_collection(
                name=Config.CHROMA_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"}
            )
            
            # Reinitialize vector store
            self.vectorstore = Chroma(
                client=self.client,
                collection_name=Config.CHROMA_COLLECTION_NAME,
                embedding_function=self.embeddings
            )
            
            logger.info("Collection reset successfully")
            
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            raise 