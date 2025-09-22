import redis
import json
import pickle
import hashlib
from typing import Any, Optional, Dict, List
from datetime import datetime, timedelta
import logging
from .eviction_policy import EvictionPolicy

class CacheManager:
    def __init__(self, 
                 redis_host: str = "localhost", 
                 redis_port: int = 6379, 
                 redis_db: int = 0,
                 default_ttl: int = 3600,
                 max_memory_size: int = 1000):
        """
        Initialize cache manager with Redis backend and local fallback
        
        Args:
            redis_host: Redis server host
            redis_port: Redis server port
            redis_db: Redis database number
            default_ttl: Default time-to-live in seconds
            max_memory_size: Maximum number of items in local cache
        """
        self.redis_host = redis_host
        self.redis_port = redis_port
        self.redis_db = redis_db
        self.default_ttl = default_ttl
        self.redis_client = None
        
        # Local fallback cache with eviction policy
        self.local_cache = {}
        self.eviction_policy = EvictionPolicy(max_memory_size)
        
        # Cache statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0,
            'evictions': 0
        }
        
        self._connect_redis()

    def _connect_redis(self):
        """Attempt to connect to Redis"""
        try:
            self.redis_client = redis.Redis(
                host=self.redis_host,
                port=self.redis_port,
                db=self.redis_db,
                decode_responses=False,  # We'll handle encoding ourselves
                socket_timeout=5,
                socket_connect_timeout=5
            )
            # Test connection
            self.redis_client.ping()
            logging.info(f"Connected to Redis at {self.redis_host}:{self.redis_port}")
        except Exception as e:
            logging.warning(f"Failed to connect to Redis: {e}. Using local cache only.")
            self.redis_client = None

    def _generate_key(self, key: str, prefix: str = "rag") -> str:
        """Generate a prefixed cache key"""
        return f"{prefix}:{key}"

    def _serialize_value(self, value: Any) -> bytes:
        """Serialize value for storage"""
        try:
            return pickle.dumps(value)
        except Exception as e:
            logging.error(f"Error serializing value: {e}")
            return pickle.dumps(str(value))

    def _deserialize_value(self, data: bytes) -> Any:
        """Deserialize value from storage"""
        try:
            return pickle.loads(data)
        except Exception as e:
            logging.error(f"Error deserializing value: {e}")
            return None

    def _hash_key(self, key: str) -> str:
        """Create a hash of the key for consistent storage"""
        return hashlib.sha256(key.encode()).hexdigest()

    def add_to_cache(self, key: str, value: Any, ttl: Optional[int] = None, prefix: str = "rag") -> bool:
        """
        Add an entry to the cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if None)
            prefix: Key prefix
            
        Returns:
            Success status
        """
        try:
            cache_key = self._generate_key(key, prefix)
            serialized_value = self._serialize_value(value)
            expiry_time = ttl or self.default_ttl
            
            # Try Redis first
            if self.redis_client:
                try:
                    self.redis_client.setex(cache_key, expiry_time, serialized_value)
                    self.stats['sets'] += 1
                    return True
                except Exception as e:
                    logging.warning(f"Redis set failed: {e}. Falling back to local cache.")
            
            # Fallback to local cache
            expiry = datetime.now() + timedelta(seconds=expiry_time)
            cache_entry = {
                'value': value,
                'expiry': expiry,
                'created_at': datetime.now()
            }
            
            # Check if eviction is needed
            if self.eviction_policy.is_eviction_needed():
                evicted_key = self.eviction_policy.evict()
                if evicted_key and evicted_key in self.local_cache:
                    del self.local_cache[evicted_key]
                    self.stats['evictions'] += 1
            
            self.local_cache[cache_key] = cache_entry
            self.eviction_policy.add_entry(cache_key, cache_entry)
            self.stats['sets'] += 1
            return True
            
        except Exception as e:
            logging.error(f"Error adding to cache: {e}")
            return False

    def get_from_cache(self, key: str, prefix: str = "rag") -> Optional[Any]:
        """
        Retrieve an entry from the cache
        
        Args:
            key: Cache key
            prefix: Key prefix
            
        Returns:
            Cached value or None if not found/expired
        """
        try:
            cache_key = self._generate_key(key, prefix)
            
            # Try Redis first
            if self.redis_client:
                try:
                    data = self.redis_client.get(cache_key)
                    if data:
                        value = self._deserialize_value(data)
                        self.stats['hits'] += 1
                        return value
                except Exception as e:
                    logging.warning(f"Redis get failed: {e}. Checking local cache.")
            
            # Check local cache
            if cache_key in self.local_cache:
                cache_entry = self.local_cache[cache_key]
                
                # Check if expired
                if datetime.now() > cache_entry['expiry']:
                    del self.local_cache[cache_key]
                    self.stats['misses'] += 1
                    return None
                
                # Update access time for LRU
                self.eviction_policy.access_entry(cache_key)
                self.stats['hits'] += 1
                return cache_entry['value']
            
            self.stats['misses'] += 1
            return None
            
        except Exception as e:
            logging.error(f"Error getting from cache: {e}")
            self.stats['misses'] += 1
            return None

    def invalidate_cache(self, key: str, prefix: str = "rag") -> bool:
        """
        Remove an entry from the cache
        
        Args:
            key: Cache key
            prefix: Key prefix
            
        Returns:
            Success status
        """
        try:
            cache_key = self._generate_key(key, prefix)
            
            # Remove from Redis
            if self.redis_client:
                try:
                    self.redis_client.delete(cache_key)
                except Exception as e:
                    logging.warning(f"Redis delete failed: {e}")
            
            # Remove from local cache
            if cache_key in self.local_cache:
                del self.local_cache[cache_key]
            
            self.stats['deletes'] += 1
            return True
            
        except Exception as e:
            logging.error(f"Error invalidating cache: {e}")
            return False

    def clear_cache(self, prefix: str = "rag") -> bool:
        """
        Clear the entire cache or entries with specific prefix
        
        Args:
            prefix: Key prefix to clear (clears all if None)
            
        Returns:
            Success status
        """
        try:
            # Clear Redis
            if self.redis_client:
                try:
                    pattern = f"{prefix}:*"
                    keys = self.redis_client.keys(pattern)
                    if keys:
                        self.redis_client.delete(*keys)
                except Exception as e:
                    logging.warning(f"Redis clear failed: {e}")
            
            # Clear local cache
            if prefix:
                keys_to_delete = [k for k in self.local_cache.keys() if k.startswith(f"{prefix}:")]
                for key in keys_to_delete:
                    del self.local_cache[key]
            else:
                self.local_cache.clear()
            
            logging.info(f"Cleared cache with prefix: {prefix}")
            return True
            
        except Exception as e:
            logging.error(f"Error clearing cache: {e}")
            return False

    def cache_query_result(self, query: str, result: Any, ttl: Optional[int] = None) -> bool:
        """
        Cache a query result with query hash as key
        
        Args:
            query: Original query string
            result: Query result to cache
            ttl: Time-to-live in seconds
            
        Returns:
            Success status
        """
        query_hash = self._hash_key(query)
        return self.add_to_cache(query_hash, result, ttl, prefix="query")

    def get_cached_query_result(self, query: str) -> Optional[Any]:
        """
        Get cached result for a query
        
        Args:
            query: Original query string
            
        Returns:
            Cached result or None
        """
        query_hash = self._hash_key(query)
        return self.get_from_cache(query_hash, prefix="query")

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
        text_hash = self._hash_key(text)
        return self.add_to_cache(text_hash, embeddings, ttl, prefix="embeddings")

    def get_cached_embeddings(self, text: str) -> Optional[Any]:
        """
        Get cached embeddings for text
        
        Args:
            text: Original text
            
        Returns:
            Cached embeddings or None
        """
        text_hash = self._hash_key(text)
        return self.get_from_cache(text_hash, prefix="embeddings")

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = self.stats['hits'] / total_requests if total_requests > 0 else 0
        
        stats = self.stats.copy()
        stats.update({
            'hit_rate': hit_rate,
            'total_requests': total_requests,
            'local_cache_size': len(self.local_cache),
            'redis_connected': self.redis_client is not None
        })
        
        return stats

    def health_check(self) -> Dict[str, Any]:
        """Check cache health status"""
        health = {
            'local_cache': True,
            'redis': False,
            'total_items': len(self.local_cache)
        }
        
        if self.redis_client:
            try:
                self.redis_client.ping()
                health['redis'] = True
            except:
                health['redis'] = False
        
        return health