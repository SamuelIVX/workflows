"""Render each template and lint the resulting caller when actionlint is installed."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from scripts.workflows import STACKS, TEMPLATES, render


class TemplatesTest(unittest.TestCase):
    def test_all(self):
        self.assertEqual(set(STACKS) | {"baseline"}, {p.stem for p in TEMPLATES.glob("*.yml")})
        with tempfile.TemporaryDirectory() as tmp:
            for template in TEMPLATES.glob("*.yml"):
                metadata = json.loads(template.with_suffix(".properties.json").read_text())
                self.assertEqual(metadata["name"], template.stem)
                text = render(template.stem, "trunk", "f" * 40, "v1.0.1")
                self.assertIn("[trunk]", text)
                self.assertNotIn("__PIN__", text)
                path = Path(tmp) / template.name
                path.write_text(text)
                if shutil.which("actionlint"):
                    subprocess.run(["actionlint", str(path)], check=True)
