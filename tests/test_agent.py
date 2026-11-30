from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import agent
from agent import inspect_repository


class RepositoryInspectionTests(unittest.TestCase):
    def test_missing_components_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("example\n")
            result = inspect_repository(root)
            self.assertEqual(result["verdict"], "NOT READY")
            self.assertEqual(result["checks"], {"readme": True, "license": False, "tests": False, "ci": False})

    def test_complete_repository_is_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("example\n")
            (root / "LICENSE").write_text("example\n")
            (root / "tests").mkdir()
            (root / "tests" / "test_example.py").write_text("pass\n")
            (root / ".github" / "workflows").mkdir(parents=True)
            (root / ".github" / "workflows" / "ci.yml").write_text("name: CI\n")
            result = inspect_repository(root)
            self.assertEqual(result["verdict"], "READY")
            self.assertTrue(all(result["checks"].values()))

    def test_symlinks_do_not_count_as_local_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            root.mkdir()
            target = Path(directory) / "private.txt"
            target.write_text("secret")
            (root / "README.md").symlink_to(target)
            result = inspect_repository(root)
            self.assertFalse(result["checks"]["readme"])
            self.assertNotIn("secret", str(result))

    def test_checked_in_examples_match_demo_verdicts(self):
        root = Path(__file__).resolve().parents[1] / "examples"
        incomplete = inspect_repository(root / "incomplete-repo")
        complete = inspect_repository(root / "complete-repo")
        self.assertEqual(incomplete["verdict"], "NOT READY")
        self.assertEqual(incomplete["checks"]["readme"], True)
        self.assertEqual(complete["verdict"], "READY")
        self.assertTrue(all(complete["checks"].values()))

    def test_missing_repository_fails(self):
        with self.assertRaises(ValueError):
            inspect_repository(Path("/no-such-repo-9d183c79"))

    def test_agent_run_requires_and_uses_inspection_tool(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "README.md").write_text("example\n")
            test_case = self

            class FakeAgent:
                def __init__(self, **kwargs):
                    test_case.assertEqual(kwargs["forced_tools"], ["check_repository"])
                    test_case.assertEqual(kwargs["tools"], [agent.check_repository])

                def __enter__(self):
                    return self

                def __exit__(self, *_):
                    return False

                def run(self, _):
                    agent.check_repository()
                    return SimpleNamespace(text="The README is present; other checks are missing.")

            with patch.object(agent, "Agent", FakeAgent), patch("sys.argv", ["agent.py", str(root)]), redirect_stdout(StringIO()):
                self.assertEqual(agent.main(), 0)
            self.assertEqual(agent.TOOL_CALLS, 1)
            self.assertEqual(agent.TOOL_EVIDENCE["verdict"], "NOT READY")

    def test_agent_run_fails_if_inspection_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            class FakeAgent:
                def __init__(self, **_):
                    pass

                def __enter__(self):
                    return self

                def __exit__(self, *_):
                    return False

                def run(self, _):
                    return SimpleNamespace(text="Unsupported summary")

            with patch.object(agent, "Agent", FakeAgent), patch("sys.argv", ["agent.py", directory]), redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as failure:
                    agent.main()
            self.assertEqual(failure.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
