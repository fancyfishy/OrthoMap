"""对外的入口。先读一种语言，再找从源层到目标层的路，然后一步步替换。"""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Optional

from .load import Language, Mapping, discover_languages, load_language
from .rules import apply_rules


def find_path(lang: Language, src: str, dst: str) -> Optional[List[Mapping]]:
    # 没有直达的文件就走中间层。有好几条路时，用先找到的那条。
    if src not in lang.nodes or dst not in lang.nodes:
        raise ValueError(f"没有这个层: {src} 或 {dst}（有这些: {list(lang.nodes)}）")
    if src == dst:
        return []
    nxt: Dict[str, List[Mapping]] = {}
    for mapping in lang.mappings:
        nxt.setdefault(mapping.src, []).append(mapping)
    seen = {src}
    queue = deque([(src, [])])
    while queue:
        node, path = queue.popleft()
        for mapping in nxt.get(node, []):
            if mapping.dst in seen:
                continue
            stepped = path + [mapping]
            if mapping.dst == dst:
                return stepped
            seen.add(mapping.dst)
            queue.append((mapping.dst, stepped))
    return None


class OrthoMapEngine:
    def __init__(self, languages_root: str):
        self.languages_root = languages_root
        self._cache: Dict[str, Language] = {}

    def available_languages(self) -> Dict[str, str]:
        return discover_languages(self.languages_root)

    def load(self, lang_code: str) -> Language:
        if lang_code not in self._cache:
            paths = self.available_languages()
            if lang_code not in paths:
                raise KeyError(f"没有这个语言: {lang_code}（有这些: {list(paths)}）")
            self._cache[lang_code] = load_language(paths[lang_code])
        return self._cache[lang_code]

    def map(self, lang_code: str, src: str, dst: str, text: str) -> str:
        lang = self.load(lang_code)
        path = find_path(lang, src, dst)
        if path is None:
            raise ValueError(f"[{lang_code}] 从 '{src}' 到 '{dst}' 没有路")
        current = text.casefold() if lang.casefold else text
        node = src
        for step in path:
            current = apply_rules(current, step.rules, lang.classes, lang.nodes[node].inventory)
            node = step.dst
        return current

    def describe_path(self, lang_code: str, src: str, dst: str) -> List[str]:
        path = find_path(self.load(lang_code), src, dst)
        if path is None:
            return []
        return [src] + [step.dst for step in path]
