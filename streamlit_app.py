import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import time

# Page configuration
st.set_page_config(
    page_title="RAGBot - Industrial Support Assistant",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .confidence-high { color: #28a745; }
    .confidence-medium { color: #ffc107; }
    .confidence-low { color: #dc3545; }
    .source-card {
        background-color: #f8f9fa;
        padding: 0.5rem;
        border-radius: 0.25rem;
        margin: 0.5rem 0;
        border-left: 3px solid #6c757d;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'api_base_url' not in st.session_state:
    st.session_state.api_base_url = "http://localhost:8000"

def check_api_health():
    """Check if the API is running."""
    try:
        response = requests.get(f"{st.session_state.api_base_url}/health", timeout=5)
        return response.status_code == 200
    except:
        return False

def query_knowledge_base(query, equipment_type=None, doc_type=None, keywords=None, k=5):
    """Query the knowledge base via API."""
    try:
        payload = {
            "query": query,
            "k": k,
            "include_sources": True
        }
        
        if equipment_type:
            payload["equipment_type"] = equipment_type
        if doc_type:
            payload["doc_type"] = doc_type
        if keywords:
            payload["keywords"] = keywords
            
        response = requests.post(
            f"{st.session_state.api_base_url}/query",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"API Error: {response.status_code}"}
            
    except Exception as e:
        return {"error": f"Connection Error: {str(e)}"}

def get_knowledge_base_stats():
    """Get knowledge base statistics."""
    try:
        response = requests.get(f"{st.session_state.api_base_url}/stats", timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except:
        return None

def get_equipment_types():
    """Get available equipment types."""
    try:
        response = requests.get(f"{st.session_state.api_base_url}/equipment-types", timeout=10)
        if response.status_code == 200:
            return response.json()["equipment_types"]
        else:
            return []
    except:
        return []

def get_document_types():
    """Get available document types."""
    try:
        response = requests.get(f"{st.session_state.api_base_url}/document-types", timeout=10)
        if response.status_code == 200:
            return response.json()["document_types"]
        else:
            return []
    except:
        return []

# Main application
def main():
    # Header
    st.markdown('<h1 class="main-header">🏭 RAGBot - Industrial Support Assistant</h1>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # API URL configuration
        api_url = st.text_input(
            "API Base URL",
            value=st.session_state.api_base_url,
            help="URL of the RAGBot API server"
        )
        
        if api_url != st.session_state.api_base_url:
            st.session_state.api_base_url = api_url
            st.rerun()
        
        # Health check
        if check_api_health():
            st.success("✅ API Connected")
        else:
            st.error("❌ API Not Available")
            st.info("Please ensure the API server is running on the specified URL")
            return
        
        # Knowledge base stats
        stats = get_knowledge_base_stats()
        if stats:
            st.subheader("📊 Knowledge Base Stats")
            st.metric("Total Documents", stats.get("total_documents", 0))
            
            # Document types chart
            doc_types = stats.get("document_types", {})
            if doc_types:
                st.write("**Document Types:**")
                for doc_type, count in doc_types.items():
                    st.write(f"• {doc_type}: {count}")
            
            # Equipment types chart
            equipment_types = stats.get("equipment_types", {})
            if equipment_types:
                st.write("**Equipment Types:**")
                for equipment, count in equipment_types.items():
                    st.write(f"• {equipment}: {count}")
        
        # Filters
        st.subheader("🔍 Search Filters")
        
        equipment_types = get_equipment_types()
        selected_equipment = st.selectbox(
            "Equipment Type",
            ["All"] + equipment_types,
            help="Filter by specific equipment type"
        )
        
        document_types = get_document_types()
        selected_doc_type = st.selectbox(
            "Document Type",
            ["All"] + document_types,
            help="Filter by document type"
        )
        
        # Keywords filter
        keywords_input = st.text_input(
            "Keywords (comma-separated)",
            help="Filter by industrial keywords"
        )
        keywords = [kw.strip() for kw in keywords_input.split(",")] if keywords_input else None
        
        # Number of results
        k_results = st.slider("Number of Results", 1, 10, 5)
        
        st.subheader("💡 Quick Actions")
        if st.button("📊 View Analytics"):
            st.session_state.show_analytics = True
        
        if st.button("🗑️ Clear Chat"):
            st.session_state.chat_history = []
            st.rerun()
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("🤖 Industrial Support Assistant")
        
        # Query input
        query = st.text_area(
            "Describe your industrial support issue or question:",
            height=100,
            placeholder="e.g., How do I troubleshoot a pump that's showing high vibration levels?"
        )
        
        col1_1, col1_2 = st.columns(2)
        with col1_1:
            if st.button("🔍 Search Knowledge Base", type="primary"):
                if query.strip():
                    with st.spinner("Searching knowledge base..."):
                        # Prepare filters
                        equipment_filter = selected_equipment if selected_equipment != "All" else None
                        doc_filter = selected_doc_type if selected_doc_type != "All" else None
                        
                        # Query the knowledge base
                        result = query_knowledge_base(
                            query, 
                            equipment_filter, 
                            doc_filter, 
                            keywords, 
                            k_results
                        )
                        
                        if "error" not in result:
                            # Add to chat history
                            st.session_state.chat_history.append({
                                "timestamp": datetime.now(),
                                "query": query,
                                "response": result
                            })
                            
                            st.rerun()
                        else:
                            st.error(result["error"])
                else:
                    st.warning("Please enter a query")
        
        with col1_2:
            if st.button("📋 Sample Queries"):
                sample_queries = [
                    "How to troubleshoot pump vibration issues?",
                    "What are the maintenance procedures for conveyor belts?",
                    "How often should compressor oil be changed?",
                    "What causes motor overload protection to trigger?",
                    "How to adjust valve settings for optimal performance?"
                ]
                st.session_state.sample_queries = sample_queries
                st.rerun()
        
        # Display sample queries
        if 'sample_queries' in st.session_state:
            st.subheader("📋 Sample Queries")
            for i, sample_query in enumerate(st.session_state.sample_queries):
                if st.button(f"Query {i+1}: {sample_query[:50]}...", key=f"sample_{i}"):
                    st.session_state.query_input = sample_query
                    st.rerun()
        
        # Chat history
        if st.session_state.chat_history:
            st.subheader("💬 Chat History")
            
            for i, chat_item in enumerate(reversed(st.session_state.chat_history)):
                with st.expander(f"Query {len(st.session_state.chat_history) - i}: {chat_item['query'][:50]}...", expanded=i==0):
                    # Query
                    st.write("**Your Question:**")
                    st.write(chat_item['query'])
                    
                    # Response
                    response = chat_item['response']
                    
                    if "error" not in response:
                        # Answer
                        st.write("**AI Response:**")
                        st.write(response.get("answer", "No answer provided"))
                        
                        # Confidence score
                        confidence = response.get("confidence", 0)
                        confidence_class = "confidence-high" if confidence > 0.7 else "confidence-medium" if confidence > 0.4 else "confidence-low"
                        st.markdown(f"<p class='{confidence_class}'><strong>Confidence:</strong> {confidence:.2%}</p>", unsafe_allow_html=True)
                        
                        # Metrics
                        col_metrics = st.columns(3)
                        with col_metrics[0]:
                            st.metric("Documents Retrieved", response.get("documents_retrieved", 0))
                        with col_metrics[1]:
                            st.metric("Tokens Used", response.get("tokens_used", 0))
                        with col_metrics[2]:
                            st.metric("Cost", f"${response.get('cost', 0):.4f}")
                        
                        # Intent analysis
                        intent = response.get("intent_analysis", {})
                        if intent:
                            st.write("**Query Analysis:**")
                            st.write(f"• Type: {intent.get('query_type', 'Unknown')}")
                            st.write(f"• Equipment: {', '.join(intent.get('equipment_mentioned', []))}")
                            st.write(f"• Urgency: {intent.get('urgency_level', 'Normal')}")
                        
                        # Sources
                        sources = response.get("sources", [])
                        if sources:
                            st.write("**Sources:**")
                            for source in sources:
                                with st.container():
                                    st.markdown(f"""
                                    <div class="source-card">
                                        <strong>{source.get('source', 'Unknown')}</strong><br>
                                        Type: {source.get('doc_type', 'Unknown')} | 
                                        Equipment: {source.get('equipment_type', 'General')}<br>
                                        Keywords: {', '.join(source.get('keywords', []))}
                                    </div>
                                    """, unsafe_allow_html=True)
                        
                        # Suggested queries
                        suggestions = response.get("suggested_queries", [])
                        if suggestions:
                            st.write("**Suggested Follow-up Questions:**")
                            for suggestion in suggestions:
                                if st.button(f"💡 {suggestion}", key=f"suggest_{i}_{suggestions.index(suggestion)}"):
                                    st.session_state.query_input = suggestion
                                    st.rerun()
                    else:
                        st.error(f"Error: {response['error']}")
    
    with col2:
        st.subheader("📈 Quick Analytics")
        
        if stats:
            # Document types pie chart
            doc_types = stats.get("document_types", {})
            if doc_types:
                fig_doc = px.pie(
                    values=list(doc_types.values()),
                    names=list(doc_types.keys()),
                    title="Document Types Distribution"
                )
                st.plotly_chart(fig_doc, use_container_width=True)
            
            # Equipment types bar chart
            equipment_types = stats.get("equipment_types", {})
            if equipment_types:
                fig_equip = px.bar(
                    x=list(equipment_types.keys()),
                    y=list(equipment_types.values()),
                    title="Equipment Types Distribution"
                )
                st.plotly_chart(fig_equip, use_container_width=True)
        
        # Performance metrics
        if st.session_state.chat_history:
            st.subheader("📊 Performance Metrics")
            
            total_queries = len(st.session_state.chat_history)
            avg_confidence = sum(item['response'].get('confidence', 0) for item in st.session_state.chat_history) / total_queries
            total_tokens = sum(item['response'].get('tokens_used', 0) for item in st.session_state.chat_history)
            total_cost = sum(item['response'].get('cost', 0) for item in st.session_state.chat_history)
            
            st.metric("Total Queries", total_queries)
            st.metric("Avg Confidence", f"{avg_confidence:.1%}")
            st.metric("Total Tokens", total_tokens)
            st.metric("Total Cost", f"${total_cost:.4f}")

if __name__ == "__main__":
    main() 