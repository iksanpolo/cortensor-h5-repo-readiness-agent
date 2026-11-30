from pathlib import Path
import tempfile
import unittest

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

    def test_missing_repository_fails(self):
        with self.assertRaises(ValueError):
            inspect_repository(Path("/no-such-repo-9d183c79"))


if __name__ == "__main__":
    unittest.main()
