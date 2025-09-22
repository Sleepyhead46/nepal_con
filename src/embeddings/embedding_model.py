import numpy as np
from sentence_transformers import SentenceTransformer
from typing import List, Union, Optional
import logging
import pickle
import json
import os

class EmbeddingModel:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", device: str = "cpu"):
        """
        Initialize embedding model
        
        Args:
            model_name: HuggingFace model name for sentence transformers
            device: Device to run model on (cpu/cuda)
        """
        self.model_name = model_name
        self.device = device
        self.model = None
        self.embedding_dimension = None
        self._load_model()

    def _load_model(self):
        """Load the sentence transformer model"""
        try:
            self.model = SentenceTransformer(self.model_name, device=self.device)
            # Get embedding dimension
            sample_embedding = self.model.encode(["sample text"])
            self.embedding_dimension = sample_embedding.shape[1]
            logging.info(f"Loaded embedding model {self.model_name} with dimension {self.embedding_dimension}")
        except Exception as e:
            logging.error(f"Error loading embedding model: {e}")
            raise

    def generate_embeddings(self, texts: Union[str, List[str]], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for text(s)
        
        Args:
            texts: Single text string or list of texts
            batch_size: Batch size for processing multiple texts
            
        Returns:
            numpy array of embeddings
        """
        if not self.model:
            raise ValueError("Model not loaded")
            
        if isinstance(texts, str):
            texts = [texts]
            
        try:
            # Generate embeddings in batches
            embeddings = self.model.encode(
                texts, 
                batch_size=batch_size,
                show_progress_bar=len(texts) > 10,
                convert_to_numpy=True,
                normalize_embeddings=True  # L2 normalize for better similarity
            )
            
            return embeddings
        except Exception as e:
            logging.error(f"Error generating embeddings: {e}")
            raise

    def generate_single_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for a single text"""
        embeddings = self.generate_embeddings([text])
        return embeddings[0]

    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Compute cosine similarity between two embeddings"""
        # Normalize embeddings
        embedding1 = embedding1 / np.linalg.norm(embedding1)
        embedding2 = embedding2 / np.linalg.norm(embedding2)
        
        # Compute cosine similarity
        similarity = np.dot(embedding1, embedding2)
        return float(similarity)

    def find_most_similar(self, query_embedding: np.ndarray, 
                         candidate_embeddings: np.ndarray, 
                         top_k: int = 5) -> List[tuple]:
        """
        Find most similar embeddings to query
        
        Args:
            query_embedding: Query embedding vector
            candidate_embeddings: Array of candidate embeddings
            top_k: Number of top results to return
            
        Returns:
            List of (index, similarity_score) tuples
        """
        # Normalize embeddings
        query_embedding = query_embedding / np.linalg.norm(query_embedding)
        candidate_embeddings = candidate_embeddings / np.linalg.norm(candidate_embeddings, axis=1, keepdims=True)
        
        # Compute similarities
        similarities = np.dot(candidate_embeddings, query_embedding)
        
        # Get top k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        return [(int(idx), float(similarities[idx])) for idx in top_indices]

    def save_embeddings(self, embeddings: np.ndarray, file_path: str, metadata: Optional[dict] = None):
        """
        Save embeddings to file
        
        Args:
            embeddings: Numpy array of embeddings
            file_path: Path to save file
            metadata: Optional metadata to save with embeddings
        """
        try:
            save_data = {
                'embeddings': embeddings,
                'model_name': self.model_name,
                'embedding_dimension': self.embedding_dimension,
                'metadata': metadata or {}
            }
            
            # Save as pickle file
            with open(file_path, 'wb') as f:
                pickle.dump(save_data, f)
                
            logging.info(f"Saved embeddings to {file_path}")
        except Exception as e:
            logging.error(f"Error saving embeddings: {e}")
            raise

    def load_embeddings(self, file_path: str) -> tuple:
        """
        Load embeddings from file
        
        Args:
            file_path: Path to embeddings file
            
        Returns:
            (embeddings, metadata) tuple
        """
        try:
            with open(file_path, 'rb') as f:
                save_data = pickle.load(f)
                
            embeddings = save_data['embeddings']
            metadata = save_data.get('metadata', {})
            
            # Verify model compatibility
            saved_model = save_data.get('model_name')
            if saved_model != self.model_name:
                logging.warning(f"Loaded embeddings from different model: {saved_model} vs {self.model_name}")
                
            logging.info(f"Loaded embeddings from {file_path}")
            return embeddings, metadata
            
        except Exception as e:
            logging.error(f"Error loading embeddings: {e}")
            raise

    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings produced by this model"""
        return self.embedding_dimension

    def get_model_info(self) -> dict:
        """Get information about the loaded model"""
        return {
            'model_name': self.model_name,
            'embedding_dimension': self.embedding_dimension,
            'device': self.device,
            'model_loaded': self.model is not None
        }

    def batch_embed_documents(self, documents: List[str], 
                            batch_size: int = 32,
                            save_path: Optional[str] = None) -> np.ndarray:
        """
        Embed a large batch of documents efficiently
        
        Args:
            documents: List of document texts
            batch_size: Batch size for processing
            save_path: Optional path to save embeddings
            
        Returns:
            Array of embeddings
        """
        logging.info(f"Embedding {len(documents)} documents in batches of {batch_size}")
        
        all_embeddings = []
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i + batch_size]
            batch_embeddings = self.generate_embeddings(batch, batch_size=len(batch))
            all_embeddings.append(batch_embeddings)
            
            if i % (batch_size * 10) == 0:
                logging.info(f"Processed {i + len(batch)}/{len(documents)} documents")
        
        # Concatenate all embeddings
        final_embeddings = np.vstack(all_embeddings)
        
        # Save if path provided
        if save_path:
            metadata = {
                'num_documents': len(documents),
                'batch_size': batch_size,
                'processing_timestamp': np.datetime64('now').isoformat()
            }
            self.save_embeddings(final_embeddings, save_path, metadata)
        
        return final_embeddings