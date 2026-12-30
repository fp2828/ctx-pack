"""Command-line interface for ctx-pack."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pyperclip

from .packer import discover_files, estimate_tokens, render_markdown


def parse_extensions(value: str) -> set[str]:
    extensions = set()
    for item in value.split(","):
        extension = item.strip().lower()
        if not extension:
            continue
        if not extension.startswith("."):
            extension = "." + extension
        extensions.add(extension)
    if not extensions:
        raise argparse.ArgumentTypeError("Please provide at least one extension, e.g. .py,.js")
    return extensions


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ctx-pack",
        description="Pack project text files into Markdown for AI chat context.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Target directory (default: current directory).",
    )
    parser.add_argument(
        "--output",
        metavar="FILE",
        help="Write Markdown to this file instead of the clipboard.",
    )
    parser.add_argument(
        "--ext",
        type=parse_extensions,
        metavar=".py,.js",
        help="Only include these comma-separated file extensions.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    root = Path(args.path).expanduser()
    output_path = Path(args.output).expanduser() if args.output else None

    try:
        files = discover_files(root, extensions=args.ext, output_path=output_path)
        markdown = render_markdown(root, files)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(markdown, encoding="utf-8")
            destination = f"Saved Markdown to {output_path}"
        else:
            pyperclip.copy(markdown)
            destination = "Copied Markdown to clipboard"

        print(destination)
        print(f"Included files: {len(files)}")
        print(f"Estimated tokens: {estimate_tokens(markdown):,} (rough estimate)")
        return 0

    except (OSError, NotADirectoryError, pyperclip.PyperclipException) as exc:
        print(f"ctx-pack: error: {exc}", file=sys.stderr)
        if not output_path:
            print("Tip: use --output context.md if clipboard access is unavailable.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
