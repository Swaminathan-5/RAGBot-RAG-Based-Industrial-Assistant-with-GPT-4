import logging
from typing import List, Dict, Any, Optional
import json

from langchain.chat_models import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.chains.question_answering import load_qa_chain
from langchain.callbacks import get_openai_callback

from config import Config
from vector_store import VectorStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RAGEngine:
    """RAG (Retrieval-Augmented Generation) engine for industrial support queries."""
    
    def __init__(self, vector_store: VectorStore):
        self.vector_store = vector_store
        
        # Initialize OpenAI LLM
        self.llm = ChatOpenAI(
            model_name=Config.OPENAI_MODEL,
            temperature=Config.TEMPERATURE,
            max_tokens=Config.MAX_TOKENS,
            openai_api_key=Config.OPENAI_API_KEY
        )
        
        # Create prompt template
        self.prompt_template = ChatPromptTemplate.from_template(
            Config.QUERY_PROMPT
        )
        
        # Initialize QA chain
        self.qa_chain = load_qa_chain(
            llm=self.llm,
            chain_type="stuff",
            prompt=self.prompt_template
        )
        
        logger.info("RAG Engine initialized successfully")
    
    def generate_response(
        self, 
        query: str, 
        k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
        include_sources: bool = True
    ) -> Dict[str, Any]:
        """Generate a response using RAG approach."""
        try:
            # Retrieve relevant documents
            relevant_docs = self.vector_store.similarity_search(
                query=query,
                k=k,
                filter_dict=filter_dict
            )
            
            if not relevant_docs:
                return {
                    "answer": "I couldn't find any relevant information in the knowledge base for your query. Please try rephrasing your question or contact a senior technician for assistance.",
                    "sources": [],
                    "confidence": 0.0,
                    "tokens_used": 0
                }
            
            # Prepare context from retrieved documents
            context = self._prepare_context(relevant_docs)
            
            # Generate response using OpenAI
            with get_openai_callback() as cb:
                response = self.qa_chain.run({
                    "context": context,
                    "question": query
                })
                
                tokens_used = cb.total_tokens
                cost = cb.total_cost
            
            # Calculate confidence based on document relevance
            confidence = self._calculate_confidence(relevant_docs, query)
            
            # Prepare sources information
            sources = []
            if include_sources:
                sources = self._extract_sources(relevant_docs)
            
            result = {
                "answer": response,
                "sources": sources,
                "confidence": confidence,
                "tokens_used": tokens_used,
                "cost": cost,
                "documents_retrieved": len(relevant_docs)
            }
            
            logger.info(f"Generated response for query: {query[:50]}... (confidence: {confidence:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return {
                "answer": f"An error occurred while processing your query: {str(e)}. Please try again or contact support.",
                "sources": [],
                "confidence": 0.0,
                "tokens_used": 0,
                "error": str(e)
            }
    
    def generate_equipment_specific_response(
        self, 
        query: str, 
        equipment_type: str,
        k: int = 5
    ) -> Dict[str, Any]:
        """Generate response specifically for equipment-related queries."""
        filter_dict = {"equipment_type": equipment_type}
        return self.generate_response(query, k, filter_dict)
    
    def generate_document_type_response(
        self, 
        query: str, 
        doc_type: str,
        k: int = 5
    ) -> Dict[str, Any]:
        """Generate response based on specific document type."""
        filter_dict = {"doc_type": doc_type}
        return self.generate_response(query, k, filter_dict)
    
    def generate_keyword_filtered_response(
        self, 
        query: str, 
        keywords: List[str],
        k: int = 5
    ) -> Dict[str, Any]:
        """Generate response filtered by industrial keywords."""
        filter_dict = {"industrial_keywords": {"$in": keywords}}
        return self.generate_response(query, k, filter_dict)
    
    def _prepare_context(self, documents: List[Document]) -> str:
        """Prepare context string from retrieved documents."""
        context_parts = []
        
        for i, doc in enumerate(documents, 1):
            # Extract metadata information
            metadata = doc.metadata
            source = metadata.get('source', 'Unknown source')
            doc_type = metadata.get('doc_type', 'document')
            equipment_type = metadata.get('equipment_type', 'general')
            
            # Create context header
            header = f"Document {i}: {source} (Type: {doc_type}, Equipment: {equipment_type})"
            
            # Add content
            content = doc.page_content.strip()
            
            context_parts.append(f"{header}\n{content}\n")
        
        return "\n".join(context_parts)
    
    def _calculate_confidence(self, documents: List[Document], query: str) -> float:
        """Calculate confidence score based on document relevance."""
        if not documents:
            return 0.0
        
        # Simple confidence calculation based on number of relevant documents
        # In a production system, you might use more sophisticated scoring
        base_confidence = min(len(documents) / 5.0, 1.0)  # Max confidence with 5+ docs
        
        # Boost confidence if documents have relevant keywords
        query_lower = query.lower()
        keyword_matches = 0
        
        for doc in documents:
            keywords = doc.metadata.get('industrial_keywords', [])
            for keyword in keywords:
                if keyword.lower() in query_lower:
                    keyword_matches += 1
        
        keyword_boost = min(keyword_matches * 0.1, 0.3)  # Max 0.3 boost from keywords
        
        return min(base_confidence + keyword_boost, 1.0)
    
    def _extract_sources(self, documents: List[Document]) -> List[Dict[str, Any]]:
        """Extract source information from documents."""
        sources = []
        
        for doc in documents:
            metadata = doc.metadata
            source_info = {
                "source": metadata.get('source', 'Unknown'),
                "doc_type": metadata.get('doc_type', 'document'),
                "equipment_type": metadata.get('equipment_type', 'general'),
                "keywords": metadata.get('industrial_keywords', []),
                "content_preview": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
            }
            sources.append(source_info)
        
        return sources
    
    def analyze_query_intent(self, query: str) -> Dict[str, Any]:
        """Analyze the intent of the user query."""
        intent_analysis = {
            "query_type": "general",
            "equipment_mentioned": [],
            "urgency_level": "normal",
            "suggested_filters": {}
        }
        
        query_lower = query.lower()
        
        # Detect equipment types
        equipment_types = ["pump", "motor", "conveyor", "compressor", "valve", "turbine", "sensor"]
        for equipment in equipment_types:
            if equipment in query_lower:
                intent_analysis["equipment_mentioned"].append(equipment)
                intent_analysis["suggested_filters"]["equipment_type"] = equipment
        
        # Detect urgency indicators
        urgency_words = ["urgent", "emergency", "critical", "immediate", "asap", "broken", "failed"]
        if any(word in query_lower for word in urgency_words):
            intent_analysis["urgency_level"] = "high"
        
        # Detect query types
        if any(word in query_lower for word in ["how to", "procedure", "steps", "maintenance"]):
            intent_analysis["query_type"] = "procedural"
        elif any(word in query_lower for word in ["error", "fault", "problem", "issue", "troubleshoot"]):
            intent_analysis["query_type"] = "troubleshooting"
        elif any(word in query_lower for word in ["schedule", "when", "frequency"]):
            intent_analysis["query_type"] = "scheduling"
        
        return intent_analysis
    
    def get_suggested_queries(self, query: str) -> List[str]:
        """Get suggested follow-up queries based on the current query."""
        suggestions = []
        
        query_lower = query.lower()
        
        # Equipment-specific suggestions
        if "pump" in query_lower:
            suggestions.extend([
                "What are the common pump failure modes?",
                "How often should pump bearings be lubricated?",
                "What are the signs of pump cavitation?"
            ])
        elif "conveyor" in query_lower:
            suggestions.extend([
                "How to adjust conveyor belt tension?",
                "What causes conveyor motor overload?",
                "How to prevent material buildup on conveyors?"
            ])
        elif "compressor" in query_lower:
            suggestions.extend([
                "What is the compressor maintenance schedule?",
                "How to check compressor oil levels?",
                "What are compressor safety procedures?"
            ])
        
        # General suggestions
        suggestions.extend([
            "What are the safety procedures for this equipment?",
            "How can I prevent this issue in the future?",
            "When should I escalate this to senior technicians?"
        ])
        
        return suggestions[:5]  # Return top 5 suggestions 