"""引擎代码。外面的项目请写 import OrthoMap，不要从这里引用。"""
from pathlib import Path

from .engine import OrthoMapEngine

LANGUAGES_DIR = Path(__file__).resolve().parent.parent / "languages"
