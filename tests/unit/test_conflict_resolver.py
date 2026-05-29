"""Tests for ConflictResolver."""

from bazi_engine.engine.conflict_resolver import ConflictResolver


def test_resolver_creation():
    resolver = ConflictResolver()
    assert resolver is not None
