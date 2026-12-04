"""一条规则怎么配对，以及怎么替换一段文本。"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


def tokenize(word: str, inventory: List[str]) -> List[str]:
    # 先匹配长的组合，不能把 sh 拆成 s 跟 h。名单里没有的字符原样留下
    pieces = sorted({s for s in inventory if s}, key=len, reverse=True)
    out: List[str] = []
    i = 0
    while i < len(word):
        hit = next((s for s in pieces if word.startswith(s, i)), None)
        if hit:
            out.append(hit)
            i += len(hit)
        else:
            out.append(word[i])
            i += 1
    return out


_SPACES = re.compile(r"(\s+)")


def resolve_class(name: str, classes: Dict[str, List[str]], seen: Optional[frozenset] = None) -> set:
    seen = seen or frozenset()
    if name in seen:
        raise ValueError(f"类循环引用了: {name}")
    if name not in classes:
        raise ValueError(f"没有这个类: ${name}")
    path = seen | {name}
    out: set = set()
    for item in classes[name]:
        if isinstance(item, str) and item.startswith("$"):
            out |= resolve_class(item[1:], classes, path)
        else:
            out.add(item)
    return out


def _atom_matches(neighbor: Optional[str], atom: str, classes: Dict[str, List[str]], inventory: set) -> bool:
    if atom == "#":
        return neighbor is None
    # "." 是这一层字母表里的任意一块。词边上没有字，不算。
    if atom == ".":
        return neighbor in inventory
    if neighbor is None:
        return False
    if isinstance(atom, str) and atom.startswith("$"):
        return neighbor in resolve_class(atom[1:], classes)
    return neighbor == atom


def _hop_matches(neighbor: Optional[str], hop: Any, classes: Dict[str, List[str]], inventory: set) -> bool:
    if isinstance(hop, list):
        return any(_atom_matches(neighbor, item, classes, inventory) for item in hop)
    return _atom_matches(neighbor, hop, classes, inventory)


@dataclass
class Rule:
    source: str
    target: str
    left: List[Any] = field(default_factory=list)
    right: List[Any] = field(default_factory=list)
    left_not: bool = False
    right_not: bool = False

    def matches(self, tokens: List[str], i: int, classes: Dict[str, List[str]], inventory: set) -> bool:
        def left_of(k: int) -> Optional[str]:
            idx = i - 1 - k
            return tokens[idx] if idx >= 0 else None

        def right_of(k: int) -> Optional[str]:
            idx = i + 1 + k
            return tokens[idx] if idx < len(tokens) else None

        return _side_ok(self.left, self.left_not, left_of, classes, inventory) and _side_ok(
            self.right, self.right_not, right_of, classes, inventory
        )


def _side_ok(hops: List[Any], negated: bool, neighbor_at: Callable[[int], Optional[str]],
             classes: Dict[str, List[str]], inventory: set) -> bool:
    if not hops:
        return True
    if negated:
        return not _hop_matches(neighbor_at(0), hops[0], classes, inventory)
    return all(_hop_matches(neighbor_at(k), hop, classes, inventory) for k, hop in enumerate(hops))


def _hops(single: Any, seq: Any, label: str) -> List[Any]:
    if single is not None and seq is not None:
        raise ValueError(f"{label}: 只看旁边一个，和连着看后面几个，不能一起写")
    if seq is not None:
        if not isinstance(seq, list):
            raise ValueError(f"{label}_seq 得是一个列表")
        return list(seq)
    if single is not None:
        return [single]
    return []


def parse_rules(raw: Dict[str, List[Dict[str, Any]]]) -> List[Rule]:
    # 同一个符号写了好几条时，写在前面的先生效。
    rules: List[Rule] = []
    for source, variants in (raw or {}).items():
        if not variants:
            raise ValueError(f"{source}: 至少写一条规则")
        for entry in variants:
            if not isinstance(entry, dict) or "to" not in entry:
                raise ValueError(f"{source}: 每条规则都要有 to，实际是 {entry!r}")
            after, not_after, after_seq = entry.get("after"), entry.get("not_after"), entry.get("after_seq")
            before, not_before, before_seq = entry.get("before"), entry.get("not_before"), entry.get("before_seq")
            if not_after is not None and (after is not None or after_seq is not None):
                raise ValueError(f"{source}: not_after 不能跟 after 一起写")
            if not_before is not None and (before is not None or before_seq is not None):
                raise ValueError(f"{source}: not_before 不能跟 before 一起写")
            rules.append(Rule(
                source=source,
                target=entry["to"],
                left=_hops(not_after if not_after is not None else after, after_seq, f"{source}.after"),
                right=_hops(not_before if not_before is not None else before, before_seq, f"{source}.before"),
                left_not=not_after is not None,
                right_not=not_before is not None,
            ))
    return rules


def apply_rules(text: str, rules: List[Rule], classes: Dict[str, List[str]], inventory: List[str]) -> str:
    parts: List[str] = []
    for piece in _SPACES.split(text):
        if piece == "" or piece.isspace():
            parts.append(piece)
            continue
        tokens = tokenize(piece, inventory)
        known = set(inventory)
        out: List[str] = []
        for i, tok in enumerate(tokens):
            replaced = tok
            for rule in rules:
                if rule.source == tok and rule.matches(tokens, i, classes, known):
                    replaced = rule.target
                    break
            out.append(replaced)
        parts.append("".join(out))
    return "".join(parts)
