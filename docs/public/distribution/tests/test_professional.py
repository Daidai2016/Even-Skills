"""Exercise new package boundaries without granting an installer or host access."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import candidate as kit


BLENDER = "even-blender"
FLOW = "promote-creative-workflow"


class Professional(unittest.TestCase):
    def setUp(self):
        self.commit, self.entries = kit.load()

    def files(self, key):
        return kit.archive(self.commit, self.entries, key)[2]

    def test_blender_license_and_topics(self):
        files = self.files(BLENDER)
        self.assertEqual(sum(n.startswith(BLENDER + "/references/") for n in files), 13)
        self.assertEqual(files[BLENDER + "/LICENSE.txt"],
                         (kit.ROOT / "AI_Skills" / BLENDER / "LICENSE.txt").read_bytes().replace(b"\r\n", b"\n"))
        self.assertFalse(any(n.endswith((".blend", ".cmd", ".exe")) for n in files))

    def test_missing_required_input(self):
        for key, path in ((BLENDER, "LICENSE.txt"), (BLENDER, "references/rendering.md"),
                          (FLOW, "scripts/validate-promotion.ps1"), (FLOW, "references/quality-gates.md")):
            item = self.entries[key]
            target = f"AI_Skills/{key}/{path}"
            with self.subTest(path=path), self.assertRaises(ValueError):
                kit.validate_item(dict(item, inputs={k: v for k, v in item["inputs"].items() if k != target}))

    def test_unapproved_extra_files(self):
        for key in (BLENDER, FLOW):
            item = self.entries[key]
            files = dict(item["inputs"])
            files[f"AI_Skills/{key}/scripts/extra.ps1"] = "1" * 64
            with self.assertRaises(ValueError):
                kit.validate_item(dict(item, inputs=files))
            with self.assertRaises(ValueError):
                kit.validate_item(dict(item, profile="standard-skill", licenseFiles=[], templates={}))

    def test_template_integrity(self):
        item = self.entries[FLOW]
        item["templates"]["experiment.md"] = "0" * 64
        with self.assertRaises(ValueError):
            self.files(FLOW)

    def test_separate_installation_and_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for key in (BLENDER, FLOW):
                files = self.files(key)
                meta = json.loads(files["PACKAGE.json"])
                self.assertEqual(meta["packageFormat"], 2)
                self.assertEqual(meta["verification"]["host"], "pending")
                self.assertTrue({"DEPENDENCIES.md", "EXAMPLES.md", "THIRD_PARTY.md"} <= files.keys())
                search = root / ".agents" / "skills"
                for name, data in files.items():
                    if name.startswith(key + "/"):
                        target = search / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(data)
                self.assertEqual(list(search.rglob("SKILL.md")), [search / key / "SKILL.md"])
                self.assertTrue((search / key / "agents/openai.yaml").is_file())
                self.assertFalse((search / key / "example-project").exists())
                (search / key).rename(root / ("retired-" + key))
                self.assertFalse(list(search.rglob("SKILL.md")))

    def test_script_format_and_source(self):
        name = FLOW + "/scripts/validate-promotion.ps1"
        script = self.files(FLOW)[name]
        self.assertTrue(script.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", script.replace(b"\r\n", b""))
        self.assertEqual(kit.sha(script.replace(b"\r\n", b"\n")),
                         self.entries[FLOW]["inputs"]["AI_Skills/" + name])

    @unittest.skipUnless(shutil.which("powershell.exe") and shutil.which("git.exe"),
                         "需要 Windows PowerShell 和 Git for Windows")
    def test_project_validator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name, data in self.files(FLOW).items():
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            project = root / "example-project"
            subprocess.run(["git.exe", "init", "-q"], cwd=project, check=True, timeout=20)
            script = root / FLOW / "scripts/validate-promotion.ps1"
            # Only run the reviewed script in this temporary project.
            self.assertEqual(kit.sha(script.read_bytes().replace(b"\r\n", b"\n")),
                             "57db60666e03f19b0f104d786d8f285abe252b7ed58aefed9d05631bfef3afa5")
            experiment = ["-ExperimentPath", "experiments/example.md"]
            prompt = ["-PromptPath", "prompts/example.md"]
            workflow = ["-WorkflowPath", "workflows/example.md"]

            def validate(args, success):
                result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                                         "-ExecutionPolicy", "RemoteSigned", "-File", str(script), *args],
                                        cwd=project, capture_output=True, timeout=20)
                self.assertEqual(result.returncode == 0, success, args)

            validate(experiment + prompt + workflow, True)
            validate(experiment + prompt, True)
            validate(experiment + workflow, True)
            validate(experiment, False)
            validate(experiment + ["-WorkflowPath", "prompts/example.md"], False)
            validate(experiment + ["-PromptPath", "prompts/missing.md"], False)
            (project / "experiments/example.md").write_text("# 目标\n", encoding="utf8")
            validate(experiment + workflow, False)


if __name__ == "__main__":
    unittest.main()
