import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = "gpt-4-turbo-preview"
    
    # ChromaDB Configuration
    CHROMA_PERSIST_DIRECTORY = "./chroma_db"
    CHROMA_COLLECTION_NAME = "industrial_support_knowledge"
    
    # LangChain Configuration
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200
    MAX_TOKENS = 4000
    TEMPERATURE = 0.1
    
    # Embedding Configuration
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    
    # File Processing
    SUPPORTED_FORMATS = ['.txt', '.pdf', '.md', '.csv', '.json', '.log']
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    
    # API Configuration
    API_HOST = "0.0.0.0"
    API_PORT = 8000
    
    # Prompt Templates
    SYSTEM_PROMPT = """You are an expert Industrial Support Assistant with deep knowledge of industrial systems, 
    machinery, and technical documentation. Your role is to:
    
    1. Analyze support tickets and technical issues
    2. Provide accurate, actionable solutions
    3. Reference relevant documentation and manuals
    4. Suggest preventive maintenance steps
    5. Escalate complex issues when necessary
    
    Always provide clear, step-by-step instructions and safety warnings when applicable."""
    
    QUERY_PROMPT = """Based on the following context from industrial documentation and support logs, 
    please provide a comprehensive answer to the user's question:
    
    Context: {context}
    
    Question: {question}
    
    Please provide:
    1. A clear diagnosis of the issue
    2. Step-by-step resolution steps
    3. Relevant safety considerations
    4. Preventive measures
    5. When to escalate to senior technicians
    
    Answer:""" 