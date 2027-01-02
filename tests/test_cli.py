"""Exercise the installer with a real temporary Git checkout and offline GitHub metadata."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CheckoutTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            consumer = root / "demo"
            consumer.mkdir()
            env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}", GIT_CONFIG_NOSYSTEM="1")

            def run(*args, check=True):
                return subprocess.run(args, cwd=consumer, env=env, text=True,
                                      capture_output=True, check=check)

            run("git", "init", "-b", "main")
            run("git", "remote", "add", "origin", "https://github.com/SamuelIVX/demo.git")
            run("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "--allow-empty", "-m", "initial")
            base = run("git", "rev-parse", "HEAD").stdout.strip()
            sha = run("git", "-C", str(ROOT), "rev-parse", "HEAD").stdout.strip()
            repo = json.dumps(dict(full_name="SamuelIVX/demo", id=17, default_branch="main",
                                   mirror_url=None, fork=False, archived=False, permissions={"admin": True}))
            gh = root / "gh"
            gh.write_text(f"""#!/bin/sh
case "$2" in
user) echo SamuelIVX ;;
repos/SamuelIVX/demo) echo '{repo}' ;;
*/commits/main) echo {base} ;;
*/git/ref/tags/*) echo {sha} ;;
*) exit 2 ;;
esac
""")
            gh.chmod(0o700)
            inventory = root / "inventory.json"
            inventory.write_text('{"demo": 17}')
            command = ["python3", str(ROOT / "scripts/workflows.py")]
            flags = ["--repo", "demo", "--version", "v1.0.1", "--inventory", str(inventory)]
            self.assertNotEqual(run(*command, "install", *flags, "--apply", check=False).returncode, 0)
            run("git", "switch", "-c", "feature")
            run(*command, "install", *flags)
            self.assertFalse((consumer / ".github").exists())
            run(*command, "install", *flags, "--apply")
            path = consumer / ".github/workflows/shared-baseline.yml"
            self.assertIn(sha, path.read_text())
            run(*command, "verify", *flags)
            run("git", "add", str(path))
            run("git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-m", "baseline")
            from scripts.workflows import STACKS
            for stack in STACKS:
                run(*command, "install", *flags, "--stack", stack, "--apply")
                caller = path.with_name(f"shared-{stack}.yml")
                self.assertIn(sha, caller.read_text())
                run(*command, "verify", *flags)
                caller.write_text("# custom")
                self.assertNotEqual(run(*command, "drift", *flags, check=False).returncode, 0)
                caller.unlink()
            path.write_text("# custom")
            self.assertNotEqual(run(*command, "drift", *flags, check=False).returncode, 0)
