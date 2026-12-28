"""Run the actual workflow script against a fake GitHub CLI."""
from pathlib import Path
import json
import subprocess
import textwrap
import unittest

WORKFLOW = Path(".github/workflows/pr-size.yml").read_text()
SCRIPT = textwrap.dedent(WORKFLOW.split("        run: |\n")[1])
STUB = """
gh() {
    if [[ $2 == repos/owner/project/pulls/12 ]]; then
        echo "$FIXTURE"
    else
        echo "$@"
    fi
}
"""


class LabelTest(unittest.TestCase):
    def run_label(self, data):
        return subprocess.run(["bash", "-c", STUB + SCRIPT], text=True, capture_output=True,
                              env={"FIXTURE": json.dumps(data), "NUMBER": "12",
                                   "GITHUB_REPOSITORY": "owner/project"})

    def test_boundaries(self):
        for n, expected in [(0, "XS"), (19, "XS"), (20, "S"), (99, "S"), (100, "M"),
                            (399, "M"), (400, "L"), (999, "L"), (1000, "XL")]:
            result = self.run_label(dict(additions=n//2, deletions=n-n//2, labels=[]))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"labels[]=size/{expected} --silent", result.stdout)
            self.assertEqual("::warning::" in result.stdout, n >= 400)

    def test_reconcile(self):
        labels = [{"name": name} for name in ("size/XL", "size/custom", "size/S", "other")]
        output = self.run_label(dict(additions=23, deletions=1, labels=labels)).stdout
        self.assertEqual(output.splitlines()[1:], [
            "api --method DELETE repos/owner/project/issues/12/labels/size%2FXL --silent"])
        self.assertNotEqual(self.run_label({"labels": []}).returncode, 0)
