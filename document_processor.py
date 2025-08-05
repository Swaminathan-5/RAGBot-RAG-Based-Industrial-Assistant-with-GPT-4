import os
import logging
from typing import List, Dict, Any
from pathlib import Path
import pandas as pd
import json

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    TextLoader, 
    CSVLoader, 
    JSONLoader,
    UnstructuredFileLoader
)
from langchain.schema import Document

from config import Config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DocumentProcessor:
    """Handles document loading, preprocessing, and chunking for industrial support documents."""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=Config.CHUNK_SIZE,
            chunk_overlap=Config.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
    def load_document(self, file_path: str) -> List[Document]:
        """Load a document based on its file type."""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
            
        if file_path.suffix not in Config.SUPPORTED_FORMATS:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
            
        try:
            if file_path.suffix == '.txt':
                loader = TextLoader(str(file_path), encoding='utf-8')
            elif file_path.suffix == '.csv':
                loader = CSVLoader(str(file_path))
            elif file_path.suffix == '.json':
                loader = JSONLoader(str(file_path), jq_schema='.[]')
            elif file_path.suffix == '.log':
                loader = TextLoader(str(file_path), encoding='utf-8')
            else:
                loader = UnstructuredFileLoader(str(file_path))
                
            documents = loader.load()
            logger.info(f"Loaded {len(documents)} documents from {file_path}")
            return documents
            
        except Exception as e:
            logger.error(f"Error loading document {file_path}: {e}")
            raise
    
    def preprocess_documents(self, documents: List[Document]) -> List[Document]:
        """Preprocess documents for industrial support context."""
        processed_docs = []
        
        for doc in documents:
            # Clean and enhance metadata
            metadata = doc.metadata.copy()
            
            # Extract document type from filename
            filename = metadata.get('source', 'unknown')
            if 'manual' in filename.lower():
                metadata['doc_type'] = 'manual'
            elif 'log' in filename.lower():
                metadata['doc_type'] = 'log'
            elif 'ticket' in filename.lower():
                metadata['doc_type'] = 'ticket'
            elif 'error' in filename.lower():
                metadata['doc_type'] = 'error'
            else:
                metadata['doc_type'] = 'general'
                
            # Add industrial context keywords
            industrial_keywords = [
                'machine', 'equipment', 'system', 'maintenance', 'repair',
                'fault', 'error', 'alarm', 'sensor', 'actuator', 'controller',
                'pump', 'motor', 'valve', 'conveyor', 'compressor', 'turbine'
            ]
            
            content_lower = doc.page_content.lower()
            found_keywords = [kw for kw in industrial_keywords if kw in content_lower]
            metadata['industrial_keywords'] = found_keywords
            
            # Create new document with enhanced metadata
            processed_doc = Document(
                page_content=doc.page_content,
                metadata=metadata
            )
            processed_docs.append(processed_doc)
            
        logger.info(f"Preprocessed {len(processed_docs)} documents")
        return processed_docs
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """Split documents into chunks for better retrieval."""
        chunks = []
        
        for doc in documents:
            doc_chunks = self.text_splitter.split_documents([doc])
            chunks.extend(doc_chunks)
            
        logger.info(f"Created {len(chunks)} chunks from {len(documents)} documents")
        return chunks
    
    def process_directory(self, directory_path: str) -> List[Document]:
        """Process all supported documents in a directory."""
        directory = Path(directory_path)
        all_documents = []
        
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
            
        for file_path in directory.rglob("*"):
            if file_path.is_file() and file_path.suffix in Config.SUPPORTED_FORMATS:
                try:
                    documents = self.load_document(str(file_path))
                    processed_docs = self.preprocess_documents(documents)
                    chunks = self.chunk_documents(processed_docs)
                    all_documents.extend(chunks)
                    
                except Exception as e:
                    logger.warning(f"Failed to process {file_path}: {e}")
                    continue
                    
        logger.info(f"Processed {len(all_documents)} document chunks from {directory_path}")
        return all_documents
    
    def create_sample_data(self) -> List[Document]:
        """Create sample industrial support data for testing."""
        sample_data = [
            {
                "content": """PUMP FAILURE DIAGNOSIS AND RESOLUTION
                
                Issue: Centrifugal pump P-101 showing high vibration and reduced flow rate.
                
                Symptoms:
                - Vibration levels exceeding 10 mm/s RMS
                - Flow rate reduced by 30%
                - Unusual noise from pump housing
                
                Root Cause Analysis:
                1. Bearing wear due to inadequate lubrication
                2. Impeller imbalance from cavitation damage
                3. Misalignment with motor coupling
                
                Resolution Steps:
                1. Shut down pump and isolate from system
                2. Check bearing condition and replace if necessary
                3. Inspect impeller for damage and balance if required
                4. Realign pump-motor coupling to within 0.05mm
                5. Verify proper lubrication system operation
                6. Test run and monitor vibration levels
                
                Preventive Measures:
                - Implement monthly vibration monitoring
                - Establish quarterly bearing inspection schedule
                - Monitor lubrication system performance
                - Install cavitation protection devices""",
                "metadata": {
                    "source": "pump_maintenance_manual.txt",
                    "doc_type": "manual",
                    "equipment_type": "pump",
                    "industrial_keywords": ["pump", "bearing", "vibration", "maintenance"]
                }
            },
            {
                "content": """CONVEYOR SYSTEM ERROR LOG
                
                Timestamp: 2024-01-15 14:30:22
                Equipment: Conveyor C-205
                Error Code: E-1012
                Severity: HIGH
                
                Error Description: Motor overload protection triggered
                
                Immediate Actions Taken:
                1. Emergency stop activated
                2. System isolated from power
                3. Safety barriers deployed
                4. Maintenance team notified
                
                Investigation Results:
                - Motor current exceeded 120% of rated capacity
                - Belt tension was below specification
                - Accumulated material caused excessive load
                
                Resolution:
                1. Clear accumulated material from conveyor
                2. Adjust belt tension to manufacturer specifications
                3. Check motor cooling system
                4. Verify load distribution across conveyor length
                5. Test run under normal operating conditions
                
                Follow-up Actions:
                - Schedule preventive maintenance
                - Install load monitoring sensors
                - Train operators on proper loading procedures""",
                "metadata": {
                    "source": "conveyor_error_log.txt",
                    "doc_type": "log",
                    "equipment_type": "conveyor",
                    "industrial_keywords": ["conveyor", "motor", "belt", "overload"]
                }
            },
            {
                "content": """COMPRESSOR MAINTENANCE SCHEDULE
                
                Equipment: Air Compressor AC-301
                Model: Atlas Copco GA 75
                Location: Building B, Level 2
                
                Daily Checks:
                - Oil level inspection
                - Air filter condition
                - Temperature monitoring
                - Pressure readings
                
                Weekly Tasks:
                - Drain condensate from air receiver
                - Check belt tension and condition
                - Inspect safety valves
                - Clean air intake filters
                
                Monthly Maintenance:
                - Oil and filter change
                - Cooler cleaning
                - Motor bearing inspection
                - Control system calibration
                
                Quarterly Tasks:
                - Complete system inspection
                - Performance testing
                - Safety system verification
                - Documentation review
                
                Annual Overhaul:
                - Complete disassembly and inspection
                - Replace worn components
                - Performance optimization
                - Safety certification renewal""",
                "metadata": {
                    "source": "compressor_maintenance.txt",
                    "doc_type": "manual",
                    "equipment_type": "compressor",
                    "industrial_keywords": ["compressor", "maintenance", "oil", "filter"]
                }
            }
        ]
        
        documents = []
        for item in sample_data:
            doc = Document(
                page_content=item["content"],
                metadata=item["metadata"]
            )
            documents.append(doc)
            
        return documents 