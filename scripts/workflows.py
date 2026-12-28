"""Install reviewed CI callers from a tagged library in a clean personal checkout."""
import argparse
import difflib
import json
import re
import subprocess
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "workflow-templates"
STACKS = {
    "java-gradle": "gradlew", "node-ci": "package-lock.json", "python-django": "manage.py",
    "node-test": "package-lock.json",
    "node-build": "package-lock.json",
    "python-unittest": "tests",
    "python-compile": "pyproject.toml",
    "java-maven": "mvnw",
    "shell-syntax": "*.sh",
    "docs-links": "*.md",
}
PIN = re.compile(r"(?<=\.yml@)[a-f0-9]{40} # v\d+\.\d+\.\d+")


def eligible(repo: dict, name: str, expected: int) -> bool:
    """Require private enrollment and live admin ownership of the original project."""
    return (repo["full_name"] == f"SamuelIVX/{name}" and repo["id"] == expected
            and not repo["fork"] and not repo["archived"] and repo["mirror_url"] is None
            and repo["permissions"].get("admin") is True)


def render(profile: str, branch: str, sha: str, tag: str) -> str:
    """Render a known template using the resolved release."""
    if not re.fullmatch(r"[a-zA-Z0-9_./-]+", branch) or not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("Invalid branch or SHA")
    text = (TEMPLATES / f"{profile}.yml").read_text()
    return text.replace("$default-branch", branch).replace("__PIN__", f"{sha} # {tag}")


def changes(path: Path, wanted: str) -> str:
    """Return the diff only for missing files or recognized pin-only updates."""
    if path.is_symlink():
        raise ValueError("Refusing a symbolic link")
    current = path.read_text() if path.exists() else ""
    if path.exists() and PIN.sub("", current) != PIN.sub("", wanted):
        raise ValueError(f"Handwritten changes require manual review in {path}")
    return "".join(difflib.unified_diff(current.splitlines(True), wanted.splitlines(True),
                                        "a/" + str(path), "b/" + str(path)))


def run(*args: str) -> str:
    """Capture successful command output, propagating errors."""
    return subprocess.check_output(args, text=True).strip()


def main() -> None:
    """Inspect one repository, writing only on an explicit apply operation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices="audit plan install update verify drift rollback".split())
    parser.add_argument("--repo", required=True)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--stack", choices=sorted(STACKS))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    name = args.repo
    if not re.fullmatch(r"[\w.-]+", name) or not re.fullmatch(r"v\d+\.\d+\.\d+", args.version):
        parser.error("Expected a repository name and vX.Y.Z release")
    expected = json.loads(args.inventory.read_text())[name]
    if run("gh", "api", "user", "--jq", ".login") != "SamuelIVX":
        parser.error("Account mismatch")
    repo = json.loads(run("gh", "api", f"repos/SamuelIVX/{name}"))
    if not eligible(repo, name, expected):
        parser.error("Ineligible repository")
    origin = run("git", "remote", "get-url", "origin").removesuffix(".git")
    if origin not in (f"https://github.com/SamuelIVX/{name}", f"git@github.com:SamuelIVX/{name}"):
        parser.error("Unexpected origin")
    branch = repo["default_branch"]
    if Path(run("git", "rev-parse", "--show-toplevel")) != Path.cwd():
        parser.error("Run from the repository root")
    if args.apply:
        if args.operation not in ("install", "update", "rollback"):
            parser.error("Inspection is read-only")
        head = run("git", "branch", "--show-current")
        if not head or head == branch or run("git", "status", "--porcelain"):
            parser.error("Use a clean feature branch")
        base = run("gh", "api", f"repos/SamuelIVX/{name}/commits/{branch}", "--jq", ".sha")
        run("git", "merge-base", "--is-ancestor", base, "HEAD")
    sha = run("gh", "api", f"repos/SamuelIVX/workflows/git/ref/tags/{args.version}",
              "--jq", 'select(.object.type == "commit") | .object.sha')
    if not sha or run("git", "-C", str(TEMPLATES), "rev-parse", "HEAD") != sha:
        parser.error("Check out the requested library release locally before installing")
    folder = Path(".github/workflows")
    if folder.is_symlink() or folder.parent.is_symlink():
        parser.error("Unsafe workflow directory")
    profiles = ["baseline"]
    for profile, marker in STACKS.items():
        if any(Path.cwd().glob(marker)):
            print("Detected", profile)
        if (folder / f"shared-{profile}.yml").exists() or args.stack == profile:
            profiles.append(profile)
    pending = {}
    for profile in profiles:
        path = folder / f"shared-{profile}.yml"
        if args.operation in ("rollback", "update") and not path.exists():
            parser.error("Install before updating")
        wanted = render(profile, branch, sha, args.version)
        diff = changes(path, wanted)
        if diff:
            pending[path] = wanted
            print(diff)
    if args.operation in ("verify", "drift") and pending:
        raise SystemExit(1)
    if args.apply and pending:
        folder.mkdir(parents=True, exist_ok=True)
        for path, text in pending.items():
            path.write_text(text)


if __name__ == "__main__":
    main()
