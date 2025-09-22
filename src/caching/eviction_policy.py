from collections import OrderedDict
from datetime import datetime
from typing import Any, Optional, Dict
import logging

class EvictionPolicy:
    """
    Advanced eviction policy supporting multiple strategies:
    - LRU (Least Recently Used)
    - LFU (Least Frequently Used) 
    - TTL (Time To Live)
    - FIFO (First In First Out)
    """
    
    def __init__(self, max_size: int, strategy: str = "LRU"):
        """
        Initialize eviction policy
        
        Args:
            max_size: Maximum number of items to store
            strategy: Eviction strategy ("LRU", "LFU", "TTL", "FIFO")
        """
        self.max_size = max_size
        self.strategy = strategy.upper()
        
        # Different data structures for different strategies
        if self.strategy == "LRU":
            self.cache = OrderedDict()
        else:
            self.cache = {}
            
        # For LFU strategy
        self.access_counts = {}
        
        # For tracking access times and creation times
        self.access_times = {}
        self.creation_times = {}

    def is_eviction_needed(self) -> bool:
        """Check if eviction is needed"""
        return len(self.cache) >= self.max_size

    def _evict_lru(self) -> Optional[str]:
        """Evict least recently used item"""
        if self.cache:
            # In OrderedDict, first item is least recently used
            key, _ = self.cache.popitem(last=False)
            self._cleanup_metadata(key)
            return key
        return None

    def _evict_lfu(self) -> Optional[str]:
        """Evict least frequently used item"""
        if self.cache:
            # Find key with minimum access count
            min_count = min(self.access_counts.values())
            lfu_keys = [k for k, v in self.access_counts.items() if v == min_count]
            
            # If multiple keys have same count, evict oldest
            if len(lfu_keys) > 1:
                oldest_key = min(lfu_keys, key=lambda k: self.creation_times.get(k, datetime.now()))
            else:
                oldest_key = lfu_keys[0]
            
            del self.cache[oldest_key]
            self._cleanup_metadata(oldest_key)
            return oldest_key
        return None

    def _evict_fifo(self) -> Optional[str]:
        """Evict first in, first out"""
        if self.cache:
            # Find oldest entry by creation time
            oldest_key = min(self.cache.keys(), key=lambda k: self.creation_times.get(k, datetime.now()))
            del self.cache[oldest_key]
            self._cleanup_metadata(oldest_key)
            return oldest_key
        return None

    def _evict_ttl(self) -> Optional[str]:
        """Evict expired items first, then oldest"""
        current_time = datetime.now()
        
        # First, try to evict any expired items
        expired_keys = []
        for key, value in self.cache.items():
            if hasattr(value, 'get') and value.get('expiry'):
                if current_time > value['expiry']:
                    expired_keys.append(key)
        
        if expired_keys:
            key = expired_keys[0]
            del self.cache[key]
            self._cleanup_metadata(key)
            return key
        
        # If no expired items, evict oldest
        return self._evict_fifo()

    def _cleanup_metadata(self, key: str):
        """Clean up metadata for evicted key"""
        self.access_counts.pop(key, None)
        self.access_times.pop(key, None)
        self.creation_times.pop(key, None)

    def evict(self) -> Optional[str]:
        """
        Evict an item based on the configured strategy
        
        Returns:
            Key of evicted item or None if no eviction performed
        """
        if not self.is_eviction_needed():
            return None
            
        try:
            if self.strategy == "LRU":
                return self._evict_lru()
            elif self.strategy == "LFU":
                return self._evict_lfu()
            elif self.strategy == "FIFO":
                return self._evict_fifo()
            elif self.strategy == "TTL":
                return self._evict_ttl()
            else:
                logging.warning(f"Unknown eviction strategy: {self.strategy}. Using LRU.")
                return self._evict_lru()
                
        except Exception as e:
            logging.error(f"Error during eviction: {e}")
            # Fallback: remove first item
            if self.cache:
                key = next(iter(self.cache))
                del self.cache[key]
                self._cleanup_metadata(key)
                return key
            return None

    def add_entry(self, key: str, value: Any):
        """
        Add an entry to the cache
        
        Args:
            key: Cache key
            value: Cache value
        """
        current_time = datetime.now()
        
        # Remove existing entry if it exists
        if key in self.cache:
            self.cache.pop(key, None)
        
        # Evict if necessary
        while self.is_eviction_needed():
            evicted_key = self.evict()
            if evicted_key is None:
                break
                
        # Add new entry
        if self.strategy == "LRU":
            self.cache[key] = value
        else:
            self.cache[key] = value
            
        # Update metadata
        self.access_counts[key] = 1
        self.access_times[key] = current_time
        self.creation_times[key] = current_time

    def get_entry(self, key: str) -> Optional[Any]:
        """
        Get an entry from cache and update access patterns
        
        Args:
            key: Cache key
            
        Returns:
            Cache value or None if not found
        """
        if key not in self.cache:
            return None
            
        value = self.cache[key]
        self.access_entry(key)
        return value

    def access_entry(self, key: str):
        """
        Update access patterns for a key
        
        Args:
            key: Cache key that was accessed
        """
        if key in self.cache:
            current_time = datetime.now()
            
            # Update access time
            self.access_times[key] = current_time
            
            # Update access count for LFU
            self.access_counts[key] = self.access_counts.get(key, 0) + 1
            
            # For LRU, move to end
            if self.strategy == "LRU":
                # Move to end (most recently used)
                value = self.cache.pop(key)
                self.cache[key] = value

    def remove_entry(self, key: str) -> bool:
        """
        Remove a specific entry
        
        Args:
            key: Cache key to remove
            
        Returns:
            True if item was removed, False if not found
        """
        if key in self.cache:
            del self.cache[key]
            self._cleanup_metadata(key)
            return True
        return False

    def clear_cache(self):
        """Clear all entries"""
        self.cache.clear()
        self.access_counts.clear()
        self.access_times.clear()
        self.creation_times.clear()

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_accesses = sum(self.access_counts.values())
        
        return {
            'strategy': self.strategy,
            'max_size': self.max_size,
            'current_size': len(self.cache),
            'utilization': len(self.cache) / self.max_size,
            'total_accesses': total_accesses,
            'average_accesses': total_accesses / len(self.cache) if self.cache else 0,
            'most_accessed_key': max(self.access_counts.items(), key=lambda x: x[1])[0] if self.access_counts else None
        }

    def get_cache_keys(self) -> list:
        """Get all cache keys"""
        return list(self.cache.keys())

    def contains_key(self, key: str) -> bool:
        """Check if key exists in cache"""
        return key in self.cache