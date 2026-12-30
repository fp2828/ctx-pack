# ctx-pack

Pack text files from a project directory into one Markdown document, including a directory tree, then copy it to the clipboard or save it to a file.

## Features

- `ctx-pack [path]` (defaults to the current directory)
- Skips `.git`, `node_modules`, `__pycache__`, common virtual environments, binary files and files ignored by the root `.gitignore`
- Optional extension filtering with `--ext .py,.js`
- `--output context.md` writes a Markdown file instead of using the clipboard
- Prints an approximate token count (characters divided by four)

## Requirements

Python 3.9 or newer.

## Install from source

```bash
python -m pip install -e .
```

## Usage

```bash
ctx-pack
ctx-pack ./my-project
ctx-pack . --ext .py,.js,.ts
ctx-pack ./my-project --output context.md
```

`--ext` is a comma-separated list. Matching is case-insensitive. When omitted, all readable text files are included.

The root `.gitignore` is interpreted using Git's wildmatch rules. This version does not read nested `.gitignore` files, global Git excludes or `.git/info/exclude`.

Binary files and text files that cannot be decoded as UTF-8 are skipped. The token count is an estimate, not a tokenizer-specific count.

## Development

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
```

## Publish

Build and validate:

```bash
python -m pip install --upgrade build twine
python -m build
python -m twine check dist/*
```

Upload to TestPyPI first:

```bash
python -m pip install --upgrade twine
python -m twine upload --repository testpypi dist/*
```

Test installation:

```bash
python -m pip install --index-url https://test.pypi.org/simple/ --no-deps ctx-pack
ctx-pack --help
```

Then upload to PyPI:

```bash
python -m twine upload dist/*
```

Use a PyPI API token when prompted (username `__token__`). Never commit the token to Git.

## License

MIT. See [LICENSE](LICENSE).
