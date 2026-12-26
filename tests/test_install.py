"""Check enrollment, additive installs and conflict handling."""
import tempfile
import unittest
from pathlib import Path
from scripts.workflows import eligible, render, changes


class InstallerTest(unittest.TestCase):
    def test_ownership(self):
        repo = dict(id=17, full_name="SamuelIVX/demo", fork=False, archived=False,
                    mirror_url=None, permissions={"admin": True})
        self.assertTrue(eligible(repo, "demo", 17))
        for key, value in (("id", 18), ("fork", True), ("archived", True),
                           ("mirror_url", "url"), ("full_name", "other/demo"), ("permissions", {})):
            self.assertFalse(eligible({**repo, key: value}, "demo", 17))

    def test_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "shared.yml"
            old = render("baseline", "main", "a"*40, "v1.0.1")
            new = render("baseline", "main", "b"*40, "v1.0.2")
            self.assertIn("branches: [main]", old)
            self.assertNotIn("__PIN__", old)
            self.assertTrue(changes(path, old))
            self.assertFalse(path.exists())
            path.write_text(old)
            self.assertFalse(changes(path, old))
            self.assertTrue(changes(path, new))
            path.write_text(old + "# manual edit")
            with self.assertRaises(ValueError):
                changes(path, new)
            path.unlink()
            path.symlink_to(root / "other")
            with self.assertRaises(ValueError):
                changes(path, old)
