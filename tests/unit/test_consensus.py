"""Tests for ConsensusEngine."""

from bazi_engine.schools.consensus import ConsensusEngine


def test_consensus_creation():
    engine = ConsensusEngine()
    assert engine is not None


def test_consensus_empty():
    engine = ConsensusEngine()
    result = engine.consensus({})
    assert result is not None
