"""File discovery and Markdown rendering for ctx-pack."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Sequence

import pathspec

DEFAULT_IGNORED_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
}


@dataclass(frozen=True)
class PackedFile:
    """A project-relative path and its decoded UTF-8 contents."""

    relative_path: str
    content: str


def load_gitignore(root: Path) -> Optional[pathspec.PathSpec]:
    """Load the target directory's root .gitignore, if present."""
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        return None

    try:
        lines = gitignore.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return None

    return pathspec.PathSpec.from_lines("gitwildmatch", lines)


def _is_ignored(path: Path, root: Path, spec: Optional[pathspec.PathSpec]) -> bool:
    if spec is None:
        return False

    relative = path.relative_to(root).as_posix()
    # Gitignore directory patterns need a trailing slash to match directories.
    candidate = relative.rstrip("/") + ("/" if path.is_dir() else "")
    return spec.match_file(candidate)


def _allowed_extension(path: Path, extensions: Optional[set[str]]) -> bool:
    return extensions is None or path.suffix.lower() in extensions


def discover_files(
    root: Path,
    extensions: Optional[set[str]] = None,
    output_path: Optional[Path] = None,
) -> list[PackedFile]:
    """Find readable UTF-8 text files under root, applying ignore rules."""
    root = root.resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    output_resolved = output_path.resolve() if output_path else None
    spec = load_gitignore(root)
    found: list[PackedFile] = []

    for path in sorted(root.rglob("*")):
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue

        # Do not follow symlinks or include their targets.
        if path.is_symlink():
            continue

        parts = relative.parts
        if any(part in DEFAULT_IGNORED_DIRS for part in parts):
            continue

        if path.is_dir():
            if _is_ignored(path, root, spec):
                continue
            continue

        if not path.is_file():
            continue
        if output_resolved is not None and path.resolve() == output_resolved:
            continue
        if _is_ignored(path, root, spec):
            continue
        if not _allowed_extension(path, extensions):
            continue

        try:
            raw = path.read_bytes()
            if b"\x00" in raw:
                continue
            content = raw.decode("utf-8")
        except (OSError, UnicodeError):
            continue

        found.append(PackedFile(relative.as_posix(), content))

    return found


def render_tree(paths: Sequence[str]) -> str:
    """Render a compact tree containing only included files."""
    tree: dict = {}
    for item in paths:
        node = tree
        parts = item.split("/")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = None

    lines = ["."]

    def walk(node: dict, prefix: str = "") -> None:
        entries = sorted(node.items(), key=lambda pair: (pair[1] is None, pair[0].lower()))
        for index, (name, child) in enumerate(entries):
            last = index == len(entries) - 1
            connector = "└── " if last else "├── "
            lines.append(prefix + connector + name + ("/" if isinstance(child, dict) else ""))
            if isinstance(child, dict):
                walk(child, prefix + ("    " if last else "│   "))

    walk(tree)
    return "\n".join(lines)


def _fence_for(content: str) -> str:
    """Choose a Markdown fence longer than any backtick run in content."""
    longest = 0
    current = 0
    for char in content:
        if char == "`":
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return "`" * max(3, longest + 1)


def render_markdown(root: Path, files: Sequence[PackedFile]) -> str:
    """Create the final Markdown context document."""
    relative_paths = [item.relative_path for item in files]
    sections = [
        f"# Project context: {root.resolve().name or root.resolve()}\n",
        "## Directory structure\n",
        "```text\n" + render_tree(relative_paths) + "\n```\n",
        "## File contents\n",
    ]

    for item in files:
        fence = _fence_for(item.content)
        sections.append(
            f"### `{item.relative_path}`\n\n"
            f"{fence}\n{item.content}"
            f"{'' if item.content.endswith(chr(10)) else chr(10)}"
            f"{fence}\n"
        )

    return "\n".join(sections)


def estimate_tokens(markdown: str) -> int:
    """Return a rough, tokenizer-independent estimate."""
    return max(1, (len(markdown) + 3) // 4) if markdown else 0
