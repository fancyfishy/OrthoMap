"""把 languages 文件夹读成一种语言：有哪些层，层和层之间有哪些规则文件。"""
from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field
from typing import Dict, List

import yaml

from .rules import Rule, parse_rules


@dataclass
class Node:
    label: str
    inventory: List[str]


@dataclass
class Mapping:
    src: str
    dst: str
    rules: List[Rule]


@dataclass
class Language:
    code: str
    name: str
    description: str
    casefold: bool
    nodes: Dict[str, Node]
    classes: Dict[str, List[str]]
    mappings: List[Mapping] = field(default_factory=list)


def load_language(lang_dir: str) -> Language:
    meta_path = os.path.join(lang_dir, "_meta.yaml")
    if not os.path.isfile(meta_path):
        raise FileNotFoundError(f"缺少主配置: {meta_path}")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = yaml.safe_load(f) or {}

    nodes: Dict[str, Node] = {}
    for node_id, spec in (meta.get("nodes") or {}).items():
        spec = spec or {}
        nodes[node_id] = Node(spec.get("label", node_id), spec.get("inventory") or [])

    folder = os.path.basename(os.path.normpath(lang_dir))
    lang = Language(
        code=folder,
        name=meta.get("name", folder),
        description=meta.get("description", ""),
        casefold=bool(meta.get("casefold", False)),
        nodes=nodes,
        classes=meta.get("classes") or {},
    )
    for path in sorted(glob.glob(os.path.join(lang_dir, "*.yaml"))):
        if os.path.basename(path) == "_meta.yaml":
            continue
        with open(path, "r", encoding="utf-8") as f:
            doc = yaml.safe_load(f) or {}
        direction = doc.get("direction", "")
        if "->" not in direction:
            raise ValueError(f"{path}: direction 要写成 '从哪层 -> 到哪层'，现在是 {direction!r}")
        src, _, dst = direction.partition("->")
        src, dst = src.strip(), dst.strip()
        for node_id in (src, dst):
            if node_id not in nodes:
                raise ValueError(f"{path}: 层 '{node_id}' 在 _meta.yaml 里没有")
        lang.mappings.append(Mapping(src, dst, parse_rules(doc.get("rules") or {})))
    return lang


def discover_languages(root: str) -> Dict[str, str]:
    if not os.path.isdir(root):
        raise FileNotFoundError(f"找不到语言配置目录: {root}")
    found = {}
    for entry in sorted(os.listdir(root)):
        full = os.path.join(root, entry)
        if os.path.isdir(full) and os.path.isfile(os.path.join(full, "_meta.yaml")):
            found[entry] = full
    return found
