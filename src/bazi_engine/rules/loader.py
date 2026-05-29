"""
规则加载器 — YAML Rule Loader
===============================
Recursively load YAML rule files from a directory.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml


def load_rules_from_dir(rules_dir: str | Path) -> list[dict]:
    """Recursively load all YAML rule files from *rules_dir*.

    Supports both flat lists and nested ``{"rules": [...]}`` formats.

    Returns:
        List of raw rule dicts, each with at least an ``"id"`` key.
    """
    all_rules: list[dict] = []
    for root, _dirs, files in os.walk(str(rules_dir)):
        for filename in sorted(files):
            if not filename.endswith((".yaml", ".yml")):
                continue
            filepath = os.path.join(root, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if isinstance(data, list):
                for rule in data:
                    if isinstance(rule, dict) and "id" in rule:
                        all_rules.append(rule)
            elif isinstance(data, dict):
                if "rules" in data:
                    for rule in data["rules"]:
                        if isinstance(rule, dict) and "id" in rule:
                            all_rules.append(rule)
                elif "id" in data:
                    all_rules.append(data)
    return all_rules
