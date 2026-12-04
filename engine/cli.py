"""命令行入口。运行后进入菜单。"""
from __future__ import annotations

import os
import sys


def choose(prompt: str, options: list) -> str:
    for i, opt in enumerate(options, 1):
        print(f"  {i}. {opt}")
    while True:
        raw = input(f"{prompt} [1~{len(options)}]: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print("Enter one of the numbers above.")


def read_version() -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, "VERSION.txt")
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def open_engine():
    if __package__:
        from . import LANGUAGES_DIR, OrthoMapEngine
    else:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if root not in sys.path:
            sys.path.insert(0, root)
        from engine import LANGUAGES_DIR, OrthoMapEngine
    return OrthoMapEngine(str(LANGUAGES_DIR))


def interactive() -> int:
    ome = open_engine()
    try:
        langs = ome.available_languages()
    except FileNotFoundError as e:
        print(e)
        return 1
    if not langs:
        print(f"No language configs in {ome.languages_root}.")
        return 1

    print("You can also use the whole OrthoMap folder as a library, claim in your code as: \n`import OrthoMap`")
    version = read_version()
    title = f"OrthoMap v{version}" if version else "OrthoMap"
    print(f"\n=== {title} ===\nChoose a language to work on:")
    lang_code = choose("Language", list(langs.keys()))
    profile = ome.load(lang_code)
    print(f"\nLoaded: {profile.name}")
    if profile.description:
        for line in profile.description.strip().splitlines():
            print(f"  {line}")

    nodes = [(nid, profile.nodes[nid].label) for nid in profile.nodes]

    def pick(prompt: str, pairs: list) -> str:
        shown = [f"{label}  [{nid}]" for nid, label in pairs]
        return pairs[shown.index(choose(prompt, shown))][0]

    print()
    src = pick("From", nodes)
    print()
    dst = pick("To", [(nid, label) for nid, label in nodes if nid != src])
    path = ome.describe_path(lang_code, src, dst)
    if not path:
        print(f"\nNo route from {src} to {dst}.")
        return 1
    print("\nRoute Selected: " + " -> ".join(profile.nodes[nid].label for nid in path))
    print("Type the text. ENTER*1 = new line, ENTER*2 = Next step, ENTER*3 = quit.\n")

    while True:
        try:
            print(f"[{profile.nodes[src].label}] > ", end="")
            lines = []
            while True:
                line = input()
                if not line:
                    break
                lines.append(line)
            if not lines:
                break
        except (EOFError, KeyboardInterrupt):
            print()
            break
        try:
            text = "\n".join(lines)
            print(f"[{profile.nodes[dst].label}] =\n{ome.map(lang_code, src, dst, text)}\n")
        except (KeyError, ValueError) as e:
            print(f"error: {e}\n")
    return 0


def main() -> int:
    if __package__ in (None, ""):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if root not in sys.path:
            sys.path.insert(0, root)
    return interactive()


if __name__ == "__main__":
    raise SystemExit(main())
