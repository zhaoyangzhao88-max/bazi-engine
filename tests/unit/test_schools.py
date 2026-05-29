"""Tests for school compilers and consensus."""

from bazi_engine.schools.config import (
    SCHOOL_XU_LEYU,
    SCHOOL_LIANG,
    SCHOOL_YUAN,
    SCHOOL_WEI,
    SCHOOL_REGISTRY,
)
from bazi_engine.schools.consensus import ConsensusEngine


def test_school_configs_exist():
    assert SCHOOL_XU_LEYU is not None
    assert SCHOOL_LIANG is not None
    assert SCHOOL_YUAN is not None
    assert SCHOOL_WEI is not None


def test_school_registry():
    assert len(SCHOOL_REGISTRY) == 4


def test_school_config_fields():
    for name, config in SCHOOL_REGISTRY.items():
        assert config.display_name
        assert config.consensus_weight > 0


def test_consensus_engine_creation():
    engine = ConsensusEngine()
    assert engine is not None


def test_consensus_empty():
    engine = ConsensusEngine()
    result = engine.consensus({})
    assert result is not None


def test_xu_leyu_compiler_creation():
    from bazi_engine.schools.compilers.xu_leyu import XuLeyuCompiler
    compiler = XuLeyuCompiler(SCHOOL_XU_LEYU)
    assert compiler.config.display_name == "徐乐吾"


def test_liang_compiler_creation():
    from bazi_engine.schools.compilers.liang import LiangCompiler
    compiler = LiangCompiler(SCHOOL_LIANG)
    assert compiler.config.display_name == "梁湘润"


def test_yuan_compiler_creation():
    from bazi_engine.schools.compilers.yuan import YuanCompiler
    compiler = YuanCompiler(SCHOOL_YUAN)
    assert compiler.config.display_name == "袁树珊"


def test_wei_compiler_creation():
    from bazi_engine.schools.compilers.wei import WeiCompiler
    compiler = WeiCompiler(SCHOOL_WEI)
    assert compiler.config.display_name == "韦千里"
