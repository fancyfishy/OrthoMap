"""放到别人项目根目录后这样用:

    import OrthoMap
    ome = OrthoMap()
    ome.map("ja", "kunreisiki", "ipa", "tikara")

ome 这个名字可以随便起。语言配置在这个文件夹里的 languages/。按这个文件的位置找，不看当时的工作目录。
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

from .engine import LANGUAGES_DIR, OrthoMapEngine

__version__ = (Path(__file__).resolve().parent / "VERSION.txt").read_text(encoding="utf-8").strip()


class _CallableModule(types.ModuleType):
    def __call__(self) -> OrthoMapEngine:
        return OrthoMapEngine(str(LANGUAGES_DIR))


sys.modules[__name__].__class__ = _CallableModule
