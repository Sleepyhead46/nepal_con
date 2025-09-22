import fitz  # PyMuPDF
from PyPDF2 import PdfReader
import os
from typing import List, Dict, Optional
import logging

class PdfProcessor:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.text = ""
        self.pages = []
        self.metadata = {}
        
    def extract_text_pypdf2(self) -> Optional[str]:
        """Extract text using PyPDF2 (fallback method)"""
        try:
            reader = PdfReader(self.file_path)
            text = ""
            for page_num, page in enumerate(reader.pages):
                page_text = page.extract_text()
                text += f"\n--- Page {page_num + 1} ---\n"
                text += page_text + "\n"
            return text
        except Exception as e:
            logging.error(f"Error extracting text with PyPDF2 from {self.file_path}: {e}")
            return None
    
    def extract_text_pymupdf(self) -> Optional[str]:
        """Extract text using PyMuPDF (primary method)"""
        try:
            doc = fitz.open(self.file_path)
            text = ""
            pages_data = []
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                page_text = page.get_text()
                
                # Store page data
                page_data = {
                    'page_number': page_num + 1,
                    'text': page_text,
                    'char_count': len(page_text),
                    'word_count': len(page_text.split())
                }
                pages_data.append(page_data)
                
                text += f"\n--- Page {page_num + 1} ---\n"
                text += page_text + "\n"
            
            self.pages = pages_data
            doc.close()
            return text
        except Exception as e:
            logging.error(f"Error extracting text with PyMuPDF from {self.file_path}: {e}")
            return None

    def extract_text(self) -> Optional[str]:
        """Extract text from PDF using best available method"""
        if not os.path.exists(self.file_path):
            logging.error(f"File not found: {self.file_path}")
            return None
            
        # Try PyMuPDF first, fallback to PyPDF2
        text = self.extract_text_pymupdf()
        if text is None:
            text = self.extract_text_pypdf2()
            
        self.text = text if text else ""
        return self.text

    def get_text(self) -> str:
        """Get extracted text"""
        return self.text

    def get_pages(self) -> List[Dict]:
        """Get page-wise data"""
        return self.pages

    def normalize_text(self) -> str:
        """Normalize extracted text"""
        if not self.text:
            return ""
            
        # Basic text normalization
        normalized = self.text
        # Remove excessive whitespace
        normalized = ' '.join(normalized.split())
        # Remove page separators for continuous text
        normalized = normalized.replace('--- Page', '\n--- Page')
        
        return normalized

    def process_pdf(self) -> Dict:
        """Process PDF and return structured data"""
        text = self.extract_text()
        if not text:
            return {'error': 'Failed to extract text from PDF'}
            
        normalized_text = self.normalize_text()
        
        result = {
            'file_path': self.file_path,
            'raw_text': text,
            'normalized_text': normalized_text,
            'pages': self.pages,
            'total_pages': len(self.pages),
            'total_chars': len(text),
            'total_words': len(text.split()),
            'metadata': self.metadata
        }
        
        return result