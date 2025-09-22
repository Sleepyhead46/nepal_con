import hashlib
import logging
from typing import Optional, Any, Dict
from src.caching.cache_manager import CacheManager

class CacheLookup:
    def __init__(self, cache_manager: CacheManager):
        """
        Initialize cache lookup component
        
        Args:
            cache_manager: Cache manager instance
        """
        self.cache_manager = cache_manager
        self.cache_hits = 0
        self.cache_misses = 0

    def _generate_cache_key(self, query: str, context: Optional[Dict] = None) -> str:
        """
        Generate a consistent cache key for a query
        
        Args:
            query: User query
            context: Optional context information
            
        Returns:
            Cache key string
        """
        # Include context in cache key if provided
        key_data = query
        if context:
            # Sort context to ensure consistent ordering
            context_str = str(sorted(context.items()))
            key_data += f"|{context_str}"
        
        # Create hash for consistent key length
        return hashlib.md5(key_data.encode()).hexdigest()

    def check_cache(self, query: str, context: Optional[Dict] = None) -> Optional[Any]:
        """
        Check if the result for the given query is in the cache
        
        Args:
            query: User query string
            context: Optional context information
            
        Returns:
            Cached result or None if not found
        """
        try:
            cache_key = self._generate_cache_key(query, context)
            result = self.cache_manager.get_cached_query_result(cache_key)
            
            if result is not None:
                self.cache_hits += 1
                logging.info(f"Cache HIT for query: {query[:50]}...")
                return result
            else:
                self.cache_misses += 1
                logging.info(f"Cache MISS for query: {query[:50]}...")
                return None
                
        except Exception as e:
            logging.error(f"Error checking cache: {e}")
            self.cache_misses += 1
            return None

    def cache_result(self, query: str, result: Any, context: Optional[Dict] = None, ttl: Optional[int] = None) -> bool:
        """
        Cache the result for the given query
        
        Args:
            query: User query string
            result: Query result to cache
            context: Optional context information
            ttl: Time-to-live in seconds
            
        Returns:
            Success status
        """
        try:
            cache_key = self._generate_cache_key(query, context)
            success = self.cache_manager.cache_query_result(cache_key, result, ttl)
            
            if success:
                logging.info(f"Cached result for query: {query[:50]}...")
            else:
                logging.warning(f"Failed to cache result for query: {query[:50]}...")
                
            return success
            
        except Exception as e:
            logging.error(f"Error caching result: {e}")
            return False

    def check_embedding_cache(self, text: str) -> Optional[Any]:
        """
        Check if embeddings for text are cached
        
        Args:
            text: Text to check embeddings for
            
        Returns:
            Cached embeddings or None
        """
        try:
            embeddings = self.cache_manager.get_cached_embeddings(text)
            if embeddings is not None:
                logging.info(f"Found cached embeddings for text: {text[:30]}...")
            return embeddings
        except Exception as e:
            logging.error(f"Error checking embedding cache: {e}")
            return None

    def cache_embeddings(self, text: str, embeddings: Any, ttl: Optional[int] = None) -> bool:
        """
        Cache embeddings for text
        
        Args:
            text: Original text
            embeddings: Computed embeddings
            ttl: Time-to-live in seconds
            
        Returns:
            Success status
        """
        try:
            success = self.cache_manager.cache_embeddings(text, embeddings, ttl)
            if success:
                logging.info(f"Cached embeddings for text: {text[:30]}...")
            return success
        except Exception as e:
            logging.error(f"Error caching embeddings: {e}")
            return False

    def invalidate_cache(self, query: str, context: Optional[Dict] = None) -> bool:
        """
        Invalidate cache entry for a specific query
        
        Args:
            query: User query string
            context: Optional context information
            
        Returns:
            Success status
        """
        try:
            cache_key = self._generate_cache_key(query, context)
            success = self.cache_manager.invalidate_cache(cache_key, prefix="query")
            
            if success:
                logging.info(f"Invalidated cache for query: {query[:50]}...")
            return success
            
        except Exception as e:
            logging.error(f"Error invalidating cache: {e}")
            return False

    def clear_query_cache(self) -> bool:
        """
        Clear all query-related cache entries
        
        Returns:
            Success status
        """
        try:
            success = self.cache_manager.clear_cache(prefix="query")
            if success:
                logging.info("Cleared all query cache entries")
            return success
        except Exception as e:
            logging.error(f"Error clearing query cache: {e}")
            return False

    def clear_embedding_cache(self) -> bool:
        """
        Clear all embedding cache entries
        
        Returns:
            Success status
        """
        try:
            success = self.cache_manager.clear_cache(prefix="embeddings")
            if success:
                logging.info("Cleared all embedding cache entries")
            return success
        except Exception as e:
            logging.error(f"Error clearing embedding cache: {e}")
            return False

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache lookup statistics
        
        Returns:
            Dictionary with cache statistics
        """
        total_requests = self.cache_hits + self.cache_misses
        hit_rate = self.cache_hits / total_requests if total_requests > 0 else 0
        
        cache_manager_stats = self.cache_manager.get_cache_stats()
        
        return {
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'hit_rate': hit_rate,
            'total_requests': total_requests,
            'cache_manager_stats': cache_manager_stats
        }

    def warm_up_cache(self, query_result_pairs: list) -> int:
        """
        Pre-populate cache with query-result pairs
        
        Args:
            query_result_pairs: List of (query, result) tuples
            
        Returns:
            Number of successfully cached entries
        """
        cached_count = 0
        for query, result in query_result_pairs:
            try:
                if self.cache_result(query, result):
                    cached_count += 1
            except Exception as e:
                logging.error(f"Error warming up cache for query {query[:30]}...: {e}")
        
        logging.info(f"Warmed up cache with {cached_count}/{len(query_result_pairs)} entries")
        return cached_count