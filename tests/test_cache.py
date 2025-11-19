"""
Tests pour le système de cache.
"""

import pytest
import time
from src.cache.completion_cache import CompletionCache


def test_cache_basic():
    """Test basique du cache."""
    cache = CompletionCache(max_size=10, ttl=1, enabled=True)

    # Set
    cache.set(
        prompt="test",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
        completions=["result1"],
    )

    # Get
    result = cache.get(
        prompt="test",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
    )

    assert result == ["result1"]


def test_cache_miss():
    """Test de cache miss."""
    cache = CompletionCache(max_size=10, ttl=60, enabled=True)

    result = cache.get(
        prompt="nonexistent",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
    )

    assert result is None


def test_cache_ttl():
    """Test de l'expiration TTL."""
    cache = CompletionCache(max_size=10, ttl=1, enabled=True)

    cache.set(
        prompt="test",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
        completions=["result"],
    )

    # Attendre l'expiration
    time.sleep(1.1)

    result = cache.get(
        prompt="test",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
    )

    assert result is None


def test_cache_disabled():
    """Test avec cache désactivé."""
    cache = CompletionCache(enabled=False)

    cache.set(
        prompt="test",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
        completions=["result"],
    )

    result = cache.get(
        prompt="test",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
    )

    assert result is None


def test_cache_stats():
    """Test des statistiques."""
    cache = CompletionCache(max_size=10, ttl=60, enabled=True)

    # Quelques opérations
    cache.get(
        prompt="test1",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
    )  # Miss

    cache.set(
        prompt="test1",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
        completions=["result"],
    )

    cache.get(
        prompt="test1",
        max_new_tokens=64,
        temperature=0.2,
        top_p=0.95,
        top_k=50,
        num_return_sequences=1,
    )  # Hit

    stats = cache.get_stats()
    assert stats["hits"] == 1
    assert stats["misses"] == 1
    assert stats["total_requests"] == 2
    assert stats["hit_rate"] == 0.5
