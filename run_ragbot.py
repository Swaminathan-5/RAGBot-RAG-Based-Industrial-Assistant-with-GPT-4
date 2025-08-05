#!/usr/bin/env python3
"""
RAGBot - Industrial Support Ticket Assistant
Main runner script for the complete system.
"""

import os
import sys
import subprocess
import time
import requests
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_dependencies():
    """Check if all required dependencies are installed."""
    try:
        import fastapi
        import langchain
        import chromadb
        import openai
        import streamlit
        import uvicorn
        logger.info("✅ All dependencies are installed")
        return True
    except ImportError as e:
        logger.error(f"❌ Missing dependency: {e}")
        logger.info("Please run: pip install -r requirements.txt")
        return False

def check_openai_key():
    """Check if OpenAI API key is configured."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.warning("⚠️  OPENAI_API_KEY not found in environment variables")
        logger.info("Please set your OpenAI API key:")
        logger.info("export OPENAI_API_KEY=your_api_key_here")
        logger.info("Or create a .env file with: OPENAI_API_KEY=your_api_key_here")
        return False
    else:
        logger.info("✅ OpenAI API key is configured")
        return True

def start_api_server():
    """Start the FastAPI server."""
    try:
        logger.info("🚀 Starting RAGBot API server...")
        
        # Start the API server in a subprocess
        api_process = subprocess.Popen([
            sys.executable, "api.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait a moment for the server to start
        time.sleep(3)
        
        # Check if server is running
        try:
            response = requests.get("http://localhost:8000/health", timeout=5)
            if response.status_code == 200:
                logger.info("✅ API server is running on http://localhost:8000")
                logger.info("📚 API Documentation: http://localhost:8000/docs")
                return api_process
            else:
                logger.error("❌ API server failed to start properly")
                return None
        except requests.exceptions.RequestException:
            logger.error("❌ API server is not responding")
            return None
            
    except Exception as e:
        logger.error(f"❌ Failed to start API server: {e}")
        return None

def start_streamlit_app():
    """Start the Streamlit web interface."""
    try:
        logger.info("🌐 Starting Streamlit web interface...")
        
        # Start Streamlit in a subprocess
        streamlit_process = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", "streamlit_app.py",
            "--server.port", "8501",
            "--server.address", "localhost"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait a moment for Streamlit to start
        time.sleep(5)
        
        logger.info("✅ Streamlit interface is running on http://localhost:8501")
        return streamlit_process
        
    except Exception as e:
        logger.error(f"❌ Failed to start Streamlit: {e}")
        return None

def create_sample_data():
    """Create sample industrial support data for testing."""
    try:
        logger.info("📝 Creating sample industrial support data...")
        
        # Import and create sample data
        from document_processor import DocumentProcessor
        from vector_store import VectorStore
        
        processor = DocumentProcessor()
        vector_store = VectorStore()
        
        # Create sample documents
        sample_docs = processor.create_sample_data()
        
        # Add to vector store
        vector_store.add_documents(sample_docs)
        
        logger.info(f"✅ Created {len(sample_docs)} sample documents")
        return True
        
    except Exception as e:
        logger.error(f"❌ Failed to create sample data: {e}")
        return False

def main():
    """Main function to run the complete RAGBot system."""
    print("=" * 60)
    print("🏭 RAGBot - Industrial Support Ticket Assistant")
    print("=" * 60)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check OpenAI key
    if not check_openai_key():
        logger.warning("⚠️  Continuing without OpenAI key - some features may not work")
    
    # Create sample data if needed
    create_sample_data()
    
    # Start API server
    api_process = start_api_server()
    if not api_process:
        logger.error("❌ Failed to start API server. Exiting.")
        sys.exit(1)
    
    # Start Streamlit interface
    streamlit_process = start_streamlit_app()
    if not streamlit_process:
        logger.error("❌ Failed to start Streamlit interface. Exiting.")
        api_process.terminate()
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("🎉 RAGBot is now running!")
    print("=" * 60)
    print("📚 API Documentation: http://localhost:8000/docs")
    print("🌐 Web Interface: http://localhost:8501")
    print("🔍 Health Check: http://localhost:8000/health")
    print("\n💡 Try asking questions like:")
    print("   • 'How to troubleshoot pump vibration issues?'")
    print("   • 'What are the maintenance procedures for conveyor belts?'")
    print("   • 'How often should compressor oil be changed?'")
    print("\n🛑 Press Ctrl+C to stop the servers")
    print("=" * 60)
    
    try:
        # Keep the processes running
        while True:
            time.sleep(1)
            
            # Check if processes are still running
            if api_process.poll() is not None:
                logger.error("❌ API server has stopped")
                break
                
            if streamlit_process.poll() is not None:
                logger.error("❌ Streamlit interface has stopped")
                break
                
    except KeyboardInterrupt:
        logger.info("\n🛑 Shutting down RAGBot...")
        
        # Terminate processes
        if api_process:
            api_process.terminate()
            logger.info("✅ API server stopped")
            
        if streamlit_process:
            streamlit_process.terminate()
            logger.info("✅ Streamlit interface stopped")
            
        logger.info("👋 RAGBot shutdown complete")

if __name__ == "__main__":
    main() 