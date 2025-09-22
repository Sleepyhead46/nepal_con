import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from qdrant_client.http import models
from typing import List, Dict, Optional, Any, Tuple
import uuid
import logging
import json
from datetime import datetime

class VectorStore:
    def __init__(self, host: str = "localhost", port: int = 6333, collection_name: str = "documents"):
        """
        Initialize Qdrant vector store
        
        Args:
            host: Qdrant server host
            port: Qdrant server port  
            collection_name: Name of the collection to store vectors
        """
        self.host = host
        self.port = port
        self.collection_name = collection_name
        self.client = None
        self.embedding_dimension = None
        self._connect()

    def _connect(self):
        """Connect to Qdrant server"""
        try:
            self.client = QdrantClient(host=self.host, port=self.port)
            logging.info(f"Connected to Qdrant at {self.host}:{self.port}")
        except Exception as e:
            logging.warning(f"Failed to connect to Qdrant at {self.host}:{self.port}: {e}")
            # Fallback to in-memory storage
            try:
                self.client = QdrantClient(":memory:")
                logging.info("Using in-memory Qdrant client as fallback")
            except Exception as fallback_error:
                logging.error(f"Failed to create in-memory client: {fallback_error}")
                raise

    def create_collection(self, embedding_dimension: int, distance_metric: Distance = Distance.COSINE):
        """
        Create a new collection in Qdrant
        
        Args:
            embedding_dimension: Dimension of embedding vectors
            distance_metric: Distance metric for similarity search
        """
        try:
            self.embedding_dimension = embedding_dimension
            
            # Check if collection already exists
            collections = self.client.get_collections().collections
            existing_collections = [col.name for col in collections]
            
            if self.collection_name not in existing_collections:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=embedding_dimension,
                        distance=distance_metric
                    )
                )
                logging.info(f"Created collection '{self.collection_name}' with dimension {embedding_dimension}")
            else:
                logging.info(f"Collection '{self.collection_name}' already exists")
                
        except Exception as e:
            logging.error(f"Error creating collection: {e}")
            # Try to reconnect with in-memory client
            try:
                self.client = QdrantClient(":memory:")
                logging.info("Switched to in-memory Qdrant client")
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=embedding_dimension,
                        distance=distance_metric
                    )
                )
                logging.info(f"Created in-memory collection '{self.collection_name}' with dimension {embedding_dimension}")
            except Exception as fallback_error:
                logging.error(f"Failed to create in-memory collection: {fallback_error}")
                raise

    def add_vectors(self, vectors: np.ndarray, payloads: List[Dict], ids: Optional[List[str]] = None) -> List[str]:
        """
        Add vectors to the store with metadata
        
        Args:
            vectors: Array of embedding vectors
            payloads: List of metadata dictionaries for each vector
            ids: Optional list of IDs for each vector
            
        Returns:
            List of assigned IDs
        """
        try:
            if ids is None:
                ids = [str(uuid.uuid4()) for _ in range(len(vectors))]
            
            points = []
            for i, (vector, payload, point_id) in enumerate(zip(vectors, payloads, ids)):
                # Add timestamp to payload
                payload['indexed_at'] = datetime.now().isoformat()
                payload['vector_id'] = point_id
                
                point = PointStruct(
                    id=point_id,
                    vector=vector.tolist(),
                    payload=payload
                )
                points.append(point)
            
            # Upsert points in batches
            batch_size = 100
            for i in range(0, len(points), batch_size):
                batch = points[i:i + batch_size]
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch
                )
            
            logging.info(f"Added {len(vectors)} vectors to collection '{self.collection_name}'")
            return ids
            
        except Exception as e:
            logging.error(f"Error adding vectors: {e}")
            raise

    def add_vector(self, vector: np.ndarray, payload: Dict, vector_id: Optional[str] = None) -> str:
        """
        Add a single vector to the store
        
        Args:
            vector: Embedding vector
            payload: Metadata dictionary
            vector_id: Optional ID for the vector
            
        Returns:
            Assigned ID
        """
        if vector_id is None:
            vector_id = str(uuid.uuid4())
            
        ids = self.add_vectors([vector], [payload], [vector_id])
        return ids[0]

    def search_vectors(self, query_vector: np.ndarray, top_k: int = 5, 
                      score_threshold: float = 0.0, filter_conditions: Optional[Filter] = None) -> List[Tuple[str, float, Dict]]:
        """
        Search for similar vectors
        
        Args:
            query_vector: Query embedding vector
            top_k: Number of top results to return
            score_threshold: Minimum similarity score threshold
            filter_conditions: Optional filter conditions
            
        Returns:
            List of (id, score, payload) tuples
        """
        try:
            search_result = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector.tolist(),
                limit=top_k,
                score_threshold=score_threshold,
                query_filter=filter_conditions
            )
            
            results = []
            for point in search_result:
                results.append((
                    str(point.id),
                    point.score,
                    point.payload
                ))
            
            return results
            
        except Exception as e:
            logging.error(f"Error searching vectors: {e}")
            return []

    def query_vector(self, vector_id: str) -> Optional[Tuple[np.ndarray, Dict]]:
        """
        Query a specific vector by ID
        
        Args:
            vector_id: ID of the vector to retrieve
            
        Returns:
            (vector, payload) tuple or None if not found
        """
        try:
            points = self.client.retrieve(
                collection_name=self.collection_name,
                ids=[vector_id],
                with_vectors=True,
                with_payload=True
            )
            
            if points:
                point = points[0]
                vector = np.array(point.vector)
                return vector, point.payload
            return None
            
        except Exception as e:
            logging.error(f"Error querying vector {vector_id}: {e}")
            return None

    def delete_vectors(self, vector_ids: List[str]) -> bool:
        """
        Delete vectors by IDs
        
        Args:
            vector_ids: List of vector IDs to delete
            
        Returns:
            Success status
        """
        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.PointIdsList(
                    points=vector_ids
                )
            )
            logging.info(f"Deleted {len(vector_ids)} vectors")
            return True
            
        except Exception as e:
            logging.error(f"Error deleting vectors: {e}")
            return False

    def get_collection_info(self) -> Dict:
        """Get information about the collection"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                'collection_name': self.collection_name,
                'vectors_count': info.vectors_count,
                'indexed_vectors_count': info.indexed_vectors_count,
                'points_count': info.points_count,
                'segments_count': info.segments_count,
                'config': {
                    'distance': info.config.params.vectors.distance,
                    'size': info.config.params.vectors.size
                }
            }
        except Exception as e:
            logging.error(f"Error getting collection info: {e}")
            return {}

    def filter_search(self, query_vector: np.ndarray, filters: Dict[str, Any], 
                     top_k: int = 5) -> List[Tuple[str, float, Dict]]:
        """
        Search with metadata filters
        
        Args:
            query_vector: Query embedding vector
            filters: Dictionary of filter conditions
            top_k: Number of results to return
            
        Returns:
            List of (id, score, payload) tuples
        """
        # Build filter conditions
        filter_conditions = None
        if filters:
            conditions = []
            for key, value in filters.items():
                condition = FieldCondition(
                    key=key,
                    match=MatchValue(value=value)
                )
                conditions.append(condition)
            
            if conditions:
                filter_conditions = Filter(must=conditions)
        
        return self.search_vectors(query_vector, top_k, filter_conditions=filter_conditions)

    def get_vectors_by_metadata(self, metadata_key: str, metadata_value: Any, 
                               limit: int = 100) -> List[Tuple[str, Dict]]:
        """
        Get vectors by metadata criteria
        
        Args:
            metadata_key: Metadata field name
            metadata_value: Metadata field value
            limit: Maximum number of results
            
        Returns:
            List of (id, payload) tuples
        """
        try:
            # Use scroll to get points with specific metadata
            filter_condition = Filter(
                must=[
                    FieldCondition(
                        key=metadata_key,
                        match=MatchValue(value=metadata_value)
                    )
                ]
            )
            
            points, _ = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=filter_condition,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )
            
            return [(str(point.id), point.payload) for point in points]
            
        except Exception as e:
            logging.error(f"Error getting vectors by metadata: {e}")
            return []

    def all_vectors(self, limit: int = 1000) -> List[Tuple[str, np.ndarray, Dict]]:
        """
        Get all vectors in the collection
        
        Args:
            limit: Maximum number of vectors to return
            
        Returns:
            List of (id, vector, payload) tuples
        """
        try:
            points, _ = self.client.scroll(
                collection_name=self.collection_name,
                limit=limit,
                with_payload=True,
                with_vectors=True
            )
            
            results = []
            for point in points:
                vector = np.array(point.vector)
                results.append((str(point.id), vector, point.payload))
            
            return results
            
        except Exception as e:
            logging.error(f"Error getting all vectors: {e}")
            return []

    def clear_collection(self) -> bool:
        """Clear all vectors from the collection"""
        try:
            self.client.delete_collection(self.collection_name)
            # Recreate collection if we know the dimension
            if self.embedding_dimension:
                self.create_collection(self.embedding_dimension)
            logging.info(f"Cleared collection '{self.collection_name}'")
            return True
        except Exception as e:
            logging.error(f"Error clearing collection: {e}")
            return False