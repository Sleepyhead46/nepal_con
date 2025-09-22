import re
from typing import List, Dict, Optional
import logging

class TextChunker:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200, min_chunk_size: int = 100):
        """
        Initialize text chunker with configurable parameters
        
        Args:
            chunk_size: Maximum size of each chunk in tokens/characters
            chunk_overlap: Number of characters to overlap between chunks
            min_chunk_size: Minimum size for a chunk to be considered valid
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)]', '', text)
        return text.strip()

    def split_by_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]

    def split_by_paragraphs(self, text: str) -> List[str]:
        """Split text by paragraphs"""
        paragraphs = text.split('\n\n')
        return [p.strip() for p in paragraphs if p.strip()]

    def chunk_by_tokens(self, text: str) -> List[str]:
        """
        Split text into chunks based on token/word count
        """
        words = text.split()
        chunks = []
        current_chunk = []
        current_length = 0

        for word in words:
            word_length = len(word) + 1  # +1 for space
            
            if current_length + word_length <= self.chunk_size:
                current_chunk.append(word)
                current_length += word_length
            else:
                if current_chunk:
                    chunk_text = ' '.join(current_chunk)
                    if len(chunk_text) >= self.min_chunk_size:
                        chunks.append(chunk_text)
                
                # Start new chunk with overlap
                overlap_words = current_chunk[-self.chunk_overlap//10:] if current_chunk else []
                current_chunk = overlap_words + [word]
                current_length = sum(len(w) + 1 for w in current_chunk)

        # Add final chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            if len(chunk_text) >= self.min_chunk_size:
                chunks.append(chunk_text)

        return chunks

    def chunk_by_semantic_units(self, text: str) -> List[str]:
        """
        Split text by semantic units (paragraphs, then sentences if needed)
        """
        chunks = []
        paragraphs = self.split_by_paragraphs(text)
        
        for paragraph in paragraphs:
            if len(paragraph) <= self.chunk_size:
                if len(paragraph) >= self.min_chunk_size:
                    chunks.append(paragraph)
            else:
                # Split large paragraphs by sentences
                sentences = self.split_by_sentences(paragraph)
                current_chunk = ""
                
                for sentence in sentences:
                    if len(current_chunk + " " + sentence) <= self.chunk_size:
                        current_chunk += " " + sentence if current_chunk else sentence
                    else:
                        if current_chunk and len(current_chunk) >= self.min_chunk_size:
                            chunks.append(current_chunk.strip())
                        current_chunk = sentence
                
                if current_chunk and len(current_chunk) >= self.min_chunk_size:
                    chunks.append(current_chunk.strip())
        
        return chunks

    def chunk_text(self, text: str, method: str = "semantic") -> List[str]:
        """
        Main method to chunk text using specified method
        
        Args:
            text: Input text to chunk
            method: Chunking method ("semantic", "tokens", "sentences")
        """
        if not text or len(text) < self.min_chunk_size:
            return []
            
        cleaned_text = self.clean_text(text)
        
        if method == "semantic":
            return self.chunk_by_semantic_units(cleaned_text)
        elif method == "tokens":
            return self.chunk_by_tokens(cleaned_text)
        elif method == "sentences":
            sentences = self.split_by_sentences(cleaned_text)
            return [s for s in sentences if len(s) >= self.min_chunk_size]
        else:
            raise ValueError(f"Unknown chunking method: {method}")

    def process_document(self, document_text: str, method: str = "semantic") -> List[Dict]:
        """
        Process document text and return structured chunks with metadata
        
        Args:
            document_text: Input document text
            method: Chunking method to use
            
        Returns:
            List of chunk dictionaries with text and metadata
        """
        chunks = self.chunk_text(document_text, method)
        
        processed_chunks = []
        for i, chunk in enumerate(chunks):
            chunk_data = {
                'chunk_id': i,
                'text': chunk,
                'char_count': len(chunk),
                'word_count': len(chunk.split()),
                'method': method,
                'chunk_size_config': self.chunk_size,
                'overlap_config': self.chunk_overlap
            }
            processed_chunks.append(chunk_data)
        
        return processed_chunks

    def get_chunk_statistics(self, chunks: List[str]) -> Dict:
        """Get statistics about the chunks"""
        if not chunks:
            return {}
            
        char_counts = [len(chunk) for chunk in chunks]
        word_counts = [len(chunk.split()) for chunk in chunks]
        
        return {
            'total_chunks': len(chunks),
            'avg_char_count': sum(char_counts) / len(char_counts),
            'avg_word_count': sum(word_counts) / len(word_counts),
            'min_char_count': min(char_counts),
            'max_char_count': max(char_counts),
            'total_characters': sum(char_counts),
            'total_words': sum(word_counts)
        }