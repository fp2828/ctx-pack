import tempfile
import unittest
from pathlib import Path

from ctx_pack.packer import (
    PackedFile,
    discover_files,
    estimate_tokens,
    render_markdown,
    render_tree,
)


class PackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path

    def test_discovers_text_files(self):
        self.write("main.py", "print('hello')\n")
        self.write("assets/image.bin", b"\x00\x01\x02")
        files = discover_files(self.root)
        self.assertEqual([item.relative_path for item in files], ["main.py"])

    def test_skips_default_directories(self):
        self.write("node_modules/pkg/index.js", "module.exports = 1")
        self.write("__pycache__/module.pyc", b"\x00\x01")
        self.write("src/app.py", "print('ok')")
        files = discover_files(self.root)
        self.assertEqual([item.relative_path for item in files], ["src/app.py"])

    def test_respects_root_gitignore(self):
        self.write(".gitignore", "secret.txt\nignored_dir/\n")
        self.write("secret.txt", "secret")
        self.write("ignored_dir/file.py", "ignored")
        self.write("visible.py", "visible")
        files = discover_files(self.root)
        paths = [item.relative_path for item in files]
        self.assertIn("visible.py", paths)
        self.assertNotIn("secret.txt", paths)
        self.assertNotIn("ignored_dir/file.py", paths)

    def test_extension_filter(self):
        self.write("app.py", "pass")
        self.write("app.js", "console.log('hi')")
        files = discover_files(self.root, extensions={".py"})
        self.assertEqual([item.relative_path for item in files], ["app.py"])

    def test_output_file_is_not_packed(self):
        self.write("app.py", "pass")
        output = self.root / "context.md"
        self.write("context.md", "old output")
        files = discover_files(self.root, output_path=output)
        self.assertEqual([item.relative_path for item in files], ["app.py"])

    def test_markdown_fence_handles_backticks(self):
        item = PackedFile("example.py", "value = ```\n")
        result = render_markdown(self.root, [item])
        self.assertIn("````\nvalue = ```", result)

    def test_tree(self):
        result = render_tree(["src/main.py", "README.md"])
        self.assertIn("src/", result)
        self.assertIn("main.py", result)
        self.assertIn("README.md", result)

    def test_token_estimate(self):
        self.assertEqual(estimate_tokens("12345678"), 2)
        self.assertEqual(estimate_tokens(""), 0)


if __name__ == "__main__":
    unittest.main()
