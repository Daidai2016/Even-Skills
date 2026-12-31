"""Manifest and link exceptions must be narrow and must not enable ZIP traversal."""
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit


class Boundaries(unittest.TestCase):
    root = "codex-design-visuals/"

    def test_hidden_files(self):
        kit.package_path(self.root + ".codex-plugin/plugin.json")
        kit.package_path("plugins/" + self.root + ".codex-plugin/plugin.json", source=True)
        for name in [".env", ".git/config", ".codex-plugin/other.json", "../other", ".agents/plugins/a"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                kit.package_path(self.root + name)
        with self.assertRaises(ValueError):
            kit.package_path("other/.codex-plugin/plugin.json")

    def test_parent_is_only_for_in_plugin_links(self):
        src = self.root + "skills/photo-story/SKILL.md"
        kit.check_files({src: b"[ref](../../references/info.md)", self.root + "references/info.md": b"x"})
        for ref in ["../../../README.md", "../../missing", "/file", "C:/evil", "%2e%2e/x",
                    "../../../codex-design-visuals/README.md", "https://example.org"]:
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                kit.check_files({src: f"[bad]({ref})".encode(), "README.md": b"x",
                                 self.root + "README.md": b"x"})
        with self.assertRaises(ValueError):
            kit.check_files({"skill/a.md": b"[bad](../README.md)", "README.md": b"x"})

    def test_external_reference_exact_match(self):
        src = self.root + "references/routes/production/image-generation.md"
        url = "https://learn.chatgpt.com/docs/image-generation"
        kit.check_files({src: f"[doc]({url})".encode()})
        for name, link in [(src, url + "/extra"), (self.root + "a.md", url)]:
            with self.assertRaises(ValueError):
                kit.check_files({name: f"[bad]({link})".encode()})
