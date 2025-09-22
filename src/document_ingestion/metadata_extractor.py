import os
import fitz  # PyMuPDF
from PyPDF2 import PdfReader
from datetime import datetime
from typing import Dict, Optional, Any
import logging
import re

class MetadataExtractor:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.metadata = {}
        
    def extract_pdf_metadata_pymupdf(self) -> Dict[str, Any]:
        """Extract metadata using PyMuPDF"""
        try:
            doc = fitz.open(self.file_path)
            metadata = doc.metadata
            doc.close()
            return metadata
        except Exception as e:
            logging.error(f"Error extracting metadata with PyMuPDF: {e}")
            return {}
    
    def extract_pdf_metadata_pypdf2(self) -> Dict[str, Any]:
        """Extract metadata using PyPDF2"""
        try:
            reader = PdfReader(self.file_path)
            if reader.metadata:
                return dict(reader.metadata)
            return {}
        except Exception as e:
            logging.error(f"Error extracting metadata with PyPDF2: {e}")
            return {}

    def extract_file_metadata(self) -> Dict[str, Any]:
        """Extract file system metadata"""
        try:
            stat = os.stat(self.file_path)
            return {
                'file_size': stat.st_size,
                'created_time': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_time': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'file_name': os.path.basename(self.file_path),
                'file_extension': os.path.splitext(self.file_path)[1],
                'file_path': self.file_path
            }
        except Exception as e:
            logging.error(f"Error extracting file metadata: {e}")
            return {}

    def extract_title(self) -> Optional[str]:
        """Extract title from document metadata"""
        # Try from PDF metadata first
        pdf_meta = self.extract_pdf_metadata_pymupdf()
        if not pdf_meta:
            pdf_meta = self.extract_pdf_metadata_pypdf2()
            
        title = pdf_meta.get('/Title') or pdf_meta.get('title')
        if title:
            return str(title).strip()
            
        # Fallback to filename
        filename = os.path.basename(self.file_path)
        title = os.path.splitext(filename)[0]
        # Clean up filename for title
        title = re.sub(r'[_-]', ' ', title)
        title = ' '.join(word.capitalize() for word in title.split())
        return title

    def extract_author(self) -> Optional[str]:
        """Extract author from document metadata"""
        pdf_meta = self.extract_pdf_metadata_pymupdf()
        if not pdf_meta:
            pdf_meta = self.extract_pdf_metadata_pypdf2()
            
        author = pdf_meta.get('/Author') or pdf_meta.get('author')
        return str(author).strip() if author else None

    def extract_subject(self) -> Optional[str]:
        """Extract subject from document metadata"""
        pdf_meta = self.extract_pdf_metadata_pymupdf()
        if not pdf_meta:
            pdf_meta = self.extract_pdf_metadata_pypdf2()
            
        subject = pdf_meta.get('/Subject') or pdf_meta.get('subject')
        return str(subject).strip() if subject else None

    def extract_keywords(self) -> Optional[str]:
        """Extract keywords from document metadata"""
        pdf_meta = self.extract_pdf_metadata_pymupdf()
        if not pdf_meta:
            pdf_meta = self.extract_pdf_metadata_pypdf2()
            
        keywords = pdf_meta.get('/Keywords') or pdf_meta.get('keywords')
        return str(keywords).strip() if keywords else None

    def extract_creation_date(self) -> Optional[str]:
        """Extract creation date from document metadata"""
        pdf_meta = self.extract_pdf_metadata_pymupdf()
        if not pdf_meta:
            pdf_meta = self.extract_pdf_metadata_pypdf2()
            
        creation_date = pdf_meta.get('/CreationDate') or pdf_meta.get('creationDate')
        if creation_date:
            try:
                # Handle PDF date format (D:YYYYMMDDHHmmSSOHH'mm')
                date_str = str(creation_date)
                if date_str.startswith('D:'):
                    date_str = date_str[2:16]  # Extract YYYYMMDDHHMMSS
                    return datetime.strptime(date_str, '%Y%m%d%H%M%S').isoformat()
                return str(creation_date)
            except:
                return str(creation_date)
        
        # Fallback to file creation time
        file_meta = self.extract_file_metadata()
        return file_meta.get('created_time')

    def extract_producer(self) -> Optional[str]:
        """Extract producer information"""
        pdf_meta = self.extract_pdf_metadata_pymupdf()
        if not pdf_meta:
            pdf_meta = self.extract_pdf_metadata_pypdf2()
            
        producer = pdf_meta.get('/Producer') or pdf_meta.get('producer')
        return str(producer).strip() if producer else None

    def extract_creator(self) -> Optional[str]:
        """Extract creator information"""
        pdf_meta = self.extract_pdf_metadata_pymupdf()
        if not pdf_meta:
            pdf_meta = self.extract_pdf_metadata_pypdf2()
            
        creator = pdf_meta.get('/Creator') or pdf_meta.get('creator')
        return str(creator).strip() if creator else None

    def extract_content_metadata(self, text: str) -> Dict[str, Any]:
        """Extract metadata from document content"""
        if not text:
            return {}
            
        # Basic content analysis
        words = text.split()
        sentences = re.split(r'[.!?]+', text)
        paragraphs = text.split('\n\n')
        
        # Extract potential dates from content
        date_patterns = re.findall(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b|\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b', text)
        
        # Extract potential phone numbers
        phone_patterns = re.findall(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', text)
        
        # Extract potential email addresses
        email_patterns = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        
        return {
            'word_count': len(words),
            'sentence_count': len([s for s in sentences if s.strip()]),
            'paragraph_count': len([p for p in paragraphs if p.strip()]),
            'character_count': len(text),
            'dates_found': date_patterns[:5],  # Limit to first 5
            'phones_found': phone_patterns[:5],
            'emails_found': email_patterns[:5],
            'avg_words_per_sentence': len(words) / max(len(sentences), 1),
            'language_detected': 'unknown'  # Could integrate language detection
        }

    def extract_metadata(self, content_text: Optional[str] = None) -> Dict[str, Any]:
        """Extract comprehensive metadata from document"""
        metadata = {}
        
        # File metadata
        metadata.update(self.extract_file_metadata())
        
        # PDF metadata
        pdf_metadata = self.extract_pdf_metadata_pymupdf()
        if not pdf_metadata:
            pdf_metadata = self.extract_pdf_metadata_pypdf2()
        metadata['pdf_metadata'] = pdf_metadata
        
        # Structured metadata
        metadata.update({
            'title': self.extract_title(),
            'author': self.extract_author(),
            'subject': self.extract_subject(),
            'keywords': self.extract_keywords(),
            'creation_date': self.extract_creation_date(),
            'producer': self.extract_producer(),
            'creator': self.extract_creator(),
            'extraction_timestamp': datetime.now().isoformat()
        })
        
        # Content metadata if text is provided
        if content_text:
            metadata['content_analysis'] = self.extract_content_metadata(content_text)
        
        self.metadata = metadata
        return metadata

    def get_metadata_summary(self) -> Dict[str, Any]:
        """Get a summary of key metadata fields"""
        if not self.metadata:
            self.extract_metadata()
            
        return {
            'title': self.metadata.get('title'),
            'author': self.metadata.get('author'),
            'creation_date': self.metadata.get('creation_date'),
            'file_size': self.metadata.get('file_size'),
            'word_count': self.metadata.get('content_analysis', {}).get('word_count'),
            'page_count': self.metadata.get('page_count')
        }