#!/usr/bin/env python3
"""
Embedding Service - Standalone 384D embedding service

Features:
- sentence-transformers integration (all-MiniLM-L6-v2 for 384D embeddings)
- In-memory caching for performance (<1ms cache hit)
- L2 normalized embeddings
- Simple hash-based fallback if sentence-transformers unavailable
- Clean, dependency-free architecture

Performance:
- Cache hit: <1ms (memory lookup)
- Cache miss: ~50-100ms (model inference)
- Fallback: <1ms (hash-based)
"""

import numpy as np
import time
from typing import Dict, List, Optional
import logging
import hashlib
import os


class EmbeddingService:
    """Singleton service for standalone embedding computation"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.dimension = 384  # Standard embedding dimension
        self.cache: Dict[str, np.ndarray] = {}  # In-memory embedding cache
        self.stats = {
            "hits": 0,
            "misses": 0,
            "errors": 0,
            "fallback_used": 0
        }

        # Try to initialize sentence-transformers
        self.model = None
        self.use_transformer = False
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
            self.use_transformer = True
            self.logger = self._setup_logging()
            self.logger.info("Initialized with sentence-transformers (all-MiniLM-L6-v2)")
        except ImportError:
            self.logger = self._setup_logging()
            self.logger.warning(
                "sentence-transformers not available, using hash-based fallback. "
                "Install with: pip install sentence-transformers"
            )
        except Exception as e:
            self.logger = self._setup_logging()
            self.logger.warning(f"Failed to load transformer model: {e}. Using fallback.")

        self._initialized = True
        self.logger.info(
            f"EmbeddingService initialized at {self.dimension}D "
            f"(transformer_mode: {self.use_transformer})"
        )

    def compute_cached(self, text: str, allow_hybrid: bool = True) -> np.ndarray:
        """
        Compute embedding for arbitrary text with caching.

        Args:
            text: Input text to embed (e.g., "Build REST API", "user authentication")
            allow_hybrid: Unused, kept for interface compatibility

        Returns:
            384-dim L2-normalized embedding as numpy array

        Performance:
            - Cache hit: <1ms (memory lookup)
            - Cache miss (transformer): ~50-100ms
            - Cache miss (fallback): <1ms

        Strategy:
            1. Check memory cache (fast path)
            2. If cached, return immediately
            3. Otherwise, compute using transformer or fallback
            4. L2 normalize result
            5. Cache and return
        """
        # Fast path: Check cache
        if text in self.cache:
            self.stats["hits"] += 1
            return self.cache[text]

        # Compute new embedding
        self.stats["misses"] += 1

        try:
            if self.use_transformer:
                embedding = self._compute_transformer_embedding(text)
            else:
                embedding = self._compute_fallback_embedding(text)
                self.stats["fallback_used"] += 1

            # Cache the result
            self.cache[text] = embedding
            return embedding

        except Exception as exc:
            self.stats["errors"] += 1
            self.logger.error(f"Embedding computation failed: {exc}", extra={"text": text[:100]})
            # Return zero vector on error
            return np.zeros(self.dimension, dtype=np.float32)

    def _compute_transformer_embedding(self, text: str) -> np.ndarray:
        """
        Compute embedding using sentence-transformers model.

        Args:
            text: Input text

        Returns:
            384-dim L2-normalized embedding
        """
        # Get embedding from model
        embedding = self.model.encode(text, convert_to_numpy=True, normalize_embeddings=True)

        # Ensure correct dtype and shape
        embedding = embedding.astype(np.float32)

        # Verify dimension
        if embedding.shape[0] != self.dimension:
            raise ValueError(
                f"Model returned {embedding.shape[0]}D embedding, expected {self.dimension}D"
            )

        return embedding

    def _compute_fallback_embedding(self, text: str) -> np.ndarray:
        """
        Compute simple hash-based embedding as fallback.

        Uses multiple hash functions to generate pseudo-random but deterministic
        384-dimensional embeddings. Not semantically meaningful, but consistent.

        Args:
            text: Input text

        Returns:
            384-dim L2-normalized embedding
        """
        # Use multiple hash seeds for better distribution
        num_hashes = self.dimension // 64 + 1  # 64 bits per hash
        embedding_parts = []

        for seed in range(num_hashes):
            # Hash with seed
            hash_input = f"{seed}:{text}".encode('utf-8')
            hash_obj = hashlib.sha512(hash_input)
            hash_bytes = hash_obj.digest()

            # Convert to floats in range [-1, 1]
            hash_ints = np.frombuffer(hash_bytes, dtype=np.int8)
            hash_floats = hash_ints.astype(np.float32) / 128.0
            embedding_parts.append(hash_floats)

        # Concatenate and truncate to correct dimension
        embedding = np.concatenate(embedding_parts)[:self.dimension]

        # L2 normalize
        norm = np.linalg.norm(embedding)
        if norm > 0:
            embedding = embedding / norm

        return embedding.astype(np.float32)

    def get_dimension(self) -> int:
        """Get embedding dimension"""
        return self.dimension

    def list_cached(self, limit: int = 10) -> list:
        """
        List cached text entries

        Args:
            limit: Maximum number of entries to return

        Returns:
            List of cached text strings
        """
        cached = list(self.cache.keys())[:limit]
        return cached

    def get_stats(self) -> Dict:
        """Get cache statistics"""
        total = self.stats["hits"] + self.stats["misses"]
        hit_rate = self.stats["hits"] / total if total > 0 else 0

        return {
            "hits": self.stats["hits"],
            "misses": self.stats["misses"],
            "errors": self.stats["errors"],
            "fallback_used": self.stats["fallback_used"],
            "hit_rate": hit_rate,
            "cached_entries": len(self.cache),
            "embedding_dimension": self.dimension,
            "transformer_mode": self.use_transformer
        }

    def _setup_logging(self) -> logging.Logger:
        """Configure structured logging"""
        logger = logging.getLogger("EmbeddingService")
        logger.setLevel(logging.INFO)

        # Create logs directory if it doesn't exist
        log_dir = "/home/cabdru/tvwidget/.claude/logs"
        os.makedirs(log_dir, exist_ok=True)

        log_file = os.path.join(log_dir, "embedding_service.log")
        handler = logging.FileHandler(log_file)
        formatter = logging.Formatter(
            '{"timestamp": "%(asctime)s", "level": "%(levelname)s", '
            '"module": "EmbeddingService", "message": "%(message)s"}'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        return logger
