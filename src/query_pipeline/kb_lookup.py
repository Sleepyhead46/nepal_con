import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
from src.embeddings.embedding_model import EmbeddingModel
from src.embeddings.vector_store import VectorStore

class KbLookup:
    def __init__(self, vector_store: VectorStore, embedding_model: EmbeddingModel):
        """
        Initialize knowledge base lookup component
        
        Args:
            vector_store: Vector store instance for similarity search
            embedding_model: Embedding model for query encoding
        """
        self.vector_store = vector_store
        self.embedding_model = embedding_model
        self.query_count = 0
        
    def _preprocess_query(self, query_text: str) -> str:
        """
        Preprocess query text for better matching
        
        Args:
            query_text: Raw query text
            
        Returns:
            Preprocessed query text
        """
        # Basic preprocessing
        query = query_text.strip()
        
        # Remove extra whitespace
        query = ' '.join(query.split())
        
        # Convert to lowercase for consistency
        query = query.lower()
        
        return query

    def _enhance_query(self, query_text: str) -> List[str]:
        """
        Generate multiple query variations for better retrieval
        
        Args:
            query_text: Original query
            
        Returns:
            List of query variations
        """
        queries = [query_text]
        
        # Add question variations
        if not query_text.endswith('?'):
            queries.append(f"{query_text}?")
        
        # Add keyword extraction (simple approach)
        words = query_text.split()
        if len(words) > 3:
            # Create shorter keyword-based query
            keywords = [word for word in words if len(word) > 3][:5]
            if keywords:
                queries.append(' '.join(keywords))
        
        return queries

    def query(self, query_text: str, top_k: int = 5, score_threshold: float = 0.5, 
             filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Query the knowledge base for relevant information
        
        Args:
            query_text: The text to query the knowledge base with
            top_k: Number of top results to return
            score_threshold: Minimum similarity score threshold
            filters: Optional metadata filters
            
        Returns:
            List of relevant documents with metadata
        """
        try:
            self.query_count += 1
            
            # Preprocess query
            processed_query = self._preprocess_query(query_text)
            
            # Generate query embedding
            query_embedding = self.embedding_model.generate_single_embedding(processed_query)
            
            # Search vector store
            search_results = self.vector_store.search_vectors(
                query_vector=query_embedding,
                top_k=top_k,
                score_threshold=score_threshold,
                filter_conditions=self._build_filter_conditions(filters) if filters else None
            )
            
            # Format results
            formatted_results = []
            for vector_id, score, payload in search_results:
                result = {
                    'id': vector_id,
                    'score': score,
                    'text': payload.get('text', ''),
                    'metadata': payload.get('metadata', {}),
                    'source': payload.get('source', ''),
                    'chunk_id': payload.get('chunk_id', ''),
                    'page_number': payload.get('page_number', ''),
                    'relevance_score': score
                }
                formatted_results.append(result)
            
            logging.info(f"Knowledge base query returned {len(formatted_results)} results for: {query_text[:50]}...")
            return formatted_results
            
        except Exception as e:
            logging.error(f"Error querying knowledge base: {e}")
            return []

    def multi_query_search(self, query_text: str, top_k: int = 5, 
                          score_threshold: float = 0.5) -> List[Dict[str, Any]]:
        """
        Perform search using multiple query variations
        
        Args:
            query_text: Original query text
            top_k: Number of results per query variation
            score_threshold: Minimum similarity score
            
        Returns:
            Combined and deduplicated results
        """
        try:
            # Generate query variations
            query_variations = self._enhance_query(query_text)
            
            all_results = []
            seen_ids = set()
            
            for query_variant in query_variations:
                results = self.query(
                    query_variant, 
                    top_k=top_k, 
                    score_threshold=score_threshold
                )
                
                # Add unique results
                for result in results:
                    if result['id'] not in seen_ids:
                        seen_ids.add(result['id'])
                        result['query_variant'] = query_variant
                        all_results.append(result)
            
            # Sort by relevance score
            all_results.sort(key=lambda x: x['relevance_score'], reverse=True)
            
            # Return top results
            return all_results[:top_k]
            
        except Exception as e:
            logging.error(f"Error in multi-query search: {e}")
            return self.query(query_text, top_k, score_threshold)

    def get_related_info(self, topic: str, top_k: int = 10, 
                        context_window: int = 2) -> List[Dict[str, Any]]:
        """
        Retrieve related information from the knowledge base for a specific topic
        
        Args:
            topic: The topic to retrieve related information for
            top_k: Number of related documents to retrieve
            context_window: Number of surrounding chunks to include
            
        Returns:
            Related information from the knowledge base
        """
        try:
            # Get initial results
            results = self.query(topic, top_k=top_k, score_threshold=0.3)
            
            # Expand with context if needed
            if context_window > 0:
                expanded_results = []
                for result in results:
                    expanded_results.append(result)
                    
                    # Try to get surrounding chunks
                    chunk_id = result.get('chunk_id')
                    if chunk_id and isinstance(chunk_id, int):
                        # Get previous and next chunks
                        for offset in range(-context_window, context_window + 1):
                            if offset == 0:
                                continue
                            
                            neighbor_chunk_id = chunk_id + offset
                            neighbor_results = self.vector_store.get_vectors_by_metadata(
                                'chunk_id', neighbor_chunk_id, limit=1
                            )
                            
                            if neighbor_results:
                                neighbor_id, neighbor_payload = neighbor_results[0]
                                expanded_result = {
                                    'id': neighbor_id,
                                    'score': result['score'] * 0.8,  # Reduced score for context
                                    'text': neighbor_payload.get('text', ''),
                                    'metadata': neighbor_payload.get('metadata', {}),
                                    'source': neighbor_payload.get('source', ''),
                                    'chunk_id': neighbor_payload.get('chunk_id', ''),
                                    'page_number': neighbor_payload.get('page_number', ''),
                                    'relevance_score': result['score'] * 0.8,
                                    'context_type': 'surrounding_chunk'
                                }
                                expanded_results.append(expanded_result)
                
                return expanded_results[:top_k]
            
            return results
            
        except Exception as e:
            logging.error(f"Error retrieving related info for topic '{topic}': {e}")
            return []

    def semantic_search(self, query_text: str, document_type: Optional[str] = None,
                       date_range: Optional[Tuple[str, str]] = None,
                       top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Perform semantic search with additional filters
        
        Args:
            query_text: Query text
            document_type: Filter by document type
            date_range: Filter by date range (start_date, end_date)
            top_k: Number of results
            
        Returns:
            Filtered search results
        """
        filters = {}
        
        if document_type:
            filters['document_type'] = document_type
            
        if date_range:
            filters['date_range'] = date_range
        
        return self.query(query_text, top_k=top_k, filters=filters)

    def find_similar_documents(self, document_id: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Find documents similar to a given document
        
        Args:
            document_id: ID of the reference document
            top_k: Number of similar documents to return
            
        Returns:
            List of similar documents
        """
        try:
            # Get the reference document
            vector_data = self.vector_store.query_vector(document_id)
            if not vector_data:
                logging.warning(f"Document {document_id} not found")
                return []
            
            reference_vector, reference_payload = vector_data
            
            # Search for similar vectors
            search_results = self.vector_store.search_vectors(
                query_vector=reference_vector,
                top_k=top_k + 1,  # +1 to exclude the reference document itself
                score_threshold=0.3
            )
            
            # Filter out the reference document and format results
            similar_docs = []
            for vector_id, score, payload in search_results:
                if vector_id != document_id:  # Exclude reference document
                    result = {
                        'id': vector_id,
                        'score': score,
                        'text': payload.get('text', ''),
                        'metadata': payload.get('metadata', {}),
                        'source': payload.get('source', ''),
                        'similarity_score': score
                    }
                    similar_docs.append(result)
            
            return similar_docs[:top_k]
            
        except Exception as e:
            logging.error(f"Error finding similar documents: {e}")
            return []

    def _build_filter_conditions(self, filters: Dict) -> Any:
        """
        Build filter conditions for vector store search
        
        Args:
            filters: Filter dictionary
            
        Returns:
            Filter conditions object
        """
        # This would need to be implemented based on the specific vector store
        # For now, return None
        return None

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get knowledge base lookup statistics
        
        Returns:
            Statistics dictionary
        """
        collection_info = self.vector_store.get_collection_info()
        
        return {
            'total_queries': self.query_count,
            'collection_info': collection_info,
            'embedding_model': self.embedding_model.get_model_info()
        }